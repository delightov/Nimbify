# Copyright 2026 Nimbify contributors
# Licensed under the Apache License, Version 2.0 (see LICENSE).
# SPDX-License-Identifier: Apache-2.0
"""
Nimbify v4 — Музыкальный стриминговый сервис
SR — SteelRework AI | steelrework.ru
"""

import os
import sys
import json
import hashlib
import re
import unicodedata
import requests
from flask import Flask, render_template, request, jsonify, send_file, send_from_directory, session, current_app
try:
    from flask_cors import CORS
except ImportError:
    def CORS(app, **kwargs):
        return app
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
try:
    from mutagen import File as MutagenFile
    from mutagen.id3 import ID3, APIC
    from mutagen.mp3 import MP3
    from mutagen.oggvorbis import OggVorbis
    MUTAGEN_AVAILABLE = True
except ImportError:
    MutagenFile = ID3 = APIC = MP3 = OggVorbis = None
    MUTAGEN_AVAILABLE = False
import base64
import uuid
import functools
from concurrent.futures import ThreadPoolExecutor
import threading
import time
import datetime
import secrets
import io
try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    PIL_AVAILABLE = True
except ImportError:
    Image = ImageDraw = ImageFilter = ImageFont = None
    PIL_AVAILABLE = False


# Load .env (Spotify credentials etc.) — zero-dep parser, no python-dotenv required.
def _load_dotenv(path):
    if not os.path.exists(path):
        return
    try:
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#') or '=' not in line:
                    continue
                key, _, value = line.partition('=')
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = value
    except Exception:
        pass

_load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env'))


app = Flask(__name__)
from rooms import rooms_bp
cors_origins = [origin.strip() for origin in os.environ.get('NIMBIFY_CORS_ORIGINS', '').split(',') if origin.strip()]
if cors_origins:
    CORS(app, supports_credentials=True, origins=cors_origins)
else:
    CORS(app, supports_credentials=True)
app.register_blueprint(rooms_bp)

try:
    from flask_sock import Sock
except ImportError:
    Sock = None

sock = Sock(app) if Sock else None

if sock:
    from rooms import room_snapshot_for_user, room_heartbeat_for_user

    _WS_CLOSED_SENTINEL = '"type": "closed"'

    def _room_websocket_protocol(ws, room_id, username):
        """Run the room WebSocket protocol for an authenticated user.

        Read loop owns the socket: send + receive stay in one thread.  A separate
        timer thread only re-reads the snapshot from SQLite and leaves it for the
        owner thread to send, so nothing can re-enter the server socket.
        """
        if not username:
            ws.close(reason=1008, message='authentication_required')
            return
        snapshot = room_snapshot_for_user(room_id, username)
        if snapshot is None:
            ws.close(reason=1008, message='room_not_found')
            return

        pending = {'payload': json.dumps({'type': 'snapshot', 'snapshot': snapshot})}
        stop = threading.Event()
        flask_app = current_app._get_current_object()

        def _watch_room():
            # This thread has no Flask request/app context: bind one explicitly,
            # otherwise `_db()` (flask.g) raises "Working outside of application context".
            with flask_app.app_context():
                last = pending['payload']
                while not stop.wait(0.5):
                    try:
                        snapshot = room_snapshot_for_user(room_id, username)
                    except Exception:
                        continue
                    if snapshot is None:
                        pending['payload'] = json.dumps({'type': 'closed', 'error': 'room_closed'})
                        return
                    serialized = json.dumps({'type': 'snapshot', 'snapshot': snapshot}, sort_keys=True)
                    if serialized != last:
                        last = serialized
                        pending['payload'] = serialized

        watcher = threading.Thread(target=_watch_room, name=f'room-watch-{room_id}', daemon=True)
        watcher.start()
        last_sent = None
        try:
            while True:
                payload = pending['payload']
                if payload != last_sent:
                    last_sent = payload
                    ws.send(payload)
                if _WS_CLOSED_SENTINEL in payload:
                    return
                message = ws.receive(timeout=0.5)
                if not message:
                    continue
                try:
                    event = json.loads(message)
                except (TypeError, ValueError):
                    ws.send(json.dumps({'type': 'error', 'error': 'invalid_json'}))
                    continue
                if event.get('type') == 'heartbeat':
                    # heartbeat is two-phase in _active_room_snapshot: it also drops
                    # members that went silent, so only send from this (owning) thread.
                    if room_heartbeat_for_user(room_id, username) is None:
                        ws.close(reason=1000, message='room_closed')
                        return
                    last_sent = None
                    ws.send(json.dumps({'type': 'heartbeat_ack'}))
                elif event.get('type') == 'snapshot':
                    last_sent = None
                else:
                    ws.send(json.dumps({'type': 'error', 'error': 'unsupported_event'}))
        except Exception:
            return
        finally:
            stop.set()

    @sock.route('/ws/rooms/<room_id>')
    def room_websocket(ws, room_id):
        _room_websocket_protocol(ws, room_id, session.get('username'))

app.secret_key = os.environ.get('NIMBIFY_SECRET_KEY') or secrets.token_hex(32)
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['PERMANENT_SESSION_LIFETIME'] = __import__('datetime').timedelta(days=30)
app.config['ROOM_HEARTBEAT_TIMEOUT_MS'] = int(os.environ.get('NIMBIFY_ROOM_HEARTBEAT_TIMEOUT_MS', '120000'))
app.config.setdefault('SOCK_SERVER_OPTIONS', {'ping_interval': 25})

# Spotify API credentials (set via env vars or leave empty to disable)
SPOTIFY_CLIENT_ID = os.environ.get('SPOTIFY_CLIENT_ID', '')
SPOTIFY_CLIENT_SECRET = os.environ.get('SPOTIFY_CLIENT_SECRET', '')
_spotify_token = None
_spotify_token_expiry = 0

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# На Vercel (serverless) файловая система только для чтения, кроме /tmp, и
# память не переживает холодные старты. Поэтому «рабочая» папка данных
# переезжает в /tmp, а эталонные данные из бандла остаются доступны на чтение.
_VERCEL = bool(os.environ.get('VERCEL')) or bool(os.environ.get('VERCEL_ENV'))
READ_DIR = BASE_DIR                      # эталон: код, статика, музыка, seed-данные
DATA_DIR = '/tmp/nimbify' if _VERCEL else BASE_DIR
if DATA_DIR != BASE_DIR:
    os.makedirs(DATA_DIR, exist_ok=True)
MUSIC_FOLDER = os.path.join(READ_DIR, 'music')
LIKES_FILE = os.path.join(DATA_DIR, 'likes.json')
CACHE_FILE = os.path.join(DATA_DIR, 'metadata_cache.json')
PLAYLISTS_FILE = os.path.join(DATA_DIR, 'playlists.json')
PLAY_HISTORY_FILE = os.path.join(DATA_DIR, 'play_history.json')
CUSTOM_SETTINGS_FILE = os.path.join(DATA_DIR, 'custom_settings.json')
USERS_FILE = os.path.join(DATA_DIR, 'users.json')
TRACK_REQUESTS_FILE = os.path.join(DATA_DIR, 'track_requests.json')
NOW_PLAYING_FILE = os.path.join(DATA_DIR, 'now_playing.json')
REQUESTS_FOLDER = os.path.join(DATA_DIR, 'track_request_files')
AVATAR_FOLDER = os.path.join(DATA_DIR, 'avatars')
LOGO_FOLDER = os.path.join(DATA_DIR, 'logos')

# На serverless файловые данные — лишь seed из бандла: переносим их в /tmp один
# раз за жизнь инстанса, дальше сервер читает и пишет уже там.
def _seed_serverless_data():
    if DATA_DIR == READ_DIR:
        return
    if getattr(_seed_serverless_data, '_done', False):
        return
    _seed_serverless_data._done = True
    for name in ('likes.json', 'metadata_cache.json', 'playlists.json', 'play_history.json',
                 'custom_settings.json', 'users.json', 'track_requests.json', 'now_playing.json'):
        src = os.path.join(READ_DIR, name)
        dst = os.path.join(DATA_DIR, name)
        if os.path.exists(src) and not os.path.exists(dst):
            try:
                with open(src, 'rb') as fsrc, open(dst, 'wb') as fdst:
                    fdst.write(fsrc.read())
            except Exception:
                pass

_seed_serverless_data()
ALLOWED_EXTENSIONS = {'mp3', 'wav', 'ogg', 'flac', 'm4a', 'webm'}
AVATAR_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
LOGO_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp', 'svg', 'ico'}

if _VERCEL:
    # В бандле Vercel папки music/ нет (2 ГБ аудио туда не едут), а создать её
    # рядом с кодом нельзя — файловая система только для чтения. Подставляем
    # пустую папку в /tmp: медиатека пуста, загрузка работает, сервер жив.
    MUSIC_FOLDER = os.path.join(DATA_DIR, 'music')
for _folder in (MUSIC_FOLDER, REQUESTS_FOLDER, AVATAR_FOLDER, LOGO_FOLDER):
    try:
        os.makedirs(_folder, exist_ok=True)
    except OSError:
        pass

likes = set()
metadata_cache = {}
playlists = {}
play_history = {}
custom_settings = {}
users = {}  # username -> {password_hash, role, created, avatar}
track_requests = {}  # request_id -> {id, title, artist, comment, submitted_by, status, file_path, created}
_now_playing_defaults = {'connections': {}, 'local_state': {}}
now_playing_config = {'connections': {}, 'local_state': {}}
_DATA_LOCK = threading.RLock()
_NOW_PLAYING_LOCK = threading.RLock()
_NOW_PLAYING_CACHE = {'data': {}, 'ts': 0.0}
_NOW_PLAYING_TTL = 3.0

_DATA_LOCK = threading.RLock()
# Файлы, которые сохраняются при обычных действиях (без тяжёлого кэша метаданных).
_FAST_SAVE = [LIKES_FILE, PLAYLISTS_FILE, PLAY_HISTORY_FILE, CUSTOM_SETTINGS_FILE,
              USERS_FILE, TRACK_REQUESTS_FILE, NOW_PLAYING_FILE]


def load_data():
    global likes, metadata_cache, playlists, play_history, custom_settings, users, track_requests, now_playing_config
    if os.path.exists(LIKES_FILE):
        try:
            with open(LIKES_FILE, 'r', encoding='utf-8') as f:
                likes = set(json.load(f))
        except:
            likes = set()
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                metadata_cache = json.load(f)
        except:
            metadata_cache = {}
    if os.path.exists(PLAYLISTS_FILE):
        try:
            with open(PLAYLISTS_FILE, 'r', encoding='utf-8') as f:
                playlists = json.load(f)
        except:
            playlists = {}
    if os.path.exists(PLAY_HISTORY_FILE):
        try:
            with open(PLAY_HISTORY_FILE, 'r', encoding='utf-8') as f:
                play_history = json.load(f)
        except (OSError, ValueError):
            play_history = {}
    if os.path.exists(CUSTOM_SETTINGS_FILE):
        try:
            with open(CUSTOM_SETTINGS_FILE, 'r', encoding='utf-8') as f:
                custom_settings = json.load(f)
        except:
            custom_settings = {}
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, 'r', encoding='utf-8') as f:
                users = json.load(f)
        except:
            users = {}
    if os.path.exists(TRACK_REQUESTS_FILE):
        try:
            with open(TRACK_REQUESTS_FILE, 'r', encoding='utf-8') as f:
                track_requests = json.load(f)
        except:
            track_requests = {}
    if os.path.exists(NOW_PLAYING_FILE):
        try:
            with open(NOW_PLAYING_FILE, 'r', encoding='utf-8') as f:
                now_playing_config = json.load(f)
        except (OSError, ValueError):
            now_playing_config = {}
    if isinstance(now_playing_config.get('connections'), list):
        now_playing_config['connections'] = {'owner': [c for c in now_playing_config.get('connections', []) if isinstance(c, dict)]}
    now_playing_config.setdefault('connections', {})
    now_playing_config.setdefault('local_state', {})
    # Create default owner account if no users exist
    if not users:
        initial_password = os.environ.get('NIMBIFY_INITIAL_OWNER_PASSWORD')
        if not initial_password:
            initial_password = uuid.uuid4().hex
            print('ВНИМАНИЕ: задайте NIMBIFY_INITIAL_OWNER_PASSWORD для первого входа владельца.')
        users['delightov'] = {
            'password_hash': hash_password(initial_password),
            'role': 'owner',
            'created': '2025-01-01T00:00:00',
            'avatar': None
        }
        save_data()

def save_data(only=None):
    """Сохраняет данные на диск.

    only — необязательный список файлов, которые нужно записать. Перезапись
    20+ МБ кэша метаданных на каждое действие (лайк, прослушивание) блокирует
    все запросы, поэтому по умолчанию кэш метаданных не пишется повторно.
    """
    payloads = {
        LIKES_FILE: list(likes), CACHE_FILE: metadata_cache,
        PLAYLISTS_FILE: playlists, PLAY_HISTORY_FILE: play_history,
        CUSTOM_SETTINGS_FILE: custom_settings, USERS_FILE: users,
        TRACK_REQUESTS_FILE: track_requests, NOW_PLAYING_FILE: now_playing_config
    }
    if only is not None:
        payloads = {path: payload for path, payload in payloads.items() if path in only}
    with _DATA_LOCK:
        for path, payload in payloads.items():
            temp_path = f'{path}.tmp'
            with open(temp_path, 'w', encoding='utf-8') as f:
                json.dump(payload, f, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp_path, path)

