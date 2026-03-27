# SR — SteelRework AI | steelrework.ru
"""
Nimbify Music Server - полноценный музыкальный стриминговый сервис
"""
import os
import zipfile
import json
import csv
import shutil
from flask import Flask, render_template, jsonify, request, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename
import hashlib
import mimetypes

app = Flask(__name__, 
            template_folder='templates',
            static_folder='static')
CORS(app)
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100 MB на файл

MUSIC_FOLDER = 'music'
ALLOWED_EXTENSIONS = {'mp3', 'wav', 'ogg', 'flac', 'm4a'}

# База данных треков (в памяти, для продакшена используйте SQLite/PostgreSQL)
tracks_db = []

def normalize_text(value):
    return ' '.join(value.lower().replace('_', ' ').replace('-', ' ').split())

def get_track_id(filename):
    return hashlib.md5(filename.encode()).hexdigest()[:12]

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def scan_music_folder():
    """Сканирует папку с музыкой и обновляет базу треков"""
    global tracks_db
    tracks_db = []
    
    if not os.path.exists(MUSIC_FOLDER):
        os.makedirs(MUSIC_FOLDER)
        return
    
    for root, _, files in os.walk(MUSIC_FOLDER):
        for filename in sorted(files):
            if not allowed_file(filename):
                continue

            filepath = os.path.join(root, filename)
            relpath = os.path.relpath(filepath, MUSIC_FOLDER).replace('\\', '/')
            file_size = os.path.getsize(filepath)

            playlist_name = os.path.dirname(relpath).split('/', 1)[0] if '/' in relpath else "Общее"

            # Извлекаем метаданные из названия файла
            name_without_ext = os.path.splitext(filename)[0]

            # Пытаемся разделить артиста и название (формат: "Artist - Title")
            if ' - ' in name_without_ext:
                parts = name_without_ext.split(' - ', 1)
                artist = parts[0].strip()
                title = parts[1].strip()
            else:
                artist = "Неизвестный исполнитель"
                title = name_without_ext

            tracks_db.append({
                'id': get_track_id(relpath),
                'filename': relpath,
                'title': title,
                'artist': artist,
                'playlist': playlist_name,
                'duration': 0,  # Можно добавить обработку через mutagen
                'size': file_size,
                'url': f'/api/music/{relpath}'
            })

def parse_external_playlist(file_storage):
    filename = file_storage.filename.lower()
    raw_bytes = file_storage.read()
    text = raw_bytes.decode('utf-8', errors='ignore')
    file_storage.stream.seek(0)

    tracks = []
    if filename.endswith('.json'):
        data = json.loads(text or '{}')
        if isinstance(data, dict):
            candidates = data.get('tracks') or data.get('items') or []
        elif isinstance(data, list):
            candidates = data
        else:
            candidates = []

        for item in candidates:
            if isinstance(item, dict):
                artist = item.get('artist') or item.get('artists') or ''
                if isinstance(artist, list):
                    artist = ', '.join(str(a) for a in artist)
                title = item.get('title') or item.get('name') or ''
                line = f"{artist} - {title}".strip(' -')
                if line:
                    tracks.append(line)
            elif isinstance(item, str) and item.strip():
                tracks.append(item.strip())
    elif filename.endswith('.csv'):
        reader = csv.DictReader(text.splitlines())
        for row in reader:
            artist = row.get('artist') or row.get('artists') or row.get('исполнитель') or ''
            title = row.get('title') or row.get('name') or row.get('track') or row.get('трек') or ''
            line = f"{artist} - {title}".strip(' -')
            if line:
                tracks.append(line)
    else:
        for line in text.splitlines():
            line = line.strip()
            if line and not line.startswith('#'):
                tracks.append(line)

    # убираем дубликаты, сохраняя порядок
    deduped = list(dict.fromkeys(tracks))
    return deduped

def find_matching_track(query, all_tracks):
    q = normalize_text(query)
    if not q:
        return None

    for track in all_tracks:
        full = normalize_text(f"{track['artist']} {track['title']}")
        if q in full or full in q:
            return track
    return None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/tracks', methods=['GET'])
def get_tracks():
    scan_music_folder()
    return jsonify(tracks_db)

@app.route('/api/music/<path:filename>', methods=['GET'])
def stream_music(filename):
    filename_parts = [secure_filename(part) for part in filename.split('/')]
    filename = '/'.join(part for part in filename_parts if part)
    filepath = os.path.join(MUSIC_FOLDER, filename)
    
    if os.path.exists(filepath):
        return send_file(filepath, mimetype=mimetypes.guess_type(filename)[0])
    return jsonify({'error': 'Track not found'}), 404

@app.route('/api/upload', methods=['POST'])
def upload_music():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file and allowed_file(file.filename):
        os.makedirs(MUSIC_FOLDER, exist_ok=True)
        filename = secure_filename(file.filename)
        if not filename:
            return jsonify({'error': 'Invalid filename'}), 400
        playlist_name = secure_filename(request.form.get('playlist', '').strip())
        if playlist_name:
            target_folder = os.path.join(MUSIC_FOLDER, playlist_name)
        else:
            target_folder = MUSIC_FOLDER

        os.makedirs(target_folder, exist_ok=True)
        filepath = os.path.join(target_folder, filename)
        file.save(filepath)
        
        scan_music_folder()
        rel_filename = os.path.relpath(filepath, MUSIC_FOLDER).replace('\\', '/')
        track = next((t for t in tracks_db if t['filename'] == rel_filename), None)
        
        return jsonify({
            'success': True,
            'track': track
        })
    
    return jsonify({'error': 'File type not allowed'}), 400

