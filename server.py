# SR — SteelRework AI | steelrework.ru
"""
Nimbify Music Server - полноценный музыкальный стриминговый сервис
"""
import os
import zipfile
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

@app.errorhandler(413)
def too_large(_):
    return jsonify({'error': 'File is too large. Max size is 100 MB'}), 413

@app.route('/api/search', methods=['GET'])
def search_tracks():
    query = request.args.get('q', '').lower()
    scan_music_folder()
    
    results = [
        track for track in tracks_db
        if query in track['title'].lower()
        or query in track['artist'].lower()
        or query in track['playlist'].lower()
    ]
    
    return jsonify(results)

if __name__ == '__main__':
    os.makedirs(MUSIC_FOLDER, exist_ok=True)
    scan_music_folder()
    print("🎵 Nimbify Server запущен!")
    print("📁 Папка для музыки: ./music")
    print("🌐 Откройте http://localhost:5000")
    debug_mode = os.getenv('NIMBIFY_DEBUG', '1') == '1'
    app.run(debug=debug_mode, host='0.0.0.0', port=5000)