def get_file_hash(filepath):
    with open(filepath, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()

def extract_cover(filepath):
    """Extract embedded artwork from an audio file."""
    if not MUTAGEN_AVAILABLE:
        return None
    try:
        if filepath.lower().endswith('.mp3'):
            id3 = ID3(filepath)
            for tag in id3.values():
                if isinstance(tag, APIC):
                    mime = (getattr(tag, 'mime', None) or 'image/jpeg').lower()
                    if not mime.startswith('image/'):
                        mime = 'image/jpeg'
                    return f"data:{mime};base64,{base64.b64encode(tag.data).decode('ascii')}"
        audio = MutagenFile(filepath)
        if audio is None:
            return None
        pictures = getattr(audio, 'pictures', None)
        if pictures:
            pic = pictures[0]
            mime = (getattr(pic, 'mime', None) or 'image/jpeg').lower()
            if not mime.startswith('image/'):
                mime = 'image/jpeg'
            return f"data:{mime};base64,{base64.b64encode(pic.data).decode('ascii')}"
        tags = getattr(audio, 'tags', None)
        if tags:
            covers = tags.get('covr') or tags.get('COVR')
            if covers:
                image = covers[0]
                fmt = str(getattr(image, 'imageformat', '')).lower()
                mime = 'image/png' if 'png' in fmt else 'image/jpeg'
                return f"data:{mime};base64,{base64.b64encode(bytes(image)).decode('ascii')}"
    except Exception:
        pass
    return None

def generate_cover(title, artist):
    hash_input = f"{title}{artist}"
    hash_val = hashlib.md5(hash_input.encode()).hexdigest()
    color1 = f"#{hash_val[:6]}"
    color2 = f"#{hash_val[6:12]}"
    initials = ""
    if title:
        initials += title[0].upper()
    if artist and len(initials) < 2:
        initials += artist[0].upper()
    return {
        'gradient': f"linear-gradient(135deg, {color1}, {color2})",
        'initials': initials[:2] if initials else '♫',
        'generated': True
    }

UNKNOWN_ARTIST = 'Неизвестный артист'
UNKNOWN_ALBUM = 'Неизвестный альбом'
_ONLINE_METADATA_RETRY = 15 * 60
_online_metadata_attempts = {}

def _is_unknown_meta(value, placeholder):
    if value is None:
        return True
    text = str(value).strip()
    return not text or text.casefold() == placeholder.casefold()

def _normalize_meta_text(value):
    text = str(value or '').casefold().replace('ё', 'е')
    text = re.sub(r'[^\w\s]', ' ', text, flags=re.UNICODE)
    return ' '.join(text.split())

def _clean_search_title(title):
    text = str(title or '').strip()
    text = re.sub(
        r'\s*[\(\[]\s*[^)\]]*\.(?:com|ru|net|org|pro|me|io|cc|biz|info)\b[^)\]]*[\)\]]',
        ' ', text, flags=re.IGNORECASE
    )
    text = re.sub(
        r'\s*[\(\[]\s*(?:official\s+)?(?:audio|video|lyrics?|lyric\s+video|visualizer)\s*[\)\]]',
        ' ', text, flags=re.IGNORECASE
    )
    return ' '.join(text.split())

def _parse_filename_metadata(stem):
    match = re.match(r'(.+?)\s*[-–—]\s*(.+)', stem or '')
    if match:
        return match.group(1).strip(), match.group(2).strip()
    return None, (stem or '').strip()

def _fill_from_filename(metadata, filename):
    stem = filename.rsplit('.', 1)[0]
    title = metadata.get('title')
    if not (_is_unknown_meta(metadata.get('artist'), UNKNOWN_ARTIST)
            or title in (None, '', stem, filename)):
        return False
    parsed_artist, parsed_title = _parse_filename_metadata(stem)
    changed = False
    if _is_unknown_meta(metadata.get('artist'), UNKNOWN_ARTIST) and parsed_artist:
        metadata['artist'] = parsed_artist
        changed = True
    if title in (None, '', stem, filename) and parsed_title:
        metadata['title'] = parsed_title
        changed = True
    return changed

def _token_overlap(a, b):
    left = set(a.split())
    right = set(b.split())
    if not left or not right:
        return 0.0
    return len(left & right) / min(len(left), len(right))

def _score_online_candidate(candidate_title, candidate_artist, title, artist):
    target_title = _normalize_meta_text(_clean_search_title(title))
    found_title = _normalize_meta_text(_clean_search_title(candidate_title))
    if not target_title or not found_title:
        return -1
    if target_title == found_title:
        score = 6
    elif target_title in found_title or found_title in target_title:
        score = 4
    else:
        overlap = _token_overlap(target_title, found_title)
        if overlap >= 0.75:
            score = 3
        elif overlap >= 0.5:
            score = 2
        elif overlap >= 0.34:
            score = 1
        else:
            return -1
    target_artist = _normalize_meta_text(artist)
    found_artist = _normalize_meta_text(candidate_artist)
    if target_artist and found_artist:
        if target_artist == found_artist:
            score += 3
        elif target_artist in found_artist or found_artist in target_artist:
            score += 2
        elif _token_overlap(target_artist, found_artist) >= 0.5:
            score += 1
    return score

def _search_itunes_metadata(title, artist, limit=8):
    query = f"{artist} {title}".strip()
    try:
        resp = requests.get(
            'https://itunes.apple.com/search',
            params={'term': query, 'media': 'music', 'entity': 'song', 'limit': limit},
            timeout=5
        )
        if resp.status_code != 200:
            return None
        best = None
        best_score = -1
        for item in (resp.json().get('results') or []):
            score = _score_online_candidate(
                item.get('trackName'), item.get('artistName'), title, artist
            )
            if score > best_score:
                best, best_score = item, score
        if not best or best_score < 2:
            return None
        cover = (best.get('artworkUrl100') or '').replace('100x100bb', '600x600bb').replace('100x100', '600x600')
        return {
            'title': best.get('trackName') or '',
            'artist': best.get('artistName') or '',
            'album': best.get('collectionName') or '',
            'cover': cover or None,
            'source': 'itunes'
        }
    except Exception:
        return None

def _search_deezer_metadata(title, artist, limit=8):
    query = f"{artist} {title}".strip()
    try:
        resp = requests.get(
            'https://api.deezer.com/search/track',
            params={'q': query, 'limit': limit},
            timeout=5
        )
        if resp.status_code != 200:
            return None
        best = None
        best_score = -1
        for item in (resp.json().get('data') or []):
            item_artist = (item.get('artist') or {}).get('name') or ''
            score = _score_online_candidate(item.get('title'), item_artist, title, artist)
            if score > best_score:
                best, best_score = item, score
        if not best or best_score < 2:
            return None
        album = best.get('album') or {}
        return {
            'title': best.get('title') or '',
            'artist': (best.get('artist') or {}).get('name') or '',
            'album': album.get('title') or '',
            'cover': album.get('cover_xl') or album.get('cover_big') or album.get('cover_medium') or album.get('cover'),
            'source': 'deezer'
        }
    except Exception:
        return None

def _lookup_online_metadata(title, artist):
    variants = []
    for candidate in (title, _clean_search_title(title)):
        candidate = (candidate or '').strip()
        if candidate and candidate not in variants:
            variants.append(candidate)
    for variant in variants:
        found = _search_itunes_metadata(variant, artist)
        if found:
            return found
    for variant in variants:
        found = _search_deezer_metadata(variant, artist)
        if found:
            return found
    return None

def _needs_online_metadata(metadata):
    cover = metadata.get('cover')
    return (
        _is_unknown_meta(metadata.get('artist'), UNKNOWN_ARTIST)
        or _is_unknown_meta(metadata.get('album'), UNKNOWN_ALBUM)
        or not cover
        or (isinstance(cover, dict) and cover.get('generated'))
    )

def _enrich_metadata_online(metadata, cache_key):
    if not _needs_online_metadata(metadata):
        return False
    now = time.time()
    last_attempt = _online_metadata_attempts.get(cache_key)
    if last_attempt and now - last_attempt < _ONLINE_METADATA_RETRY:
        return False
    if len(_online_metadata_attempts) > 500:
        _online_metadata_attempts.clear()
    _online_metadata_attempts[cache_key] = now

    title = str(metadata.get('title') or '').strip()
    if not title:
        return False
    artist = '' if _is_unknown_meta(metadata.get('artist'), UNKNOWN_ARTIST) else str(metadata.get('artist'))
    found = _lookup_online_metadata(title, artist)
    if not found:
        return False

    changed = False
    if _is_unknown_meta(metadata.get('album'), UNKNOWN_ALBUM) and found.get('album'):
        metadata['album'] = found['album']
        changed = True
    if _is_unknown_meta(metadata.get('artist'), UNKNOWN_ARTIST) and found.get('artist'):
        metadata['artist'] = found['artist']
        changed = True
    cover = metadata.get('cover')
    if (not cover or (isinstance(cover, dict) and cover.get('generated'))) and found.get('cover'):
        metadata['cover'] = found['cover']
        changed = True
    if changed:
        metadata['metadataSource'] = found.get('source') or 'online'
    return changed

def extract_metadata(filepath):
    filename = os.path.basename(filepath)
    if not os.path.isfile(filepath):
        raise FileNotFoundError(f'Файл не найден: {filename}')
    file_hash = get_file_hash(filepath)
    cache_key = f"{filename}_{file_hash}"
    stem = filename.rsplit('.', 1)[0]

    if cache_key in metadata_cache:
        cached = metadata_cache[cache_key]
        changed = False
        if 'addedDate' not in cached:
            cached['addedDate'] = datetime.datetime.fromtimestamp(os.path.getmtime(filepath)).isoformat()
            changed = True
        if _fill_from_filename(cached, filename):
            changed = True
        if 'cover' not in cached or cached.get('cover') is None:
            cover = extract_cover(filepath)
            cached['cover'] = cover or generate_cover(cached.get('title', ''), cached.get('artist', ''))
            changed = True
        if _enrich_metadata_online(cached, cache_key):
            changed = True
        if changed:
            metadata_cache[cache_key] = cached
            save_data(only=[CACHE_FILE])
            _reset_tracks_index()
        return cached

    metadata = {
        'filename': filename,
        'title': stem,
        'artist': UNKNOWN_ARTIST,
        'album': UNKNOWN_ALBUM,
        'year': None,
        'duration': 0,
        'genre': None,
        'cover': None,
        'addedDate': datetime.datetime.fromtimestamp(os.path.getmtime(filepath)).isoformat()
    }

    try:
        if not MUTAGEN_AVAILABLE:
            raise RuntimeError('mutagen is not installed')
        audio = MutagenFile(filepath)
        if audio is None:
            _fill_from_filename(metadata, filename)
        else:
            metadata['duration'] = int(audio.info.length)
            tags = getattr(audio, 'tags', None) or {}

            def first_tag(*keys):
                for key in keys:
                    try:
                        value = tags.get(key)
                    except Exception:
                        continue
                    if value:
                        if isinstance(value, (list, tuple)):
                            value = value[0] if value else None
                        if value is not None:
                            text = str(value).strip()
                            if text:
                                return text
                return None

            if isinstance(audio, MP3) or filename.lower().endswith('.mp3'):
                try:
                    id3 = ID3(filepath)
                    if 'TIT2' in id3:
                        metadata['title'] = str(id3['TIT2'])
                    if 'TPE1' in id3:
                        metadata['artist'] = str(id3['TPE1'])
                    if 'TALB' in id3:
                        metadata['album'] = str(id3['TALB'])
                    if 'TDRC' in id3:
                        metadata['year'] = str(id3['TDRC'])
                    if 'TCON' in id3:
                        metadata['genre'] = str(id3['TCON'])
                except Exception:
                    pass
            else:
                metadata['title'] = first_tag('title', 'TIT2', '\xa9nam') or metadata['title']
                metadata['artist'] = first_tag('artist', 'TPE1', '\xa9ART', 'albumartist', 'aART') or metadata['artist']
                metadata['album'] = first_tag('album', 'TALB', '\xa9alb') or metadata['album']
                metadata['year'] = first_tag('date', 'year', 'TDRC', '\xa9day') or metadata['year']
                metadata['genre'] = first_tag('genre', 'TCON', '\xa9gen') or metadata['genre']

            metadata['cover'] = extract_cover(filepath)
            _fill_from_filename(metadata, filename)

        _enrich_metadata_online(metadata, cache_key)
        if metadata['cover'] is None:
            metadata['cover'] = generate_cover(metadata['title'], metadata['artist'])
    except Exception as e:
        print(f"Error: {e}")
        _fill_from_filename(metadata, filename)
        _enrich_metadata_online(metadata, cache_key)
        if metadata['cover'] is None:
            metadata['cover'] = generate_cover(metadata['title'], metadata['artist'])

    metadata_cache[cache_key] = metadata
    save_data(only=[CACHE_FILE])
    return metadata

_LOCAL_MATCH_CACHE = {}
_LOCAL_MATCH_TTL = 30

# ---------- Снимок медиатеки (кэш для частых запросов) ----------
_COVER_FOLDER = os.path.join(DATA_DIR, 'covers')
_TRACK_FIELDS = ('filename', 'title', 'artist', 'album', 'year', 'duration', 'genre', 'addedDate')


def _is_data_uri(value):
    return isinstance(value, str) and value.startswith('data:')


def _cover_file_for(filename):
    digest = hashlib.md5((filename or '').encode('utf-8', 'ignore')).hexdigest()
    for ext in ('jpg', 'png', 'webp', 'gif'):
        candidate = os.path.join(_COVER_FOLDER, f'{digest}.{ext}')
        if os.path.exists(candidate):
            return f'/covers/{digest}.{ext}'
    return None


def _save_cover_file(data_uri, filename):
    """Выносит data-URI обложку в файл /covers. Возвращает URL или None."""
    try:
        header, encoded = data_uri.split(',', 1)
        if ';base64' not in header:
            return None
        ext = 'jpg'
        if 'image/png' in header:
            ext = 'png'
        elif 'image/webp' in header:
            ext = 'webp'
        elif 'image/gif' in header:
            ext = 'gif'
        os.makedirs(_COVER_FOLDER, exist_ok=True)
        digest = hashlib.md5((filename or '').encode('utf-8', 'ignore')).hexdigest()
        target = os.path.join(_COVER_FOLDER, f'{digest}.{ext}')
        if not os.path.exists(target):
            payload = base64.b64decode(encoded)
            if len(payload) > 4 * 1024 * 1024:
                return None
            with open(target, 'wb') as fh:
                fh.write(payload)
        return f'/covers/{digest}.{ext}'
    except Exception:
        return None


def build_track_view(metadata):
    """Компактное представление трека: без тяжёлых MIME-обложек."""
    view = {field: metadata.get(field) for field in _TRACK_FIELDS if field != 'cover'}
    view['duration'] = int(metadata.get('duration') or 0)
    cover = metadata.get('cover')
    view['cover'] = None
    view['coverGradient'] = None
    view['coverInitials'] = None
    if isinstance(cover, str) and not _is_data_uri(cover):
        view['cover'] = cover
    elif isinstance(cover, dict):
        view['coverGradient'] = cover.get('gradient')
        view['coverInitials'] = cover.get('initials')
    return view


_TRACKS_INDEX = {'signature': None, 'tracks': None}
_TRACKS_INDEX_LOCK = threading.RLock()


def _reset_tracks_index():
    """Сбрасывает кэш индекса треков (после загрузки/удаления файлов)."""
    with _TRACKS_INDEX_LOCK:
        _TRACKS_INDEX['signature'] = None
        _TRACKS_INDEX['tracks'] = None


def _music_files():
    try:
        return sorted(n for n in os.listdir(MUSIC_FOLDER) if allowed_file(n))
    except OSError:
        return []


def _music_signature():
    """Имя + mtime: изменение состава файлов инвалидирует индекс."""
    signature = []
    for name in _music_files():
        try:
            signature.append((name, int(os.path.getmtime(os.path.join(MUSIC_FOLDER, name)))))
        except OSError:
            signature.append((name, 0))
    return tuple(signature)


def get_all_tracks(refresh=False):
    """Список треков медиатеки (компактный формат).

    Индекс пересобирается только при изменении состава или mtime файлов.
    """
    signature = _music_signature()
    with _TRACKS_INDEX_LOCK:
        if not refresh and _TRACKS_INDEX['signature'] == signature and _TRACKS_INDEX['tracks'] is not None:
            return [dict(item) for item in _TRACKS_INDEX['tracks']]
        tracks = []
        for entry in signature:
            filename = entry[0]
            filepath = os.path.join(MUSIC_FOLDER, filename)
            try:
                metadata = extract_metadata(filepath)
            except Exception as exc:
                print(f'Не удалось прочитать метаданные {filename}: {exc}')
                continue
            view = build_track_view(metadata)
            cover = metadata.get('cover')
            if _is_data_uri(cover):
                view['cover'] = _save_cover_file(cover, filename) or _cover_file_for(filename)
            history = play_history.get(filename, {})
            view['liked'] = filename in likes
            view['playCount'] = history.get('play_count', 0)
            view['lastPlayed'] = history.get('last_played')
            tracks.append(view)
        tracks.sort(key=lambda x: ((x.get('artist') or '').lower(), (x.get('title') or '').lower()))
        _TRACKS_INDEX['signature'] = signature
        _TRACKS_INDEX['tracks'] = tracks
        return [dict(item) for item in tracks]


def _track_public_view(track, full=True):
    """Компактное представление трека для сетевых ответов."""
    if full:
        return track
    return {
        'filename': track.get('filename'),
        'title': track.get('title'),
        'artist': track.get('artist'),
        'album': track.get('album'),
        'duration': track.get('duration'),
        'liked': track.get('liked', False),
        'playCount': track.get('playCount', 0),
    }


def _normalize_match_text(value):
    text = unicodedata.normalize('NFKC', str(value or '')).casefold().replace('ё', 'е')
    text = re.sub(r'[\(\[\{][^\)\]\}]*[\)\]\}]', ' ', text)
    text = re.sub(r'[^\w\s]', ' ', text, flags=re.UNICODE)
    return ' '.join(text.split())

def _match_title_score(target, candidate):
    target = _normalize_match_text(target)
    candidate = _normalize_match_text(candidate)
    if not target or not candidate:
        return 0
    if target == candidate:
        return 6
    if target in candidate or candidate in target:
        return 4
    overlap = _token_overlap(target, candidate)
    if overlap >= 0.75:
        return 3
    if overlap >= 0.5:
        return 2
    return 0

def _match_artist_score(target, candidate):
    target = _normalize_match_text(target)
    candidate = _normalize_match_text(candidate)
    if not target or not candidate:
        return 0
    if target == candidate:
        return 3
    if target in candidate or candidate in target:
        return 2
    if _token_overlap(target, candidate) >= 0.5:
        return 1
    return 0

def _local_library_snapshot():
    now = time.time()
    cached = _LOCAL_MATCH_CACHE.get('library')
    if cached and now - cached[0] < _LOCAL_MATCH_TTL:
        return cached[1]
    items = []
    try:
        for filename in os.listdir(MUSIC_FOLDER):
            if not allowed_file(filename):
                continue
            try:
                metadata = extract_metadata(os.path.join(MUSIC_FOLDER, filename))
            except Exception:
                continue
            item = dict(metadata)
            item['filename'] = filename
            item['liked'] = filename in likes
            item['playCount'] = play_history.get(filename, {}).get('play_count', 0)
            items.append(item)
    except Exception:
        items = []
    _LOCAL_MATCH_CACHE['library'] = (now, items)
    return items

def _find_local_match(title, artist, duration=None):
    """Find the local file that best matches an external track.

    Local files always win over previews. The match is intentionally
    conservative: a title match is required, and either the artist or a
    close duration must also agree.
    """
    target_duration = int(duration or 0)
    best = None
    best_score = 0
    best_diff = None
    for item in _local_library_snapshot():
        title_score = _match_title_score(title, item.get('title'))
        if title_score < 4:
            continue
        artist_score = _match_artist_score(artist, item.get('artist'))
        local_duration = int(item.get('duration') or 0)
        duration_diff = None
        duration_score = 0
        if local_duration and target_duration:
            duration_diff = abs(local_duration - target_duration)
            if duration_diff <= 5:
                duration_score = 3
            elif duration_diff <= 15:
                duration_score = 2
            elif duration_diff <= 30:
                duration_score = 1
        if duration_diff is not None and duration_diff > 45:
            continue
        if artist_score == 0 and (duration_diff is None or duration_diff > 3):
            continue
        total = title_score + artist_score + duration_score
        if total < 7:
            continue
        if total > best_score or (
            total == best_score and duration_diff is not None
            and (best_diff is None or duration_diff < best_diff)
        ):
            best = item
            best_score = total
            best_diff = duration_diff
    if not best:
        return None
    return {
        'filename': best['filename'],
        'title': best.get('title'),
        'artist': best.get('artist'),
        'album': best.get('album'),
        'cover': best.get('cover'),
        'duration': int(best.get('duration') or 0),
        'liked': bool(best.get('liked')),
        'playCount': int(best.get('playCount') or 0),
        'matchScore': best_score
    }

def _attach_local_matches(tracks):
    for track in tracks or []:
        if not isinstance(track, dict) or track.get('filename'):
            continue
        match = _find_local_match(
            track.get('title'), track.get('artist'), track.get('duration')
        )
        if match:
            track['local_match'] = match
    return tracks

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def safe_music_filename(raw):
    """Resolve a track filename without stripping Unicode (Cyrillic) characters.

    Only plain file names inside MUSIC_FOLDER are accepted; path separators,
    drive prefixes, dotfiles and traversal attempts are rejected.
    """
    if not isinstance(raw, str):
        return None
    name = raw.strip()
    if not name or name.startswith('.') or '\x00' in name:
        return None
    if any(sep in name for sep in ('/', '\\', ':')):
        return None
    if os.path.basename(name) != name or not allowed_file(name):
        return None
    root = os.path.realpath(MUSIC_FOLDER)
    try:
        filepath = os.path.realpath(os.path.join(root, name))
        if os.path.commonpath([root, filepath]) != root:
            return None
    except (OSError, ValueError):
        return None
    return name if os.path.isfile(filepath) else None

def safe_upload_filename(raw):
    """Keep Unicode names on upload while stripping unsafe path characters."""
    if not isinstance(raw, str):
        return None
    name = raw.strip().replace('\\', '/').rsplit('/', 1)[-1]
    if not name or name.startswith('.') or '\x00' in name:
        return None
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', name).strip(' .')
    if not name or not allowed_file(name):
        return None
    base, ext = os.path.splitext(name)
    base = base[:150].rstrip(' .') or 'track'
    return f"{base}{ext}"

def hash_password(password):
    return generate_password_hash(password)

def password_matches(stored_hash, password):
    if not stored_hash:
        return False
    if stored_hash.startswith(('scrypt:', 'pbkdf2:')):
        return check_password_hash(stored_hash, password)
    return stored_hash == hashlib.sha256(password.encode()).hexdigest()

def upgrade_password(user, password):
    if user.get('password_hash', '').startswith(('scrypt:', 'pbkdf2:')):
        return
    user['password_hash'] = hash_password(password)
    save_data(only=_FAST_SAVE)

def get_current_user():
    """Get current user from session."""
    username = session.get('username')
    if username and username in users:
        return {'username': username, **users[username]}
    return None

def require_auth(f):
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({'error': 'Требуется авторизация'}), 401
        return f(*args, **kwargs)
    return decorated

def require_role(*roles):
    def decorator(f):
        @functools.wraps(f)
        def decorated(*args, **kwargs):
            user = get_current_user()
            if not user:
                return jsonify({'error': 'Требуется авторизация'}), 401
            if user['role'] not in roles:
                return jsonify({'error': 'Недостаточно прав'}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator

load_data()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/upload', methods=['POST'])
@require_role('moderator', 'owner')
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'Нет файла'}), 400
    files = request.files.getlist('file')
    uploaded = []
    for file in files:
        if file and allowed_file(file.filename):
            filename = safe_upload_filename(file.filename)
            if not filename:
                continue
            filepath = os.path.join(MUSIC_FOLDER, filename)
            base, ext = os.path.splitext(filename)
            counter = 1
            while os.path.exists(filepath):
                filename = f"{base}_{counter}{ext}"
                filepath = os.path.join(MUSIC_FOLDER, filename)
                counter += 1
            file.save(filepath)
            _LOCAL_MATCH_CACHE.clear()
            _reset_tracks_index()
            metadata = extract_metadata(filepath)
            uploaded.append(metadata)
    return jsonify({'uploaded': uploaded, 'count': len(uploaded)})

