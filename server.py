# SR — SteelRework AI | steelrework.ru
"""
Nimbify Music Server - полноценный музыкальный стриминговый сервис
"""
import os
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
    
    for filename in sorted(os.listdir(MUSIC_FOLDER)):
        if allowed_file(filename):
            filepath = os.path.join(MUSIC_FOLDER, filename)
            file_size = os.path.getsize(filepath)
            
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
                'id': get_track_id(filename),
                'filename': filename,
                'title': title,
                'artist': artist,
                'duration': 0,  # Можно добавить обработку через mutagen
                'size': file_size,
                'url': f'/api/music/{filename}'
            })

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/tracks', methods=['GET'])
def get_tracks():
    scan_music_folder()
    return jsonify(tracks_db)

@app.route('/api/music/<filename>', methods=['GET'])
def stream_music(filename):
    filename = secure_filename(filename)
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
        filepath = os.path.join(MUSIC_FOLDER, filename)
        file.save(filepath)
        
        scan_music_folder()
        track = next((t for t in tracks_db if t['filename'] == filename), None)
        
        return jsonify({
            'success': True,
            'track': track
        })
    
    return jsonify({'error': 'File type not allowed'}), 400

@app.errorhandler(413)
def too_large(_):
    return jsonify({'error': 'File is too large. Max size is 100 MB'}), 413

@app.route('/api/search', methods=['GET'])
def search_tracks():
    query = request.args.get('q', '').lower()
    scan_music_folder()
    
    results = [
        track for track in tracks_db
        if query in track['title'].lower() or query in track['artist'].lower()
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