@app.route('/api/upload-playlist', methods=['POST'])
def upload_playlist_zip():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    zip_file = request.files['file']
    if zip_file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    if not zip_file.filename.lower().endswith('.zip'):
        return jsonify({'error': 'Only .zip playlists are allowed'}), 400

    requested_name = secure_filename(request.form.get('playlist', '').strip())
    zip_base_name = secure_filename(os.path.splitext(zip_file.filename)[0])
    playlist_name = requested_name or zip_base_name or f'playlist_{hashlib.md5(zip_file.filename.encode()).hexdigest()[:8]}'

    playlist_dir = os.path.join(MUSIC_FOLDER, playlist_name)
    os.makedirs(playlist_dir, exist_ok=True)

    added_files = []
    with zipfile.ZipFile(zip_file.stream) as archive:
        for member in archive.infolist():
            if member.is_dir():
                continue

            member_name = member.filename.replace('\\', '/')
            basename = secure_filename(os.path.basename(member_name))
            if not basename or not allowed_file(basename):
                continue

            destination = os.path.join(playlist_dir, basename)
            destination_abs = os.path.abspath(destination)
            playlist_abs = os.path.abspath(playlist_dir)
            if not destination_abs.startswith(playlist_abs + os.sep):
                continue

            with archive.open(member) as src, open(destination_abs, 'wb') as dst:
                dst.write(src.read())
            added_files.append(basename)

    scan_music_folder()
    return jsonify({
        'success': True,
        'playlist': playlist_name,
        'added_files': added_files,
        'count': len(added_files)
    })

@app.route('/api/playlists', methods=['GET'])
def get_playlists():
    scan_music_folder()
    playlists = {}
    for track in tracks_db:
        playlists[track['playlist']] = playlists.get(track['playlist'], 0) + 1

    result = [
        {'name': name, 'tracks_count': count}
        for name, count in sorted(playlists.items(), key=lambda x: x[0].lower())
    ]
    return jsonify(result)

@app.route('/api/stats', methods=['GET'])
def get_stats():
    scan_music_folder()
    playlists = {track['playlist'] for track in tracks_db}
    total_size = sum(track['size'] for track in tracks_db)
    return jsonify({
        'tracks_count': len(tracks_db),
        'playlists_count': len(playlists),
        'total_size_bytes': total_size
    })

@app.route('/api/import-external-playlist', methods=['POST'])
def import_external_playlist():
    provider = request.form.get('provider', 'generic').strip().lower()
    playlist_name = secure_filename(request.form.get('playlist', '').strip())
    if not playlist_name:
        playlist_name = f"{provider}_import"

    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    source_file = request.files['file']
    if source_file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    allowed_ext = ('.json', '.csv', '.txt')
    if not source_file.filename.lower().endswith(allowed_ext):
        return jsonify({'error': 'Only .json, .csv, .txt are supported'}), 400

    try:
        imported_queries = parse_external_playlist(source_file)
    except Exception as exc:
        return jsonify({'error': f'Failed to parse playlist file: {exc}'}), 400

    scan_music_folder()
    target_dir = os.path.join(MUSIC_FOLDER, playlist_name)
    os.makedirs(target_dir, exist_ok=True)

    matched = 0
    unmatched = []
    copied_tracks = []

    for query in imported_queries:
        track = find_matching_track(query, tracks_db)
        if not track:
            unmatched.append(query)
            continue

        source_path = os.path.join(MUSIC_FOLDER, track['filename'])
        filename = secure_filename(os.path.basename(track['filename']))
        destination = os.path.join(target_dir, filename)
        if not os.path.exists(source_path):
            unmatched.append(query)
            continue

        if not os.path.exists(destination):
            shutil.copy2(source_path, destination)
        matched += 1
        copied_tracks.append(filename)

    scan_music_folder()
    return jsonify({
        'success': True,
        'provider': provider,
        'playlist': playlist_name,
        'imported_rows': len(imported_queries),
        'matched_tracks': matched,
        'unmatched_tracks': unmatched[:30],
        'copied_tracks': copied_tracks[:50]
    })

@app.errorhandler(413)
def too_large(_):
    return jsonify({'error': 'File is too large. Max size is 100 MB'}), 413

@app.route('/api/search', methods=['GET'])
def search_tracks():
    query = request.args.get('q', '').lower()
    limit = request.args.get('limit', type=int) or 100
    limit = max(1, min(limit, 500))
    scan_music_folder()
    
    results = [
        track for track in tracks_db
        if query in track['title'].lower()
        or query in track['artist'].lower()
        or query in track['playlist'].lower()
    ]
    
    return jsonify(results[:limit])

if __name__ == '__main__':
    os.makedirs(MUSIC_FOLDER, exist_ok=True)
    scan_music_folder()
    print("🎵 Nimbify Server запущен!")
    print("📁 Папка для музыки: ./music")
    print("🌐 Откройте http://localhost:5000")
    debug_mode = os.getenv('NIMBIFY_DEBUG', '1') == '1'
    app.run(debug=debug_mode, host='0.0.0.0', port=5000)