@app.route('/api/tracks')
@require_auth
def get_tracks():
    tracks = get_all_tracks()
    return jsonify(tracks)

@app.route('/api/play', methods=['POST'])
@require_auth
def record_play():
    data = request.get_json(silent=True) or {}
    filename = safe_music_filename(data.get('filename'))
    if not filename:
        return jsonify({'error': 'Трек не найден'}), 404
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    entry = play_history.setdefault(filename, {'play_count': 0, 'last_played': None})
    entry['play_count'] = int(entry.get('play_count', 0)) + 1
    entry['last_played'] = now
    save_data(only=_FAST_SAVE)
    return jsonify({'success': True, 'playCount': entry['play_count'], 'lastPlayed': now})

@app.route('/api/like', methods=['POST'])
@require_auth
def toggle_like():
    data = request.get_json(silent=True) or {}
    filename = data.get('filename')
    if not filename:
        return jsonify({'error': 'Нет имени файла'}), 400
    if filename in likes:
        likes.remove(filename)
        liked = False
    else:
        likes.add(filename)
        liked = True
    save_data(only=_FAST_SAVE)
    return jsonify({'liked': liked})

@app.route('/api/search')
@require_auth
def search_tracks():
    query = request.args.get('q', '').lower()
    tracks = get_all_tracks()
    if not query:
        return jsonify(tracks)
    found = [t for t in tracks
             if query in (t.get('title') or '').lower()
             or query in (t.get('artist') or '').lower()
             or query in (t.get('album') or '').lower()
             or query in (t.get('filename') or '').lower()]
    return jsonify(found)

@app.route('/api/search/online')
@require_auth
def search_online():
    query = request.args.get('q', '')
    limit = request.args.get('limit', '20')
    if not query:
        return jsonify([])
    try:
        url = f"https://itunes.apple.com/search?term={requests.utils.quote(query)}&media=music&limit={limit}"
        response = requests.get(url, timeout=5)
        results = response.json()
        tracks = []
        for item in results.get('results', []):
            tracks.append({
                'title': item.get('trackName', 'Unknown'),
                'artist': item.get('artistName', 'Unknown'),
                'album': item.get('collectionName', 'Unknown'),
                'cover': item.get('artworkUrl100', '').replace('100x100', '500x500'),
                'preview': item.get('previewUrl'),
                'duration': item.get('trackTimeMillis', 0) // 1000,
                'external': True,
                'external_id': item.get('trackId')
            })
        return jsonify(_attach_local_matches(tracks))
    except:
        return jsonify([])

@app.route('/api/local/match')
@require_auth
def match_local_track():
    """Return the local file matching an external track, if one exists."""
    title = (request.args.get('title') or '').strip()
    artist = (request.args.get('artist') or '').strip()
    duration = request.args.get('duration', type=int)
    if not title:
        return jsonify({'match': None})
    return jsonify({'match': _find_local_match(title, artist, duration)})

# ═══════════════════════════════════════════════════════════════════
# SEARCH — unified artists + tracks + albums via Deezer public API
# ═══════════════════════════════════════════════════════════════════

_DEEZER_CACHE = {}
_DEEZER_CACHE_TTL = 300  # 5 minutes

def _deezer_get(path, params=None, timeout=6):
    """Call Deezer public API with simple TTL cache. No auth needed."""
    import time as _t
    cache_key = f"{path}|{sorted((params or {}).items())}"
    now = _t.time()
    if cache_key in _DEEZER_CACHE:
        ts, data = _DEEZER_CACHE[cache_key]
        if now - ts < _DEEZER_CACHE_TTL:
            return data
    url = f"https://api.deezer.com{path}"
    try:
        resp = requests.get(url, params=params or {}, timeout=timeout,
                            headers={'User-Agent': 'Nimbify/1.0'})
        if resp.status_code == 200:
            data = resp.json()
            # Keep cache bounded
            if len(_DEEZER_CACHE) > 200:
                _DEEZER_CACHE.clear()
            _DEEZER_CACHE[cache_key] = (now, data)
            return data
    except Exception:
        pass
    return None

def _deezer_track_item(tr):
    art = (tr.get('artist') or {})
    alb = (tr.get('album') or {})
    return {
        'id': tr.get('id'),
        'title': tr.get('title') or tr.get('title_short') or 'Unknown',
        'artist': art.get('name', 'Unknown'),
        'artist_id': art.get('id'),
        'album': alb.get('title', ''),
        'album_id': alb.get('id'),
        'cover': alb.get('cover_xl') or alb.get('cover_big') or alb.get('cover_medium') or alb.get('cover'),
        'preview': tr.get('preview'),
        'duration': tr.get('duration', 0),
        'source': 'deezer',
        'external': True
    }

def _deezer_artist_item(ar):
    return {
        'id': ar.get('id'),
        'name': ar.get('name', 'Unknown'),
        'picture': ar.get('picture_xl') or ar.get('picture_big') or ar.get('picture_medium') or ar.get('picture'),
        'fans': ar.get('nb_fan', 0),
        'albums_count': ar.get('nb_album', 0),
        'source': 'deezer'
    }

def _deezer_album_item(al):
    art = (al.get('artist') or {})
    return {
        'id': al.get('id'),
        'title': al.get('title', 'Unknown'),
        'artist': art.get('name', 'Unknown'),
        'artist_id': art.get('id'),
        'cover': al.get('cover_xl') or al.get('cover_big') or al.get('cover_medium') or al.get('cover'),
        'tracks_count': al.get('nb_tracks', 0),
        'release_date': al.get('release_date', ''),
        'source': 'deezer'
    }

@app.route('/api/search/all')
@require_auth
def search_all():
    """Unified search: local tracks + Deezer artists + tracks + albums."""
    query = (request.args.get('q') or '').strip()
    if not query:
        return jsonify({'query': '', 'local': [], 'artists': [], 'tracks': [], 'albums': []})

    # 1. Local library matches
    local_tracks = []
    try:
        q_lower = query.lower()
        for filename in os.listdir(MUSIC_FOLDER):
            if allowed_file(filename):
                filepath = os.path.join(MUSIC_FOLDER, filename)
                md = extract_metadata(filepath)
                if (q_lower in md['title'].lower()
                        or q_lower in md['artist'].lower()
                        or q_lower in (md.get('album') or '').lower()):
                    md['liked'] = filename in likes
                    md['source'] = 'local'
                    local_tracks.append(md)
                    if len(local_tracks) >= 50:
                        break
    except Exception:
        pass

    # 2. Deezer — run three independent searches
    artists, tracks, albums = [], [], []

    art_data = _deezer_get('/search/artist', {'q': query, 'limit': 8})
    if art_data and isinstance(art_data.get('data'), list):
        artists = [_deezer_artist_item(a) for a in art_data['data']]

    tr_data = _deezer_get('/search/track', {'q': query, 'limit': 30})
    if tr_data and isinstance(tr_data.get('data'), list):
        tracks = [_deezer_track_item(t) for t in tr_data['data']]

    al_data = _deezer_get('/search/album', {'q': query, 'limit': 10})
    if al_data and isinstance(al_data.get('data'), list):
        albums = [_deezer_album_item(a) for a in al_data['data']]

    # 3. iTunes fallback for previews if Deezer returned nothing
    if not tracks:
        try:
            url = f"https://itunes.apple.com/search?term={requests.utils.quote(query)}&media=music&limit=20"
            response = requests.get(url, timeout=5)
            results = response.json()
            for item in results.get('results', []):
                tracks.append({
                    'id': item.get('trackId'),
                    'title': item.get('trackName', 'Unknown'),
                    'artist': item.get('artistName', 'Unknown'),
                    'artist_id': item.get('artistId'),
                    'album': item.get('collectionName', ''),
                    'cover': (item.get('artworkUrl100', '') or '').replace('100x100', '500x500'),
                    'preview': item.get('previewUrl'),
                    'duration': item.get('trackTimeMillis', 0) // 1000,
                    'source': 'itunes',
                    'external': True
                })
        except Exception:
            pass

    _attach_local_matches(tracks)

    return jsonify({
        'query': query,
        'local': local_tracks,
        'artists': artists,
        'tracks': tracks,
        'albums': albums
    })

@app.route('/api/artist/<int:artist_id>')
@require_auth
def get_artist(artist_id):
    """Full artist info + top tracks + albums."""
    info = _deezer_get(f'/artist/{artist_id}')
    if not info or info.get('error'):
        return jsonify({'error': 'Артист не найден'}), 404

    top = _deezer_get(f'/artist/{artist_id}/top', {'limit': 20}) or {}
    albums = _deezer_get(f'/artist/{artist_id}/albums', {'limit': 25}) or {}
    related = _deezer_get(f'/artist/{artist_id}/related', {'limit': 8}) or {}
    top_tracks = _attach_local_matches([_deezer_track_item(t) for t in (top.get('data') or [])])

    return jsonify({
        'id': info.get('id'),
        'name': info.get('name'),
        'picture': info.get('picture_xl') or info.get('picture_big') or info.get('picture_medium'),
        'fans': info.get('nb_fan', 0),
        'albums_count': info.get('nb_album', 0),
        'top_tracks': top_tracks,
        'albums': [_deezer_album_item(a) for a in (albums.get('data') or [])],
        'related': [_deezer_artist_item(a) for a in (related.get('data') or [])]
    })

@app.route('/api/album/<int:album_id>')
@require_auth
def get_album(album_id):
    """Album info + tracks."""
    info = _deezer_get(f'/album/{album_id}')
    if not info or info.get('error'):
        return jsonify({'error': 'Альбом не найден'}), 404
    art = info.get('artist') or {}
    tracks_data = info.get('tracks') or {}
    tracks = []
    for t in (tracks_data.get('data') or []):
        tracks.append({
            'id': t.get('id'),
            'title': t.get('title') or 'Unknown',
            'artist': (t.get('artist') or art).get('name', art.get('name', 'Unknown')),
            'artist_id': (t.get('artist') or art).get('id', art.get('id')),
            'album': info.get('title', ''),
            'album_id': info.get('id'),
            'cover': info.get('cover_xl') or info.get('cover_big') or info.get('cover_medium'),
            'preview': t.get('preview'),
            'duration': t.get('duration', 0),
            'track_position': t.get('track_position', 0),
            'source': 'deezer',
            'external': True
        })
    _attach_local_matches(tracks)
    return jsonify({
        'id': info.get('id'),
        'title': info.get('title'),
        'artist': art.get('name', 'Unknown'),
        'artist_id': art.get('id'),
        'cover': info.get('cover_xl') or info.get('cover_big') or info.get('cover_medium'),
        'tracks_count': info.get('nb_tracks', 0),
        'release_date': info.get('release_date', ''),
        'duration': info.get('duration', 0),
        'tracks': tracks
    })

def _parse_m3u_playlist(file_path):
    """Parse M3U/M3U8 playlist file and extract tracks."""
    tracks = []
    try:
        # Try UTF-8 first, then fallback to other encodings
        content = None
        for encoding in ['utf-8', 'utf-8-sig', 'cp1251', 'latin-1']:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read()
                break
            except UnicodeDecodeError:
                continue
        
        if content is None:
            return "Не удалось прочитать файл (кодировка)", []
        
        lines = content.strip().split('\n')
        current_title = None
        current_artist = None
        current_duration = 0
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            if line.startswith('#EXTINF:'):
                # Parse EXTINF: #EXTINF:123,Artist - Title
                inf_part = line[8:]  # Remove '#EXTINF:'
                
                # Extract duration
                comma_idx = inf_part.find(',')
                if comma_idx > 0:
                    try:
                        current_duration = int(inf_part[:comma_idx])
                    except:
                        current_duration = 0
                    info = inf_part[comma_idx + 1:]
                else:
                    info = inf_part
                
                # Parse artist - title
                if ' - ' in info:
                    parts = info.split(' - ', 1)
                    current_artist = parts[0].strip()
                    current_title = parts[1].strip()
                else:
                    current_title = info
                    current_artist = ''
                    
            elif line.startswith('#'):
                continue
            else:
                # This is a file path or URL
                if current_title:
                    # Try to match to local file
                    matched = None
                    # Check if the path points to a local file we have
                    basename = os.path.basename(line)
                    for filename in os.listdir(MUSIC_FOLDER):
                        if allowed_file(filename):
                            if filename.lower() == basename.lower():
                                filepath = os.path.join(MUSIC_FOLDER, filename)
                                meta = extract_metadata(filepath)
                                matched = {
                                    'title': meta['title'],
                                    'artist': meta['artist'],
                                    'album': meta['album'],
                                    'cover': meta['cover'],
                                    'duration': meta['duration'],
                                    'external': False,
                                    'filename': filename
                                }
                                break
                    
                    if not matched:
                        # Use parsed info, try to enrich from iTunes
                        cover = None
                        duration = current_duration
                        if current_title and current_artist:
                            itunes_result = _search_itunes_for_track(current_title, current_artist)
                            if itunes_result:
                                cover = itunes_result.get('cover')
                                if itunes_result.get('duration'):
                                    duration = itunes_result['duration']
                        
                        matched = {
                            'title': current_title,
                            'artist': current_artist if current_artist else 'Неизвестный артист',
                            'album': '',
                            'cover': cover,
                            'duration': duration,
                            'external': True,
                            'source': 'm3u',
                            'filename': None
                        }
                    
                    tracks.append(matched)
                    current_title = None
                    current_artist = None
                    current_duration = 0
        
        return None, tracks
        
    except Exception as e:
        return f"Ошибка парсинга M3U: {str(e)}", []


def _get_spotify_token():
    """Get a Spotify access token using client credentials flow."""
    global _spotify_token, _spotify_token_expiry
    import time as _time
    if _spotify_token and _time.time() < _spotify_token_expiry:
        return _spotify_token
    if not SPOTIFY_CLIENT_ID or not SPOTIFY_CLIENT_SECRET:
        return None
    try:
        resp = requests.post('https://accounts.spotify.com/api/token', data={
            'grant_type': 'client_credentials'
        }, auth=(SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET), timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            _spotify_token = data['access_token']
            _spotify_token_expiry = _time.time() + data['expires_in'] - 60
            return _spotify_token
    except:
        pass
    return None


def _fetch_spotify_playlist(playlist_id):
    """Fetch playlist tracks via Spotify Web API."""
    token = _get_spotify_token()
    if not token:
        # Fallback to page scraping if no API credentials
        return _fetch_spotify_playlist_fallback(playlist_id)
    try:
        headers = {'Authorization': f'Bearer {token}'}
        # Get playlist info
        pl_resp = requests.get(f'https://api.spotify.com/v1/playlists/{playlist_id}',
                               headers=headers, timeout=15)
        if pl_resp.status_code == 403:
            # Spotify restricted Web API to Premium-owned apps in late 2025
            body = (pl_resp.text or '').lower()
            if 'premium' in body:
                return None, (
                    "Spotify Web API теперь требует Premium у владельца приложения "
                    "(ограничение введено в ноябре 2025). Без Premium используй M3U-импорт: "
                    "экспортируй плейлист в стороннем сервисе и загрузи как .m3u."
                )
            return None, "Spotify API: доступ запрещён (403)"
        if pl_resp.status_code == 404:
            return None, "Плейлист не найден. Проверь ссылку и что плейлист публичный."
        if pl_resp.status_code != 200:
            return None, f"Spotify API error: {pl_resp.status_code}"
        pl_data = pl_resp.json()
        name = pl_data.get('name', 'Spotify Playlist')
        tracks = []
        # Get all tracks (pagination)
        items_url = pl_data.get('tracks', {}).get('href')
        while items_url:
            items_resp = requests.get(items_url, headers=headers, timeout=15)
            if items_resp.status_code != 200:
                break
            items_data = items_resp.json()
            for item in items_data.get('items', []):
                track_info = item.get('track')
                if not track_info:
                    continue
                artists = track_info.get('artists', [])
                artist_name = ', '.join(a.get('name', '') for a in artists if a.get('name'))
                album = track_info.get('album', {})
                cover = None
                if album and album.get('images'):
                    cover = album['images'][0].get('url')
                tracks.append({
                    'title': track_info.get('name', ''),
                    'artist': artist_name or 'Неизвестный артист',
                    'album': album.get('name', '') if album else '',
                    'cover': cover,
                    'duration': (track_info.get('duration_ms', 0) or 0) // 1000,
                    'external': True,
                    'source': 'spotify',
                    'filename': None,
                    'spotify_id': track_info.get('id')
                })
            items_url = items_data.get('next')
            # Safety limit
            if len(tracks) >= 500:
                break
        return name, tracks
    except Exception as e:
        return None, f"Ошибка Spotify API: {str(e)}"


def _fetch_spotify_playlist_fallback(playlist_id):
    """Fallback: use the public embed page — it ships full track JSON in __NEXT_DATA__."""
    import re as _re
    import json as _json
    UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'

    try:
        embed_url = f"https://open.spotify.com/embed/playlist/{playlist_id}"
        resp = requests.get(embed_url, timeout=15, headers={'User-Agent': UA, 'Accept-Language': 'en-US,en;q=0.9'})
        if resp.status_code != 200:
            return None, f"Spotify embed недоступен (HTTP {resp.status_code}). Сделай плейлист публичным."

        m = _re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', resp.text, _re.DOTALL)
        if not m:
            return None, "Spotify изменил формат страницы. Настрой SPOTIFY_CLIENT_ID/SECRET в переменных окружения."

        try:
            data = _json.loads(m.group(1))
        except _json.JSONDecodeError:
            return None, "Не удалось распарсить данные Spotify"

        page_props = (data.get('props', {}) or {}).get('pageProps', {}) or {}
        # Detect geo-block / unavailable playlist
        if page_props.get('status') in (451, 404, 403):
            return None, (
                "Spotify недоступен с текущего сервера (geo-блок). "
                "Добавь SPOTIFY_CLIENT_ID и SPOTIFY_CLIENT_SECRET в переменные окружения — "
                "тогда импорт пойдёт через официальный API."
            )

        entity = page_props.get('state', {}).get('data', {}).get('entity', {}) or {}
        name = entity.get('name') or entity.get('title') or 'Spotify Playlist'
        track_list = entity.get('trackList') or []

        tracks = []
        for t in track_list:
            artist_arr = t.get('artists') or []
            artist_name = ', '.join(a.get('name', '') for a in artist_arr if a.get('name'))
            if not artist_name:
                artist_name = t.get('subtitle') or 'Неизвестный артист'

            cover_url = None
            vi = (t.get('visualIdentity') or {}).get('image') or []
            if vi:
                cover_url = vi[0].get('url')

            tracks.append({
                'title': t.get('title') or t.get('name') or '',
                'artist': artist_name,
                'album': '',
                'cover': cover_url,
                'duration': (t.get('duration', 0) or 0) // 1000,
                'external': True,
                'source': 'spotify',
                'filename': None,
                'preview_url': t.get('audioPreview', {}).get('url') if isinstance(t.get('audioPreview'), dict) else None
            })

        if tracks:
            return name, tracks

        # Empty list but name found — likely private/region-locked
        return None, f"Плейлист «{name}» пуст или приватный. Сделай его публичным."
    except requests.Timeout:
        return None, "Spotify не отвечает. Попробуй позже."
    except Exception as e:
        return None, f"Ошибка Spotify: {str(e)}"


def _search_itunes_for_track(title, artist, limit=3):
    """Search iTunes for a specific track to get cover/duration."""
    try:
        query = f"{artist} {title}"
        url = f"https://itunes.apple.com/search?term={requests.utils.quote(query)}&media=music&limit={limit}"
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            results = resp.json().get('results', [])
            if results:
                item = results[0]
                return {
                    'title': item.get('trackName', title),
                    'artist': item.get('artistName', artist),
                    'album': item.get('collectionName', ''),
                    'cover': item.get('artworkUrl100', '').replace('100x100', '500x500') or None,
                    'duration': item.get('trackTimeMillis', 0) // 1000,
                    'external': True,
                    'source': 'itunes',
                    'filename': None
                }
    except:
        pass
    return None


def _match_track_to_local(track_info):
    """Try to match a track to a local file."""
    title_lower = track_info['title'].lower().strip()
    artist_lower = track_info['artist'].lower().strip()
    
    for filename in os.listdir(MUSIC_FOLDER):
        if not allowed_file(filename):
            continue
        filepath = os.path.join(MUSIC_FOLDER, filename)
        meta = extract_metadata(filepath)
        meta_title = meta['title'].lower().strip()
        meta_artist = meta['artist'].lower().strip()
        
        # Check artist match and title similarity
        artist_match = (artist_lower in meta_artist or meta_artist in artist_lower or
                       artist_lower.split()[0] == meta_artist.split()[0] if artist_lower and meta_artist else False)
        
        # Check title similarity (word overlap)
        title_words = set(title_lower.split())
        meta_title_words = set(meta_title.split())
        if title_words and meta_title_words:
            overlap = len(title_words & meta_title_words) / max(len(title_words), len(meta_title_words))
        else:
            overlap = 0
        
        if artist_match and overlap >= 0.5:
            return {
                'title': meta['title'],
                'artist': meta['artist'],
                'album': meta['album'],
                'cover': meta['cover'],
                'duration': meta['duration'],
                'external': False,
                'filename': filename
            }
    
    return None


def _fetch_apple_music_playlist(playlist_id):
    """Fetch Apple Music playlist by scraping the server-rendered JSON blob."""
    import re as _re
    import json as _json
    UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15'

    # Normalize playlist_id — Apple Music uses either pl.XXX or raw XXX
    if not playlist_id.startswith('pl.'):
        playlist_id = f"pl.{playlist_id}"

    # Try multiple country variants — U.S. is most reliable for public curated playlists
    urls = [
        f"https://music.apple.com/us/playlist/_/{playlist_id}",
        f"https://music.apple.com/ru/playlist/_/{playlist_id}",
        f"https://music.apple.com/playlist/{playlist_id}",
    ]

    last_err = None
    for url in urls:
        try:
            resp = requests.get(url, timeout=15, headers={
                'User-Agent': UA,
                'Accept': 'text/html,application/xhtml+xml',
                'Accept-Language': 'en-US,en;q=0.9',
            })
            if resp.status_code != 200:
                last_err = f"HTTP {resp.status_code}"
                continue

            html = resp.text
            name = None
            tracks = []

            # Pattern 1: <script id="serialized-server-data" type="application/json">
            ssr = _re.search(
                r'<script[^>]+id="serialized-server-data"[^>]*>(.*?)</script>',
                html, _re.DOTALL
            )
            if ssr:
                try:
                    ssr_data = _json.loads(ssr.group(1))
                    # Traverse the tree looking for songs
                    blob = _json.dumps(ssr_data)
                    # Find all song-like entries
                    song_ids = _re.findall(r'"songId"\s*:\s*"(\d+)"', blob)
                    _ = song_ids  # may be used for enrichment
                    # Extract names via tree walk
                    def walk(node, collected):
                        if isinstance(node, dict):
                            if node.get('@type') == 'lockup' or node.get('type') == 'song':
                                track = _apple_extract_song(node)
                                if track:
                                    collected.append(track)
                            for v in node.values():
                                walk(v, collected)
                        elif isinstance(node, list):
                            for v in node:
                                walk(v, collected)
                    walk(ssr_data, tracks)

                    # Playlist name
                    name_m = _re.search(r'"seoData"\s*:.*?"title"\s*:\s*"([^"]+)"', blob)
                    if name_m:
                        name = name_m.group(1)
                except _json.JSONDecodeError:
                    pass

            # Pattern 2: JSON-LD fallback
            if not tracks:
                ldjson = _re.findall(
                    r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>',
                    html, _re.DOTALL
                )
                for block in ldjson:
                    try:
                        ld = _json.loads(block)
                        if isinstance(ld, dict) and ld.get('@type') in ('MusicPlaylist', 'ItemList'):
                            if not name:
                                name = ld.get('name')
                            items = ld.get('track') or ld.get('itemListElement') or []
                            for it in items:
                                if isinstance(it, dict) and it.get('@type') == 'ListItem':
                                    it = it.get('item', {})
                                if not isinstance(it, dict):
                                    continue
                                title = it.get('name', '')
                                performer = it.get('byArtist') or it.get('performer') or {}
                                if isinstance(performer, list) and performer:
                                    performer = performer[0]
                                artist = performer.get('name', '') if isinstance(performer, dict) else ''
                                cover = None
                                img = it.get('image')
                                if isinstance(img, dict):
                                    cover = img.get('url')
                                elif isinstance(img, str):
                                    cover = img
                                # Duration in ISO8601
                                dur = 0
                                if it.get('duration'):
                                    dur = _parse_iso_duration(it['duration'])
                                tracks.append({
                                    'title': title,
                                    'artist': artist or 'Неизвестный артист',
                                    'album': '',
                                    'cover': cover,
                                    'duration': dur,
                                    'external': True,
                                    'source': 'apple',
                                    'filename': None
                                })
                    except _json.JSONDecodeError:
                        continue

            # Pattern 3: meta og:title fallback for name
            if not name:
                title_match = _re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html)
                if title_match:
                    name = title_match.group(1)
                else:
                    title_match = _re.search(r'<title[^>]*>([^<]+)</title>', html)
                    if title_match:
                        name = title_match.group(1).split('—')[0].split('|')[0].strip()

            if tracks:
                return name or 'Apple Music Playlist', tracks
        except Exception as e:
            last_err = str(e)
            continue

    return None, f"Не удалось получить треки Apple Music ({last_err or 'нет данных'}). Плейлист должен быть публичным/кураторским."


def _apple_extract_song(node):
    """Extract a track dict from an Apple Music lockup/song node."""
    if not isinstance(node, dict):
        return None
    attrs = node.get('attributes') or node
    title = attrs.get('name') or attrs.get('title')
    if not title:
        return None
    artist = attrs.get('artistName') or attrs.get('artist') or ''
    album = attrs.get('albumName') or attrs.get('album') or ''
    duration = (attrs.get('durationInMillis', 0) or attrs.get('duration', 0) or 0)
    if duration > 5000:
        duration = duration // 1000
    artwork = attrs.get('artwork') or {}
    cover = None
    if isinstance(artwork, dict) and artwork.get('url'):
        cover = artwork['url'].replace('{w}x{h}', '500x500').replace('{f}', 'jpg')
    return {
        'title': title,
        'artist': artist or 'Неизвестный артист',
        'album': album,
        'cover': cover,
        'duration': int(duration),
        'external': True,
        'source': 'apple',
        'filename': None
    }


def _parse_iso_duration(iso):
    """Parse ISO 8601 duration (PT3M45S) to seconds."""
    import re as _re
    m = _re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', iso or '')
    if not m:
        return 0
    h, mi, s = (int(x) if x else 0 for x in m.groups())
    return h * 3600 + mi * 60 + s


def _fetch_yandex_playlist(user_id, playlist_kiid):
    """Fetch Yandex Music playlist via the public handler endpoint (returns JSON directly)."""
    import json as _json
    UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    headers = {
        'User-Agent': UA,
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'ru-RU,ru;q=0.9,en;q=0.8',
        'X-Retpath-Y': f'https://music.yandex.ru/users/{user_id}/playlists/{playlist_kiid}',
        'Referer': f'https://music.yandex.ru/users/{user_id}/playlists/{playlist_kiid}',
    }

    # Primary: public handler JSON endpoint — still works without auth for public playlists
    handler_url = f"https://music.yandex.ru/handlers/playlist.jsx?owner={user_id}&kinds={playlist_kiid}&light=true&lang=ru"
    try:
        resp = requests.get(handler_url, timeout=15, headers=headers)
        if resp.status_code == 200:
            try:
                js = resp.json()
            except _json.JSONDecodeError:
                js = None
            if isinstance(js, dict):
                pl = js.get('playlist') or js
                name = pl.get('title') or pl.get('name') or 'Яндекс.Музыка Плейлист'
                raw_tracks = pl.get('tracks') or []
                tracks = []
                for t in raw_tracks:
                    if 'track' in t and isinstance(t.get('track'), dict):
                        t = t['track']
                    artists = t.get('artists') or []
                    artist_name = ', '.join(a.get('name', '') for a in artists if a.get('name'))
                    albums = t.get('albums') or []
                    album_name = albums[0].get('title', '') if albums else ''
                    cover_uri = None
                    if albums and albums[0].get('coverUri'):
                        cover_uri = 'https://' + albums[0]['coverUri'].replace('%%', '400x400')
                    elif t.get('coverUri'):
                        cover_uri = 'https://' + t['coverUri'].replace('%%', '400x400')
                    tracks.append({
                        'title': t.get('title') or '',
                        'artist': artist_name or 'Неизвестный артист',
                        'album': album_name,
                        'cover': cover_uri,
                        'duration': int((t.get('durationMs') or 0) / 1000),
                        'external': True,
                        'source': 'yandex',
                        'filename': None,
                        'yandex_id': t.get('id')
                    })
                if tracks:
                    return name, tracks
    except requests.Timeout:
        pass
    except Exception:
        pass

    # Fallback: scrape share page for initial state
    try:
        share_url = f"https://music.yandex.ru/users/{user_id}/playlists/{playlist_kiid}"
        resp = requests.get(share_url, timeout=15, headers={
            'User-Agent': UA,
            'Accept-Language': 'ru-RU,ru;q=0.9,en;q=0.8',
        })
        
        if resp.status_code == 200:
            import re as _re
            # Try to extract playlist name
            title_match = _re.search(r'<title[^>]*>([^<]+)</title>', resp.text)
            name = title_match.group(1).replace('— Яндекс.Музыка', '').replace('— Yandex Music', '').strip() if title_match else 'Яндекс.Музыка Плейлист'
            
            tracks = []
            
            # Pattern 1: Look for musicData JSON in the page
            # Yandex embeds track data in window.mutations or in script tags
            # Try to find the JSON blob with track info
            json_blob = _re.search(r'window\.initialState\s*=\s*({.*?});\s*</script>', resp.text, _re.DOTALL)
            if json_blob:
                try:
                    import json as _json
                    state = _json.loads(json_blob.group(1))
                    playlist_obj = state.get('playlist', {})
                    if not name or name == 'Яндекс.Музыка Плейлист':
                        name = playlist_obj.get('title', name)
                    tracks_data = playlist_obj.get('tracks', [])
                    for track in tracks_data:
                        track_info = track.get('track', {})
                        artists = track_info.get('artists', [])
                        artist_name = ', '.join(a.get('name', '') for a in artists if a.get('name'))
                        albums = track_info.get('albums', [])
                        album_name = albums[0].get('title', '') if albums else ''
                        cover_uri = None
                        if albums and albums[0].get('coverUri'):
                            cover_uri = f"https://{albums[0]['coverUri']}"
                        elif track_info.get('coverUri'):
                            cover_uri = f"https://{track_info['coverUri']}"
                        
                        # Get cover from og:image fallback
                        duration_ms = track_info.get('durationMs', 0)
                        duration_s = int(duration_ms / 1000) if duration_ms else 0
                        
                        tracks.append({
                            'title': track_info.get('title', ''),
                            'artist': artist_name or 'Неизвестный артист',
                            'album': album_name,
                            'cover': cover_uri,
                            'duration': duration_s,
                            'external': True,
                            'source': 'yandex',
                            'filename': None
                        })
                except:
                    pass
            
            # Pattern 2: Look for track data in page scripts (fallback)
            if not tracks:
                # Try to find JSON with "title" and "artists" pattern
                # Yandex Music uses various JSON structures
                track_matches = _re.findall(
                    r'"title"\s*:\s*"([^"]+)"\s*,\s*"artists"\s*:\s*\[\s*\{\s*"name"\s*:\s*"([^"]+)"',
                    resp.text
                )
                for track_name, artist_name in track_matches[:100]:
                    tracks.append({
                        'title': track_name,
                        'artist': artist_name,
                        'album': '',
                        'cover': None,
                        'duration': 0,
                        'external': True,
                        'source': 'yandex',
                        'filename': None
                    })
            
            # Pattern 3: Try to find og:image for covers and enrich tracks
            if tracks:
                og_image = _re.findall(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', resp.text)
                if og_image and not tracks[0].get('cover'):
                    # Use first og:image as playlist cover
                    playlist_cover = og_image[0]
                    # Try to find individual track covers
                    cover_matches = _re.findall(r'"coverUri"\s*:\s*"([^"]+)"', resp.text)
                    for i, track in enumerate(tracks):
                        if not track.get('cover') and i < len(cover_matches):
                            track['cover'] = f"https://{cover_matches[i]}"
            
            if tracks:
                return name, tracks
            
            return name, []
        
        return None, "Не удалось получить плейлист Яндекс.Музыки"
    except Exception as e:
        return None, f"Ошибка: {str(e)}"


# ═══════════════════════════════════════════════════════════════════
# NOW PLAYING — multi-platform activity inspired by reSwaga
_NOW_PLAYING_PLATFORMS = {
    'spotify': 'Spotify / stats.fm', 'lastfm': 'Last.fm', 'yandex': 'Яндекс.Музыка',
    'vk': 'VK Музыка'
}
_NOW_PLAYING_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36'
_NOW_PLAYING_KEY = '19e0b83fb81f7043c02e4f070848a57a'
_NOW_PLAYING_FETCHERS = {}


def _now_playing_normalize(platform, item):
    if not item:
        return None
    artist = item.get('artist') or []
    if not isinstance(artist, list):
        artist = [artist]
    artist = ', '.join(str(a).strip() for a in artist if str(a).strip()) or 'Неизвестный исполнитель'
    return {
        'active': bool(item.get('active')), 'platform': platform,
        'title': str(item.get('title') or '').strip()[:180] or 'Без названия',
        'artist': artist[:220], 'album': str(item.get('album') or '').strip()[:180] or None,
        'cover': item.get('thumbnail') or item.get('cover') or None,
        'duration': max(0, int(item.get('duration') or 0)),
        'progress': max(0, int(item.get('progress') or 0)),
        'link': item.get('link') or None, 'source': platform
    }


def _fetch_lastfm(conn):
    response = requests.get('https://ws.audioscrobbler.com/2.0', params={
        'method': 'user.getrecenttracks', 'user': conn['credential'],
        'api_key': _NOW_PLAYING_KEY, 'format': 'json', 'limit': 2
    }, headers={'User-Agent': _NOW_PLAYING_UA}, timeout=6)
    response.raise_for_status()
    payload = response.json()
    if payload.get('error'):
        raise ValueError(payload.get('message') or 'Last.fm отклонил запрос')
    raw = ((payload.get('recenttracks') or {}).get('track') or [None])[0]
    if not raw:
        return None
    images = {str(i.get('size') or ''): i.get('#text') for i in raw.get('image', []) if i.get('#text')}
    return {
        'active': ((raw.get('@attr') or {}).get('nowplaying') == 'true'),
        'title': raw.get('name'), 'artist': (raw.get('artist') or {}).get('#text') or '',
        'album': (raw.get('album') or {}).get('#text') or '',
        'thumbnail': images.get('extralarge') or images.get('large') or images.get('mega') or '',
        'link': raw.get('url'), 'duration': 0, 'progress': 0
    }


def _fetch_statsfm(conn):
    username = requests.utils.quote(conn['credential'], safe='')
    response = requests.get(
        f'https://api.stats.fm/api/v1/users/{username}/streams/current',
        headers={'Authorization': f'Bearer {conn["credential"]}', 'User-Agent': _NOW_PLAYING_UA}, timeout=6)
    response.raise_for_status()
    item = response.json().get('item') or {}
    track = item.get('track') or {}
    spotify_ids = (track.get('externalIds') or {}).get('spotify') or []
    artists = ', '.join(a.get('name') for a in track.get('artists', []) if a.get('name'))
    return {
        'active': bool(item.get('isPlaying')), 'title': track.get('name'), 'artist': artists,
        'album': (track.get('albums') or [{}])[0].get('name') if track.get('albums') else '',
        'thumbnail': str(track.get('image') or '').replace('{w}', '640').replace('{h}', '640'),
        'link': f'https://open.spotify.com/track/{spotify_ids[0]}' if spotify_ids else None,
        'duration': int(track.get('durationMs') or 0) // 1000,
        'progress': int(item.get('progressMs') or 0) // 1000
    }


def _fetch_yandex(conn):
    response = requests.get('https://track.mipoh.gay/get_current_track_beta',
        headers={'ya-token': conn['credential'], 'Accept': 'application/json', 'User-Agent': _NOW_PLAYING_UA}, timeout=6)
    response.raise_for_status()
    data = response.json()
    track = data.get('track') or {}
    cover = track.get('img') or track.get('thumbnail') or ''
    if cover.startswith('//'): cover = 'https:' + cover
    elif cover.startswith('/'): cover = 'https://' + cover.lstrip('/')
    return {
        'active': bool(data.get('is_active') or data.get('active')), 'title': track.get('title') or track.get('name'),
        'artist': track.get('artist') or track.get('artists'), 'album': track.get('album'), 'thumbnail': cover,
        'link': f"https://music.yandex.ru/track/{track.get('id')}" if track.get('id') else None,
        'duration': int(track.get('duration') or 0), 'progress': int(data.get('progress_ms') or 0) // 1000
    }


def _fetch_vk(conn):
    response = requests.get('https://api.vk.ru/method/users.get', params={
        'fields': 'status_audio', 'access_token': conn['credential'], 'v': '5.199'
    }, headers={'User-Agent': _NOW_PLAYING_UA}, timeout=6)
    response.raise_for_status()
    payload = response.json()
    if payload.get('error'):
        raise ValueError(payload['error'].get('error_msg') or 'VK отклонил запрос')
    audio = (((payload.get('response') or {}).get('items') or [{}])[0]).get('status_audio')
    if not audio:
        return None
    album = audio.get('album') or {}
    key = f"_{audio['access_key']}" if audio.get('access_key') else ''
    return {'active': True, 'title': audio.get('title'), 'artist': audio.get('artist'),
            'album': album.get('title'), 'thumbnail': album.get('thumb', {}).get('photo_600'),
            'link': f"https://vk.ru/audio{audio.get('owner_id')}_{audio.get('id')}{key}",
            'duration': int(audio.get('duration') or 0), 'progress': 0}


_NOW_PLAYING_FETCHERS.update({'spotify': _fetch_statsfm, 'lastfm': _fetch_lastfm,
                              'yandex': _fetch_yandex, 'vk': _fetch_vk})


def _poll_now_playing_connection(conn):
    platform = conn.get('platform')
    fetcher = _NOW_PLAYING_FETCHERS.get(platform)
    if not fetcher or not conn.get('enabled', True) or not conn.get('credential'):
        return None
    try:
        return _now_playing_normalize(platform, fetcher(conn))
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else 0
        return {'platform': platform, 'active': False, 'title': '', 'artist': '',
                'error': f'HTTP {status}', 'status': 'unauthorized' if status in (401, 403) else 'error'}
    except Exception as exc:
        return {'platform': platform, 'active': False, 'title': '', 'artist': '',
                'error': str(exc)[:120], 'status': 'error'}


def _now_playing_user_bucket(username):
    connections = now_playing_config.setdefault('connections', {})
    if not isinstance(connections, dict):
        now_playing_config['connections'] = {}
        connections = now_playing_config['connections']
    return connections.setdefault(username, [])


def _now_playing_local_bucket(username):
    local_states = now_playing_config.setdefault('local_state', {})
    if not isinstance(local_states, dict):
        now_playing_config['local_state'] = {}
        local_states = now_playing_config['local_state']
    return local_states.setdefault(username, {})


def _collect_now_playing(username=None, force=False):
    with _NOW_PLAYING_LOCK:
        now = time.time()
        cache_key = username or '__all__'
        if not force and now - _NOW_PLAYING_CACHE.get(cache_key, {}).get('ts', 0) < _NOW_PLAYING_TTL:
            return _NOW_PLAYING_CACHE[cache_key]['data']
    connections = [dict(c) for c in (_now_playing_user_bucket(username) if username else [])]
    tracks = []
    if connections:
        with ThreadPoolExecutor(max_workers=min(6, len(connections))) as executor:
            tracks = list(executor.map(_poll_now_playing_connection, connections))
    tracks = [t for t in tracks if t]
    active = next((t for t in tracks if t.get('active')), None)
    result = {'active': bool(active), 'platform': active.get('platform') if active else None,
              'track': active, 'tracks': tracks,
              'updated': datetime.datetime.now(datetime.timezone.utc).isoformat()}
    with _NOW_PLAYING_LOCK:
        _NOW_PLAYING_CACHE[cache_key] = {'data': result, 'ts': time.time()}
    return result


@app.route('/api/now-playing/local', methods=['POST'])
@require_auth
def now_playing_local_update():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    if not data:
        return jsonify({'error': 'Нет данных'}), 400
    action = data.get('action')
    if action in ('pause', 'stop'):
        _now_playing_local_bucket(user['username']).clear()
        return jsonify({'success': True})
    filename = safe_music_filename(data.get('filename'))
    if not filename:
        return jsonify({'error': 'Трек не найден'}), 404
    metadata = extract_metadata(os.path.join(MUSIC_FOLDER, filename))
    local_state = {
        'active': True, 'platform': 'local', 'title': metadata.get('title') or 'Без названия',
        'artist': metadata.get('artist') or 'Неизвестный исполнитель', 'album': metadata.get('album'),
        'cover': metadata.get('cover') if isinstance(metadata.get('cover'), str) else None,
        'link': data.get('link'), 'duration': int(data.get('duration') or metadata.get('duration') or 0),
        'progress': int(data.get('progress') or 0), 'updated': time.time(), 'source': 'local'
    }
    _now_playing_local_bucket(user['username']).clear()
    _now_playing_local_bucket(user['username']).update(local_state)
    return jsonify({'success': True})


def get_current_track(username=None):
    """Prefer the local player state, otherwise any connected platform."""
    state = _now_playing_local_bucket(username) if username else {}
    if state.get('title') and time.time() - state.get('updated', 0) < 90:
        return state
    return _collect_now_playing(username).get('track')


def create_now_playing_card(title, artist, album=None, cover_path=None, progress=0, duration=0):
    width, height = 1440, 600
    image = Image.new('RGB', (width, height), (12, 12, 24))
    if cover_path:
        background = Image.open(cover_path).convert('RGB')
        scale = max(width / background.width, height / background.height)
        size = (int(background.width * scale), int(background.height * scale))
        background = background.resize(size).crop(((size[0]-width)//2, (size[1]-height)//2,
                                                   (size[0]-width)//2+width, (size[1]-height)//2+height))
        background = background.filter(ImageFilter.GaussianBlur(55)).point(lambda p: p * 0.38)
        image.paste(background)
    font_dir = os.path.join(BASE_DIR, 'static', 'cards')
    try:
        regular = ImageFont.truetype(os.path.join(font_dir, 'Onest-Regular.ttf'), 66)
        artist_font = ImageFont.truetype(os.path.join(font_dir, 'Onest-Regular.ttf'), 44)
        small_font = ImageFont.truetype(os.path.join(font_dir, 'Onest-Regular.ttf'), 30)
    except Exception:
        regular = artist_font = small_font = ImageFont.load_default()
    if not cover_path:
        ImageDraw.Draw(image).rounded_rectangle([480, 60, 960, 540], 36, fill=(32, 32, 60))
    draw = ImageDraw.Draw(image, 'RGBA')
    overlay = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    panel = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    panel_draw = ImageDraw.Draw(panel)
    if cover_path:
        cover = Image.open(cover_path).convert('RGB')
        cover.thumbnail((440, 440))
        cover_x, cover_y = 90, (height - cover.height) // 2
        mask = Image.new('L', cover.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, cover.width, cover.height], 36, fill=255)
        panel.paste(cover, (cover_x, cover_y), mask)
        text_x = cover_x + cover.width + 70
        text_width = width - text_x - 90
    else:
        panel_draw.rounded_rectangle([90, 90, width - 90, height - 90], 36, fill=(32, 32, 60, 220))
        text_x, text_width = 150, width - 240
    title_lines, line = [], ''
    for word in str(title or '').split():
        candidate = (line + ' ' + word).strip()
        if regular.getlength(candidate) <= text_width and len(title_lines) < 2:
            line = candidate
        else:
            if line: title_lines.append(line)
            line = word
    if line and len(title_lines) < 2: title_lines.append(line)
    elif line:
        while regular.getlength(line + '…') > text_width and len(line) > 1: line = line[:-1]
        title_lines.append(line + '…')
    title_y = 165
    for text_line in title_lines[:2]:
        draw.text((text_x, title_y), text_line, font=regular, fill=(255, 255, 255, 255))
        title_y += 78
    artist_text = str(artist or '')
    while artist_font.getlength(artist_text) > text_width and len(artist_text) > 1:
        artist_text = artist_text[:-1].rstrip()
    draw.text((text_x, 345), artist_text + ('…' if artist_text != str(artist or '') else ''), font=artist_font, fill=(205, 205, 225, 255))
    if album:
        album_text = str(album)
        while small_font.getlength(album_text) > text_width and len(album_text) > 1:
            album_text = album_text[:-1].rstrip()
        draw.text((text_x, 405), album_text, font=small_font, fill=(150, 150, 180, 255))
    bar_x, bar_y, bar_w, bar_h = text_x, 480, text_width, 12
    ratio = max(0.0, min(1.0, (progress / duration) if duration else 0.0))
    panel_draw.rounded_rectangle([bar_x, bar_y, bar_x + bar_w, bar_y + bar_h], 6, fill=(255, 255, 255, 45))
    panel_draw.rounded_rectangle([bar_x, bar_y, bar_x + max(bar_h, int(bar_w * ratio)), bar_y + bar_h], 6, fill=(139, 92, 246, 255))
    draw.text((text_x, 515), f'{int(progress) // 60}:{int(progress) % 60:02d} / {int(duration) // 60}:{int(duration) % 60:02d}' if duration else 'Nimbify', font=small_font, fill=(180, 180, 205, 255))
    draw.text((width - 90 - small_font.getlength('Nimbify • Сейчас играет'), 515),
              'Nimbify • Сейчас играет', font=small_font, fill=(170, 170, 195, 255))
    overlay = Image.alpha_composite(image.convert('RGBA'), overlay)
    image = Image.alpha_composite(overlay, panel)
    return image.convert('RGB')


@app.route('/api/now-playing/platforms')
@require_auth
def now_playing_platforms():
    return jsonify(_NOW_PLAYING_PLATFORMS)


@app.route('/api/now-playing/status')
@require_auth
def now_playing_status():
    user = get_current_user()
    data = _collect_now_playing(user['username'])
    local_state = _now_playing_local_bucket(user['username'])
    if local_state.get('title') and time.time() - local_state.get('updated', 0) < 90:
        data = {'active': True, 'platform': 'local', 'track': local_state, 'tracks': [local_state],
                'updated': datetime.datetime.now(datetime.timezone.utc).isoformat()}
    connections = [{'id': c.get('id'), 'platform': c.get('platform'), 'label': c.get('label'),
                    'enabled': bool(c.get('enabled', True)),
                    'credential_hint': (c.get('credential') or '')[-6:] if c.get('credential') else ''}
                    for c in _now_playing_user_bucket(user['username'])]
    return jsonify({**data, 'connections': connections})


@app.route('/api/now-playing/connections', methods=['POST'])
@require_auth
def now_playing_add_connection():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    platform = data.get('platform')
    credential = str(data.get('credential') or '').strip()
    if platform not in _NOW_PLAYING_PLATFORMS or not credential:
        return jsonify({'error': 'Выберите платформу и введите ключ или куки'}), 400
    conn = {'id': uuid.uuid4().hex, 'platform': platform, 'credential': credential,
            'label': str(data.get('label') or _NOW_PLAYING_PLATFORMS[platform]).strip()[:80],
            'enabled': bool(data.get('enabled', True))}
    probe = _poll_now_playing_connection(conn)
    warning = None
    if probe and probe.get('status'):
        conn['enabled'] = False
        warning = 'Подключение сохранено, но сервис вернул ошибку: ' + probe.get('error', '')
    _now_playing_user_bucket(user['username']).append(conn)
    _collect_now_playing(user['username'], force=True)
    save_data(only=_FAST_SAVE)
    return jsonify({'success': True, 'id': conn['id'], 'connection': conn, 'warning': warning})


@app.route('/api/now-playing/connections/<connection_id>', methods=['PATCH'])
@require_auth
def now_playing_update_connection(connection_id):
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    if not data:
        return jsonify({'error': 'Нет данных'}), 400
    for conn in _now_playing_user_bucket(user['username']):
        if conn.get('id') == connection_id:
            if 'enabled' in data: conn['enabled'] = bool(data['enabled'])
            if 'credential' in data and str(data['credential']).strip(): conn['credential'] = str(data['credential']).strip()
            if 'label' in data and str(data['label']).strip(): conn['label'] = str(data['label']).strip()[:80]
            _collect_now_playing(user['username'], force=True)
            save_data(only=_FAST_SAVE)
            return jsonify({'success': True})
    return jsonify({'error': 'Подключение не найдено'}), 404


@app.route('/api/now-playing/connections/<connection_id>', methods=['DELETE'])
@require_auth
def now_playing_delete_connection(connection_id):
    user = get_current_user()
    bucket = _now_playing_user_bucket(user['username'])
    before = len(bucket)
    now_playing_config['connections'][user['username']] = [c for c in bucket if c.get('id') != connection_id]
    if len(now_playing_config['connections'][user['username']]) == before:
        return jsonify({'error': 'Подключение не найдено'}), 404
    _collect_now_playing(user['username'], force=True)
    save_data(only=_FAST_SAVE)
    return jsonify({'success': True})


@app.route('/api/now-playing/card')
@require_auth
def now_playing_card():
    current = get_current_track(get_current_user()['username'])
    if not current:
        return jsonify({'error': 'Сейчас ничего не играет'}), 404
    cover_path = None
    if current.get('cover'):
        try:
            response = requests.get(current['cover'], headers={'User-Agent': _NOW_PLAYING_UA}, timeout=8)
            response.raise_for_status()
            cover = Image.open(io.BytesIO(response.content)).convert('RGB')
            cover.thumbnail((900, 900))
            cover_path = os.path.join(DATA_DIR, 'now_playing_cover.tmp')
            cover.save(cover_path, 'PNG')
        except Exception:
            cover_path = None
    try:
        image = create_now_playing_card(title=current['title'], artist=current['artist'], album=current.get('album'),
            cover_path=cover_path, progress=current.get('progress') or 0, duration=current.get('duration') or 0)
        output = io.BytesIO()
        image.save(output, 'PNG')
        output.seek(0)
        return send_file(output, mimetype='image/png', download_name='nimbify-now-playing.png')
    finally:
        if cover_path and os.path.exists(cover_path):
            try: os.remove(cover_path)
            except OSError: pass


@app.route('/api/now-playing/songlink')
@require_auth
def now_playing_songlink():
    current = get_current_track(get_current_user()['username'])
    url = request.args.get('url') or (current or {}).get('link')
    if not url:
        return jsonify({'error': 'Нет ссылки для поиска'}), 400
    try:
        response = requests.get(f'https://song.link/r/{url}', headers={'User-Agent': _NOW_PLAYING_UA}, timeout=7)
        if response.ok:
            data = response.json()
            links = {platform: value['url'] for platform, value in (data.get('linksByPlatform') or {}).items() if value.get('url')}
            return jsonify({'links': links, 'source': url})
    except Exception:
        pass
    return jsonify({'links': {}, 'source': url, 'unavailable': True})


# NEW RELEASES THIS WEEK — Deezer charts filtered by release date
# ═══════════════════════════════════════════════════════════════════

_RELEASES_CACHE = {'data': None, 'ts': 0}
_RELEASES_CACHE_TTL = 900  # 15 minutes
# Deezer charts carry no album objects (the albums endpoints return empty payloads),
# so the release feed is built from editorial charts + "Radar Weekly" playlists:
# tracks -> album ids -> concrete release_date per album.
_RELEASES_EDITORIAL = [0, 132, 116, 106, 165, 113]
_RELEASES_PLAYLISTS = [1282495565]  # Radar Weekly (new releases)

# ─── Новинки СНГ ────────────────────────────────────────────────────────────
# Deezer в РФ не работает, а его редакционные чарты — глобальные: в «Новинках
# недели» были только зарубежные релизы. Поэтому основной источник для СНГ —
# Apple Music RSS по нужным странам: он отдаёт альбомы именно этого региона
# с датой релиза и обложкой, без ключей и авторизации.
_RELEASES_CIS = ('ru', 'kz', 'by')
_CIS_FEED_URL = 'https://rss.applemarketingtools.com/api/v2/{cc}/music/most-played/{limit}/albums.json'

def _releases_cis(week_ago, month_ago):
    """Альбомы из iTunes/Apple Music по странам СНГ.

    Возвращает список словарей в том же формате, что и остальные релизы
    (id, title, artist, cover, release_date, record_type, source…), только
    с пометкой source='itunes-cis' — по ней видно происхождение.
    """
    import time as _t
    seen = {}
    for cc in _RELEASES_CIS:
        url = _CIS_FEED_URL.format(cc=cc, limit=50)
        try:
            resp = requests.get(url, timeout=8, headers={'User-Agent': 'Nimbify/1.0'})
            if resp.status_code != 200:
                continue
            feed = resp.json().get('feed') or {}
        except Exception:
            continue
        for item in (feed.get('results') or []):
            album_id = item.get('id')
            if not album_id or album_id in seen:
                continue
            rd = None
            raw = (item.get('releaseDate') or '')[:10]
            try:
                rd = datetime.datetime.strptime(raw, '%Y-%m-%d').date()
            except Exception:
                pass
            art = (item.get('artworkUrl100') or '')
            cover = art.replace('100x100bb', '600x600bb').replace('100x100', '600x600')
            seen[album_id] = {
                    'id': album_id,
                    'title': item.get('name') or 'Unknown',
                    'artist': item.get('artistName') or 'Unknown',
                    'artist_id': item.get('artistId'),
                    'cover': cover or None,
                    'release_date': raw,
                    'nb_tracks': None,
                    'record_type': 'album',
                    'genre': (item.get('genres') or [{}])[0].get('name') if item.get('genres') else None,
                    'source': 'itunes-cis',
                    'country': cc,
                    'external': True,
                    '_rd': rd,
                }
    fresh, fallback = [], []
    for it in seen.values():
        rd = it.pop('_rd', None)
        if rd and rd >= week_ago:
            fresh.append((rd, it))
        elif rd and rd >= month_ago:
            fallback.append((rd, it))
    fresh.sort(key=lambda x: x[0], reverse=True)
    fallback.sort(key=lambda x: x[0], reverse=True)
    return [it for _, it in fresh], [it for _, it in fallback]

@app.route('/api/releases/week')
@require_auth
def releases_week():
    """Albums released within the last 7 days, discovered via Deezer charts and editorial playlists."""
    import time as _t
    from datetime import datetime, timedelta
    from concurrent.futures import ThreadPoolExecutor
    now = _t.time()
    if _RELEASES_CACHE['data'] is not None and now - _RELEASES_CACHE['ts'] < _RELEASES_CACHE_TTL:
        return jsonify(_RELEASES_CACHE['data'])

    week_ago = (datetime.utcnow() - timedelta(days=7)).date()
    month_ago = (datetime.utcnow() - timedelta(days=30)).date()

    def _parse_date(s):
        try:
            return datetime.strptime(s, '%Y-%m-%d').date()
        except Exception:
            return None

    # 1. Collect candidate tracks from charts and editorial playlists.
    album_ids, track_artist = [], {}
    request_error = False

    def _collect_tracks(tracks):
        for tr in tracks or []:
            album = tr.get('album') or {}
            al_id = album.get('id')
            if not al_id:
                continue
            if al_id not in track_artist:
                track_artist[al_id] = (album.get('title'), (tr.get('artist') or {}).get('name'))
                album_ids.append(al_id)

    for gid in _RELEASES_EDITORIAL:
        data = _deezer_get(f'/editorial/{gid}/charts')
        if data is None:
            request_error = True
            continue
        _collect_tracks(((data or {}).get('tracks') or {}).get('data'))

    for pid in _RELEASES_PLAYLISTS:
        data = _deezer_get(f'/playlist/{pid}')
        if data is None:
            request_error = True
            continue
        _collect_tracks(((data or {}).get('tracks') or {}).get('data'))

    # 2. Resolve each album's authoritative release_date.
    def _album_detail(al_id):
        d = _deezer_get(f'/album/{al_id}')
        if not d or d.get('error'):
            return None
        return d

    with ThreadPoolExecutor(max_workers=8) as ex:
        details = list(ex.map(_album_detail, album_ids[:120]))

    fresh, fallback = [], []
    for al in details:
        if not al:
            continue
        rd = _parse_date(al.get('release_date') or '')
        artist = al.get('artist') or {}
        title, fallback_artist = track_artist.get(al.get('id'), (None, None))
        item = {
            'id': al.get('id'),
            'title': al.get('title') or title or 'Unknown',
            'artist': artist.get('name') or fallback_artist or 'Unknown',
            'artist_id': artist.get('id'),
            'cover': al.get('cover_xl') or al.get('cover_big') or al.get('cover_medium') or al.get('cover'),
            'release_date': al.get('release_date', ''),
            'nb_tracks': al.get('nb_tracks'),
            'record_type': al.get('record_type', 'album'),
            'source': 'deezer',
            'external': True
        }
        if rd and rd >= week_ago:
            fresh.append((rd, item))
        elif rd and rd >= month_ago:
            fallback.append((rd, item))

    fresh.sort(key=lambda x: x[0], reverse=True)
    fallback.sort(key=lambda x: x[0], reverse=True)

    # Приоритет — СНГ: Deezer в РФ не работает, и его чарты глобальные, поэтому
    # «Новинки недели» сначала берём из iTunes-фида по RU/KZ/BY. Deezer-результат
    # добавляется только как добор, если по региону ничего не нашли.
    cis_fresh, cis_fallback = _releases_cis(week_ago, month_ago)
    if cis_fresh or cis_fallback:
        seen_ids = {it['id'] for it in cis_fresh} | {it['id'] for it in cis_fallback}
        # Доливаем Deezer-хиты в хвост, не дублируя альбомы.
        cis_fresh += [it for _, it in fresh if it['id'] not in seen_ids][:max(0, 24 - len(cis_fresh))]
        cis_fallback += [it for _, it in fallback if it['id'] not in seen_ids][:max(0, 24 - len(cis_fallback))]
        result = {
            'this_week': cis_fresh[:24],
            'recent': cis_fallback[:24],
            'week_ago': week_ago.isoformat(),
            'region': 'CIS',
            'checked': len(album_ids) + len(cis_fresh) + len(cis_fallback),
        }
        _RELEASES_CACHE['data'] = result
        _RELEASES_CACHE['ts'] = now
        return jsonify(result)

    if request_error and not fresh:
        return jsonify({'this_week': [], 'recent': [], 'week_ago': week_ago.isoformat(), 'unavailable': True})
    result = {
        'this_week': [it for _, it in fresh[:24]],
        'recent': [it for _, it in fallback[:24]],
        'week_ago': week_ago.isoformat(),
        'checked': len(album_ids)
    }
    _RELEASES_CACHE['data'] = result
    _RELEASES_CACHE['ts'] = now
    return jsonify(result)

@app.route('/api/playlist/import', methods=['POST'])
@require_auth
def import_playlist():
    data = request.get_json(silent=True) or {}
    url = data.get('url', '')
    playlist_name = data.get('name', '')
    if not url:
        return jsonify({'error': 'Нет URL'}), 400
    
    service = None
    playlist_id = None
    
    if 'spotify.com' in url:
        service = 'spotify'
        match = re.search(r'/playlist/([a-zA-Z0-9]+)', url)
        if match:
            playlist_id = match.group(1)
    elif 'music.apple.com' in url or 'apple.com' in url:
        service = 'apple'
        # URL formats:
        #   .../playlist/slug/pl.XXXX
        #   .../playlist/pl.XXXX
        #   .../playlist/XXXX (no pl. prefix)
        match = re.search(r'/playlist/(?:[^/]+/)?(pl\.[a-zA-Z0-9\-]+)', url)
        if match:
            playlist_id = match.group(1).split('?')[0]
        else:
            # Fallback: grab last path segment
            match = re.search(r'/playlist/(?:[^/]+/)?([a-zA-Z0-9\-]+)', url)
            if match:
                playlist_id = match.group(1).split('?')[0]
    elif 'music.yandex' in url:
        service = 'yandex'
        match = re.search(r'/users/([^/]+)/playlists/(\d+)', url)
        if match:
            playlist_id = f"{match.group(1)}/{match.group(2)}"
    
    if not playlist_id:
        return jsonify({'error': 'Не удалось распознать URL. Поддерживаются: Spotify, Apple Music, Яндекс.Музыка'}), 400
    
    # Fetch tracks from the service
    fetched_name = playlist_name
    external_tracks = []
    error_msg = None
    
    if service == 'spotify':
        fetched_name, external_tracks = _fetch_spotify_playlist(playlist_id)
        if not fetched_name:
            error_msg = external_tracks  # error message
            external_tracks = []
    elif service == 'apple':
        fetched_name, external_tracks = _fetch_apple_music_playlist(playlist_id)
        if not fetched_name:
            error_msg = external_tracks
            external_tracks = []
    elif service == 'yandex':
        user_id, pl_id = playlist_id.split('/')
        fetched_name, external_tracks = _fetch_yandex_playlist(user_id, pl_id)
        if not fetched_name:
            error_msg = external_tracks
            external_tracks = []
    
    # If no name provided, use fetched name or default
    if not playlist_name:
        playlist_name = fetched_name or 'Импортированный плейлист'
    
    # If no tracks were fetched, return error instead of creating empty playlist
    if len(external_tracks) == 0:
        error_detail = error_msg or 'Не удалось получить треки из плейлиста. Попробуй M3U импорт.'
        return jsonify({'error': error_detail}), 400
    
    # Match external tracks to local files, keep unmatched as external
    matched_tracks = []
    unmatched_count = 0
    for ext_track in external_tracks:
        local_match = _match_track_to_local(ext_track)
        if local_match:
            matched_tracks.append(local_match)
        else:
            # Enrich from iTunes (cover + duration)
            if ext_track.get('title') and ext_track.get('artist'):
                itunes_result = _search_itunes_for_track(ext_track['title'], ext_track['artist'])
                if itunes_result:
                    if not ext_track.get('cover') and itunes_result.get('cover'):
                        ext_track['cover'] = itunes_result['cover']
                    if not ext_track.get('duration') and itunes_result.get('duration'):
                        ext_track['duration'] = itunes_result['duration']
                    if not ext_track.get('album') and itunes_result.get('album'):
                        ext_track['album'] = itunes_result['album']
            
            # Generate fallback cover if still none
            if not ext_track.get('cover'):
                ext_track['cover'] = generate_cover(ext_track.get('title', ''), ext_track.get('artist', ''))
            
            matched_tracks.append(ext_track)
            unmatched_count += 1
    
    # Save playlist
    local_id = hashlib.md5(f"{url}{uuid.uuid4().hex}".encode()).hexdigest()
    playlists[local_id] = {
        'id': local_id,
        'name': playlist_name,
        'service': service,
        'source_url': url,
        'tracks': matched_tracks,
        'created': True,
        'imported_from': url,
        'total_external': len(external_tracks),
        'matched_local': len(matched_tracks) - unmatched_count,
        'unmatched': unmatched_count
    }
    save_data(only=_FAST_SAVE)
    
    total = len(matched_tracks)
    local_matched = total - unmatched_count
    
    message = f"Импортировано {total} треков"
    if unmatched_count > 0:
        message += f" ({local_matched} найдено в библиотеке, {unmatched_count} внешние)"
    elif len(external_tracks) == 0 and error_msg:
        message = f"Плейлист «{playlist_name}» создан. {error_msg}"
    
    return jsonify({
        'success': True,
        'playlist_id': local_id,
        'tracks_count': total,
        'matched': local_matched,
        'external': unmatched_count,
        'message': message
    })


@app.route('/api/playlist/import-m3u', methods=['POST'])
@require_auth
def import_m3u():
    """Import playlist from M3U/M3U8 file upload."""
    if 'file' not in request.files:
        return jsonify({'error': 'Нет файла'}), 400
    
    file = request.files['file']
    playlist_name = request.form.get('name', '')
    
    if not file or not file.filename:
        return jsonify({'error': 'Нет файла'}), 400
    
    filename = secure_filename(file.filename)
    if not filename.lower().endswith(('.m3u', '.m3u8', '.pls', '.txt')):
        return jsonify({'error': 'Поддерживаются только M3U/M3U8/PLS файлы'}), 400
    
    # Save temp file
    import tempfile
    temp_dir = tempfile.mkdtemp()
    temp_path = os.path.join(temp_dir, filename)
    file.save(temp_path)
    
    try:
        error_msg, tracks = _parse_m3u_playlist(temp_path)
        
        if error_msg:
            return jsonify({'error': error_msg}), 400
        
        if not tracks:
            return jsonify({'error': 'Не найдено треков в файле'}), 400
        
        # Use filename as playlist name if not provided
        if not playlist_name:
            playlist_name = os.path.splitext(filename)[0]
        
        # Save playlist
        local_id = hashlib.md5(f"{filename}{uuid.uuid4().hex}".encode()).hexdigest()
        playlists[local_id] = {
            'id': local_id,
            'name': playlist_name,
            'service': 'm3u',
            'source_url': None,
            'tracks': tracks,
            'created': True,
            'imported_from': filename,
            'total_external': sum(1 for t in tracks if t.get('external')),
            'matched_local': sum(1 for t in tracks if not t.get('external')),
            'unmatched': 0
        }
        save_data(only=_FAST_SAVE)
        
        local_count = sum(1 for t in tracks if not t.get('external'))
        external_count = sum(1 for t in tracks if t.get('external'))
        
        message = f"Импортировано {len(tracks)} треков"
        if local_count > 0 and external_count > 0:
            message += f" ({local_count} из библиотеки, {external_count} внешние)"
        elif local_count > 0:
            message += f" (все найдены в библиотеке)"
        
        return jsonify({
            'success': True,
            'playlist_id': local_id,
            'tracks_count': len(tracks),
            'matched': local_count,
            'external': external_count,
            'message': message
        })
    finally:
        # Cleanup temp
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)

@app.route('/api/playlists')
@require_auth
def get_playlists():
    result = []
    for pid, pdata in playlists.items():
        item = dict(pdata)
        item['id'] = pid
        tracks = item.get('tracks') or []
        item['track_count'] = len(tracks)
        # компактное представление: без тяжёлых полей обложки
        item['tracks'] = [{'filename': t.get('filename'), 'title': t.get('title'), 'artist': t.get('artist')}
                          for t in tracks if isinstance(t, dict)]
        result.append(item)
    return jsonify(result)

@app.route('/api/playlist/create', methods=['POST'])
@require_auth
def create_playlist():
    data = request.get_json(silent=True) or {}
    name = data.get('name', 'Новый плейлист')
    playlist_id = hashlib.md5(f"{name}{uuid.uuid4().hex}".encode()).hexdigest()
    playlists[playlist_id] = {
        'id': playlist_id,
        'name': name, 
        'service': 'local', 
        'tracks': [], 
        'created': True
    }
    save_data(only=_FAST_SAVE)
    return jsonify({'playlist_id': playlist_id, 'name': name})

@app.route('/api/playlist/<playlist_id>/add', methods=['POST'])
@require_auth
def add_to_playlist(playlist_id):
    if playlist_id not in playlists:
        return jsonify({'error': 'Плейлист не найден'}), 404
    data = request.get_json(silent=True) or {}
    track = data.get('track')
    if track:
        exists = any(
            t.get('filename') == track.get('filename') or 
            (t.get('title') == track.get('title') and t.get('artist') == track.get('artist'))
            for t in playlists[playlist_id]['tracks']
        )
        if not exists:
            playlists[playlist_id]['tracks'].append(track)
            save_data(only=_FAST_SAVE)
            return jsonify({'success': True, 'message': 'Трек добавлен'})
        return jsonify({'success': True, 'message': 'Трек уже в плейлисте'})
    return jsonify({'error': 'Нет трека'}), 400

@app.route('/api/playlist/<playlist_id>/remove', methods=['POST'])
@require_auth
def remove_from_playlist(playlist_id):
    if playlist_id not in playlists:
        return jsonify({'error': 'Плейлист не найден'}), 404
    data = request.get_json(silent=True) or {}
    track_index = data.get('index')
    if track_index is not None and 0 <= track_index < len(playlists[playlist_id]['tracks']):
        playlists[playlist_id]['tracks'].pop(track_index)
        save_data(only=_FAST_SAVE)
        return jsonify({'success': True})
    return jsonify({'error': 'Индекс трека не указан'}), 400

@app.route('/api/playlist/<playlist_id>', methods=['GET'])
@require_auth
def get_playlist(playlist_id):
    if playlist_id not in playlists:
        return jsonify({'error': 'Плейлист не найден'}), 404
    playlist = dict(playlists[playlist_id])
    playlist['tracks'] = _attach_local_matches([
        dict(t) for t in (playlist.get('tracks') or [])
    ])
    return jsonify(playlist)

@app.route('/api/playlist/<playlist_id>', methods=['DELETE'])
@require_auth
def delete_playlist(playlist_id):
    if playlist_id not in playlists:
        return jsonify({'error': 'Плейлист не найден'}), 404
    del playlists[playlist_id]
    save_data(only=_FAST_SAVE)
    return jsonify({'success': True})

@app.route('/music/<filename>')
@require_auth
def stream_music(filename):
    safe_name = safe_music_filename(filename)
    if not safe_name:
        return jsonify({'error': 'Файл не найден'}), 404
    return send_from_directory(MUSIC_FOLDER, safe_name)

@app.route('/covers/<path:filename>')
@require_auth
def serve_cover(filename):
    """Отдаёт обложки, вынесенные из metadata_cache в отдельные файлы."""
    safe_name = os.path.basename(filename)
    if not safe_name or safe_name.startswith('.'):
        return jsonify({'error': 'Файл не найден'}), 404
    return send_from_directory(_COVER_FOLDER, safe_name)

@app.route('/api/stats')
@require_auth
def get_stats():
    tracks = get_all_tracks()
    total_duration = sum(int(t.get('duration') or 0) for t in tracks)
    total_tracks = len(tracks)
    hours = total_duration // 3600
    minutes = (total_duration % 3600) // 60
    return jsonify({
        'total_tracks': total_tracks,
        'total_duration': total_duration,
        'formatted_duration': f"{hours}ч {minutes}мин" if hours > 0 else f"{minutes}мин",
        'liked_count': len(likes),
        'playlists_count': len(playlists)
    })

@app.route('/api/settings', methods=['GET'])
@require_auth
def get_settings():
    return jsonify(custom_settings)

@app.route('/api/settings', methods=['POST'])
@require_auth
def save_settings():
    global custom_settings
    data = request.get_json(silent=True) or {}
    if not data:
        return jsonify({'error': 'Нет данных'}), 400
    
    allowed_keys = {
        'accent_color', 'theme_preset', 'full_theme',
        'font_family', 'font_size', 'ui_density',
        'border_radius', 'animation_speed', 'animations_enabled',
        'background_preset', 'background_image',
        'sidebar_position', 'sidebar_width', 'art_size',
        'glow_intensity', 'glass_opacity', 'glass_blur', 'player_height',
        'scrollbar_style',
        'now_playing_color', 'visualizer_color', 'show_visualizer',
        'show_stats', 'show_logo',
        'nav_search', 'nav_favorites', 'nav_playlists', 'nav_import', 'nav_upload',
        'layout_mode', 'custom_css'
    }
    for key, value in data.items():
        if key in allowed_keys:
            custom_settings[key] = value
    
    save_data(only=_FAST_SAVE)
    return jsonify({'success': True, 'settings': custom_settings})

@app.route('/api/settings/reset', methods=['POST'])
@require_auth
def reset_settings():
    global custom_settings
    custom_settings = {}
    save_data(only=_FAST_SAVE)
    return jsonify({'success': True, 'settings': {}})

@app.route('/api/settings/defaults', methods=['GET'])
@require_auth
def get_default_settings():
    return jsonify({
        'accent_color': '#8b5cf6',
        'theme_preset': 'dark',
        'font_size': 14,
        'ui_density': 'normal',
        'border_radius': 12,
        'animation_speed': 0.25,
        'animations_enabled': True,
        'background_preset': 'gradient',
        'sidebar_position': 'left',
        'sidebar_width': 280,
        'now_playing_color': 'gradient',
        'visualizer_color': 'gradient',
        'show_visualizer': True,
        'layout_mode': 'default'
    })

# =========================== AUTH SYSTEM ===========================

OWNER_SECRET_KEY = os.environ.get('NIMBIFY_OWNER_KEY', '')

@app.route('/api/auth/register', methods=['POST'])
def auth_register():
    """Public registration — new users always get 'user' role."""
    data = request.get_json(silent=True) or {}
    username = (data.get('username') or '').strip()
    password = data.get('password') or ''
    if not username or len(username) < 2:
        return jsonify({'error': 'Имя пользователя минимум 2 символа'}), 400
    if len(password) < 4:
        return jsonify({'error': 'Пароль минимум 4 символа'}), 400
    if username in users:
        return jsonify({'error': 'Имя уже занято'}), 409
    users[username] = {
        'password_hash': hash_password(password),
        'role': 'user',
        'created': __import__('datetime').datetime.now().isoformat()
    }
    save_data(only=_FAST_SAVE)
    session['username'] = username
    session.modified = True
    return jsonify({'success': True, 'user': {'username': username, 'role': 'user'}})

@app.route('/api/auth/login', methods=['POST'])
def auth_login():
    """Login with username + password. Owner can use secret key as password."""
    data = request.get_json(silent=True) or {}
    if not data:
        return jsonify({'error': 'Нет данных'}), 400
    username = (data.get('username') or '').strip()
    password = data.get('password') or ''
    if not username or not password:
        return jsonify({'error': 'Введи имя и пароль'}), 400

    user = users.get(username)
    if not user or not password_matches(user.get('password_hash'), password):
        return jsonify({'error': 'Неверное имя или пароль'}), 401

    upgrade_password(user, password)

    session['username'] = username
    session.modified = True
    return jsonify({'success': True, 'user': {'username': username, 'role': user['role']}})

@app.route('/api/auth/owner-login', methods=['POST'])
def auth_owner_login():
    """Login as owner using secret key only."""
    data = request.get_json(silent=True) or {}
    key = (data.get('key') or '').strip()
    if not key:
        return jsonify({'error': 'Введи секретный ключ'}), 400
    if not OWNER_SECRET_KEY or key != OWNER_SECRET_KEY:
        return jsonify({'error': 'Неверный ключ'}), 401

    # Ensure owner account exists
    owner_username = 'delightov'
    if owner_username not in users:
        users[owner_username] = {
            'password_hash': hash_password(os.environ.get('NIMBIFY_INITIAL_OWNER_PASSWORD', uuid.uuid4().hex)),
            'role': 'owner',
            'created': __import__('datetime').datetime.now().isoformat()
        }
        save_data(only=_FAST_SAVE)

    session['username'] = owner_username
    session.modified = True
    return jsonify({'success': True, 'user': {'username': owner_username, 'role': 'owner'}})

@app.route('/api/auth/logout', methods=['POST'])
def auth_logout():
    session.pop('username', None)
    return jsonify({'success': True})

@app.route('/api/auth/me', methods=['GET'])
def auth_me():
    user = get_current_user()
    if not user:
        return jsonify({'authenticated': False}), 200
    return jsonify({
        'authenticated': True,
        'user': {
            'username': user['username'],
            'role': user['role'],
            'avatar': user.get('avatar')
        }
    })

@app.route('/api/auth/change-password', methods=['POST'])
@require_auth
def auth_change_password():
    data = request.get_json(silent=True) or {}
    user = get_current_user()
    if not password_matches(users[user['username']].get('password_hash'), data.get('old_password', '')):
        return jsonify({'error': 'Неверный текущий пароль'}), 400
    new_pw = data.get('new_password', '')
    if len(new_pw) < 4:
        return jsonify({'error': 'Новый пароль минимум 4 символа'}), 400
    users[user['username']]['password_hash'] = hash_password(new_pw)
    save_data(only=_FAST_SAVE)
    return jsonify({'success': True})

@app.route('/api/auth/change-username', methods=['POST'])
@require_auth
def auth_change_username():
    data = request.get_json(silent=True) or {}
    user = get_current_user()
    old_username = user['username']
    new_username = (data.get('new_username') or '').strip()
    password = data.get('password', '')
    if not new_username or len(new_username) < 2:
        return jsonify({'error': 'Имя пользователя минимум 2 символа'}), 400
    if not password_matches(users[old_username].get('password_hash'), password):
        return jsonify({'error': 'Неверный пароль'}), 401
    if new_username in users:
        return jsonify({'error': 'Имя уже занято'}), 409
    # Move user data
    users[new_username] = users.pop(old_username)
    # Update session
    session['username'] = new_username
    save_data(only=_FAST_SAVE)
    return jsonify({'success': True, 'user': {'username': new_username, 'role': users[new_username]['role']}})

# =========================== TRACK DOWNLOAD ===========================

@app.route('/api/track/download/<filename>')
@require_auth
def download_track(filename):
    """Download a track file."""
    safe_name = safe_music_filename(filename)
    if not safe_name:
        return jsonify({'error': 'Файл не найден'}), 404
    return send_from_directory(MUSIC_FOLDER, safe_name, as_attachment=True)

# =========================== TRACK REQUESTS ===========================

@app.route('/api/requests', methods=['GET'])
@require_auth
def get_track_requests():
    user = get_current_user()
    reqs = list(track_requests.values())
    # Regular users see only their own requests
    if user['role'] == 'user':
        reqs = [r for r in reqs if r.get('submitted_by') == user['username']]
    # Moderators and owners see all
    reqs.sort(key=lambda x: x.get('created', ''), reverse=True)
    return jsonify(reqs)

@app.route('/api/requests', methods=['POST'])
@require_auth
def create_track_request():
    user = get_current_user()
    title = (request.form.get('title') or '').strip()
    artist = (request.form.get('artist') or '').strip()
    comment = (request.form.get('comment') or '').strip()
    if not title:
        return jsonify({'error': 'Укажите название трека'}), 400
    
    req_id = hashlib.md5(f"{title}{artist}{uuid.uuid4().hex}".encode()).hexdigest()
    file_path = None
    
    # Handle optional file upload
    if 'file' in request.files:
        file = request.files['file']
        if file and file.filename and allowed_file(file.filename):
            fname = secure_filename(file.filename)
            file_path = os.path.join(REQUESTS_FOLDER, f"{req_id}_{fname}")
            file.save(file_path)
    
    track_requests[req_id] = {
        'id': req_id,
        'title': title,
        'artist': artist,
        'comment': comment,
        'submitted_by': user['username'],
        'status': 'pending',  # pending, approved, rejected
        'file_path': file_path,
        'created': __import__('datetime').datetime.now().isoformat(),
        'reviewed_by': None,
        'reviewed_at': None
    }
    save_data(only=_FAST_SAVE)
    return jsonify({'success': True, 'request_id': req_id})

@app.route('/api/requests/<req_id>/approve', methods=['POST'])
@require_role('moderator', 'owner')
def approve_track_request(req_id):
    user = get_current_user()
    if req_id not in track_requests:
        return jsonify({'error': 'Заявка не найдена'}), 404
    
    req = track_requests[req_id]
    
    if req.get('file_path') and os.path.exists(req['file_path']):
        # Copy file to music folder
        import shutil
        dest = os.path.join(MUSIC_FOLDER, os.path.basename(req['file_path'].split('_', 1)[1] if '_' in os.path.basename(req['file_path']) else os.path.basename(req['file_path'])))
        # Handle duplicate filenames
        base, ext = os.path.splitext(os.path.basename(req['file_path']))
        counter = 1
        final_dest = dest
        while os.path.exists(final_dest):
            final_dest = os.path.join(MUSIC_FOLDER, f"{base}_{counter}{ext}")
            counter += 1
        shutil.copy2(req['file_path'], final_dest)
        # Extract metadata
        extract_metadata(final_dest)
    elif req.get('file_path') and not os.path.exists(req['file_path']):
        return jsonify({'error': 'Файл заявки не найден'}), 404
    
    req['status'] = 'approved'
    req['reviewed_by'] = user['username']
    req['reviewed_at'] = __import__('datetime').datetime.now().isoformat()
    save_data(only=_FAST_SAVE)
    return jsonify({'success': True, 'message': 'Трек добавлен на сайт'})

@app.route('/api/requests/<req_id>/reject', methods=['POST'])
@require_role('moderator', 'owner')
def reject_track_request(req_id):
    user = get_current_user()
    if req_id not in track_requests:
        return jsonify({'error': 'Заявка не найдена'}), 404
    
    data = request.get_json(silent=True) or {}
    track_requests[req_id]['status'] = 'rejected'
    track_requests[req_id]['reviewed_by'] = user['username']
    track_requests[req_id]['reviewed_at'] = __import__('datetime').datetime.now().isoformat()
    track_requests[req_id]['reject_reason'] = data.get('reason', '')
    save_data(only=_FAST_SAVE)
    return jsonify({'success': True})

@app.route('/api/requests/<req_id>', methods=['DELETE'])
@require_role('moderator', 'owner')
def delete_track_request(req_id):
    if req_id not in track_requests:
        return jsonify({'error': 'Заявка не найдена'}), 404
    req = track_requests[req_id]
    # Clean up file
    if req.get('file_path') and os.path.exists(req['file_path']):
        os.remove(req['file_path'])
    del track_requests[req_id]
    save_data(only=_FAST_SAVE)
    return jsonify({'success': True})

@app.route('/api/requests/stats', methods=['GET'])
@require_auth
def get_requests_stats():
    user = get_current_user()
    reqs = list(track_requests.values())
    if user['role'] == 'user':
        reqs = [r for r in reqs if r.get('submitted_by') == user['username']]
    return jsonify({
        'total': len(reqs),
        'pending': sum(1 for r in reqs if r['status'] == 'pending'),
        'approved': sum(1 for r in reqs if r['status'] == 'approved'),
        'rejected': sum(1 for r in reqs if r['status'] == 'rejected')
    })

# =========================== USER MANAGEMENT (owner only) ===========================

@app.route('/api/users', methods=['GET'])
@require_role('owner')
def get_users():
    result = []
    for uname, udata in users.items():
        result.append({
            'username': uname,
            'role': udata['role'],
            'created': udata.get('created'),
            'avatar': udata.get('avatar')
        })
    return jsonify(result)

@app.route('/api/users/<username>/role', methods=['POST'])
@require_role('owner')
def set_user_role(username):
    if username not in users:
        return jsonify({'error': 'Пользователь не найден'}), 404
    data = request.get_json(silent=True) or {}
    role = data.get('role')
    if role not in ('user', 'moderator', 'owner'):
        return jsonify({'error': 'Недопустимая роль'}), 400
    users[username]['role'] = role
    save_data(only=_FAST_SAVE)
    return jsonify({'success': True})

@app.route('/api/users/<username>', methods=['DELETE'])
@require_role('owner')
def delete_user(username):
    if username not in users:
        return jsonify({'error': 'Пользователь не найден'}), 404
    if users[username]['role'] == 'owner':
        return jsonify({'error': 'Нельзя удалить владельца'}), 400
    del users[username]
    save_data(only=_FAST_SAVE)
    return jsonify({'success': True})

# =========================== AVATAR SYSTEM ===========================

@app.route('/api/avatar/upload', methods=['POST'])
@require_auth
def upload_avatar():
    user = get_current_user()
    if 'file' not in request.files:
        return jsonify({'error': 'Нет файла'}), 400
    file = request.files['file']
    if not file or not file.filename:
        return jsonify({'error': 'Нет файла'}), 400
    ext = file.filename.rsplit('.', 1)[1].lower()
    if ext not in AVATAR_EXTENSIONS:
        return jsonify({'error': 'Поддерживаются PNG, JPG, GIF, WebP'}), 400
    # Delete old avatar
    old_avatar = users[user['username']].get('avatar')
    if old_avatar:
        old_path = os.path.join(AVATAR_FOLDER, old_avatar)
        if os.path.exists(old_path):
            os.remove(old_path)
    # Save new avatar
    avatar_filename = f"{user['username']}.{ext}"
    avatar_path = os.path.join(AVATAR_FOLDER, avatar_filename)
    file.save(avatar_path)
    users[user['username']]['avatar'] = avatar_filename
    save_data(only=_FAST_SAVE)
    return jsonify({'success': True, 'avatar': f"/api/avatar/{avatar_filename}"})

@app.route('/api/avatar/remove', methods=['POST'])
@require_auth
def remove_avatar():
    user = get_current_user()
    old_avatar = users[user['username']].get('avatar')
    if old_avatar:
        old_path = os.path.join(AVATAR_FOLDER, old_avatar)
        if os.path.exists(old_path):
            os.remove(old_path)
    users[user['username']]['avatar'] = None
    save_data(only=_FAST_SAVE)
    return jsonify({'success': True})

@app.route('/api/avatar/<filename>')
def get_avatar(filename):
    filename = secure_filename(filename)
    filepath = os.path.join(AVATAR_FOLDER, filename)
    if not os.path.exists(filepath):
        return jsonify({'error': 'Аватар не найден'}), 404
    return send_from_directory(AVATAR_FOLDER, filename)

# =========================== LOGO SYSTEM ===========================

@app.route('/api/logo', methods=['GET'])
def get_logo():
    """Serve custom logo if it exists, otherwise return 404."""
    for filename in os.listdir(LOGO_FOLDER):
        ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
        if ext in LOGO_EXTENSIONS:
            return send_from_directory(LOGO_FOLDER, filename)
    return jsonify({'error': 'Логотип не найден'}), 404

@app.route('/api/logo/upload', methods=['POST'])
@require_role('owner')
def upload_logo():
    """Owner uploads custom logo. Replaces any existing logo."""
    if 'file' not in request.files:
        return jsonify({'error': 'Нет файла'}), 400
    file = request.files['file']
    if not file or not file.filename:
        return jsonify({'error': 'Нет файла'}), 400
    ext = file.filename.rsplit('.', 1)[-1].lower()
    if ext not in LOGO_EXTENSIONS:
        return jsonify({'error': 'Поддерживаются PNG, JPG, GIF, WebP, SVG, ICO'}), 400
    # Remove existing logos
    for f in os.listdir(LOGO_FOLDER):
        fp = os.path.join(LOGO_FOLDER, f)
        if os.path.isfile(fp):
            os.remove(fp)
    # Save new logo
    logo_filename = f"logo.{ext}"
    file.save(os.path.join(LOGO_FOLDER, logo_filename))
    return jsonify({'success': True, 'logo': f'/api/logo?t={int(time.time())}'})

@app.route('/api/logo/remove', methods=['POST'])
@require_role('owner')
def remove_logo():
    """Remove custom logo (reverts to default SVG)."""
    for f in os.listdir(LOGO_FOLDER):
        fp = os.path.join(LOGO_FOLDER, f)
        if os.path.isfile(fp):
            os.remove(fp)
# =========================== OWNER DASHBOARD ===========================

@app.route('/api/owner/stats', methods=['GET'])
@require_role('owner')
def owner_stats():
    """Extended stats for owner dashboard."""
    total_size = 0
    for filename in os.listdir(MUSIC_FOLDER):
        if allowed_file(filename):
            filepath = os.path.join(MUSIC_FOLDER, filename)
            total_size += os.path.getsize(filepath)
    
    user_count = len(users)
    role_counts = {}
    for u in users.values():
        r = u.get('role', 'user')
        role_counts[r] = role_counts.get(r, 0) + 1
    
    req_stats = {'pending': 0, 'approved': 0, 'rejected': 0}
    for r in track_requests.values():
        s = r.get('status', 'pending')
        if s in req_stats:
            req_stats[s] += 1
    
    return jsonify({
        'total_tracks': sum(1 for f in os.listdir(MUSIC_FOLDER) if allowed_file(f)),
        'total_size_mb': round(total_size / (1024 * 1024), 1),
        'total_users': user_count,
        'role_counts': role_counts,
        'total_playlists': len(playlists),
        'total_likes': len(likes),
        'request_stats': req_stats
    })

@app.route('/api/owner/users/create', methods=['POST'])
@require_role('owner')
def owner_create_user():
    """Owner creates a user with any role."""
    data = request.get_json(silent=True) or {}
    username = (data.get('username') or '').strip()
    password = data.get('password') or ''
    role = data.get('role', 'user')
    if not username or len(username) < 2:
        return jsonify({'error': 'Имя пользователя минимум 2 символа'}), 400
    if len(password) < 4:
        return jsonify({'error': 'Пароль минимум 4 символа'}), 400
    if role not in ('user', 'moderator', 'owner'):
        return jsonify({'error': 'Недопустимая роль'}), 400
    if username in users:
        return jsonify({'error': 'Имя уже занято'}), 409
    users[username] = {
        'password_hash': hash_password(password),
        'role': role,
        'created': __import__('datetime').datetime.now().isoformat()
    }
    save_data(only=_FAST_SAVE)
    return jsonify({'success': True, 'user': {'username': username, 'role': role}})

@app.route('/api/owner/settings', methods=['POST'])
@require_role('owner')
def owner_settings():
    """Owner-only global settings."""
    data = request.get_json(silent=True) or {}
    # Allow setting any global config
    for key, value in data.items():
        custom_settings[f'owner_{key}'] = value
    save_data(only=_FAST_SAVE)
    return jsonify({'success': True})

if __name__ == '__main__':
    # Windows-консоль по умолчанию cp1251 — эмодзи в баннере ниже валили сервер
    # сразу после старта. Переключаем вывод в UTF-8 (или хотя бы не падаем).
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    load_data()
    print("🎵 Nimbify запущен!")
    print("📂 Музыкальная папка:", MUSIC_FOLDER)
    print("🌐 Открой: http://localhost:5000")
    app.run(debug=os.environ.get('NIMBIFY_DEBUG') == '1', host='0.0.0.0', port=int(os.environ.get('PORT', '5000')))
