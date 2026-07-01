import json
import os
from datetime import date
from flask import Flask, render_template, request, redirect, url_for, send_file, abort
from werkzeug.utils import secure_filename

app = Flask(__name__)

DATA_FOLDER = os.path.join(app.root_path, 'data')
UPLOAD_FOLDER = os.path.join(DATA_FOLDER, 'uploads')
NOVEL_JSON = os.path.join(DATA_FOLDER, 'novel.json')
ALLOWED_EXTENSIONS = {'pdf'}
GENRES = ["Fantasi", "Romance", "Horor", "Thriller", "Komedi", "Drama", "Sci-Fi", "Sejarah", "Biografi", "Lainnya"]

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def load_novels():
    if not os.path.exists(NOVEL_JSON):
        return []
    with open(NOVEL_JSON, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_novels(novels):
    with open(NOVEL_JSON, 'w', encoding='utf-8') as f:
        json.dump(novels, f, ensure_ascii=False, indent=2)


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    novels = load_novels()
    search = request.args.get('search', '').strip().lower()
    genre = request.args.get('genre', '').strip()

    if search:
        novels = [n for n in novels if search in n['judul'].lower() or search in n['penulis'].lower()]
    if genre:
        novels = [n for n in novels if n['genre'] == genre]

    all_genres = sorted(set(n['genre'] for n in novels))

    return render_template('index.html', novels=novels, genres=all_genres, search=request.args.get('search', ''), selected_genre=genre)


@app.route('/upload', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        judul = request.form.get('judul', '').strip()
        penulis = request.form.get('penulis', '').strip()
        genre = request.form.get('genre', '').strip()
        deskripsi = request.form.get('deskripsi', '').strip()
        file = request.files.get('file')

        if not all([judul, penulis, genre, deskripsi]):
            return render_template('upload.html', genres=GENRES, error='Semua field harus diisi!')

        if not file or file.filename == '':
            return render_template('upload.html', genres=GENRES, error='File PDF harus dipilih!')

        if not allowed_file(file.filename):
            return render_template('upload.html', genres=GENRES, error='Hanya file PDF yang diizinkan!')

        filename = secure_filename(file.filename)
        name, ext = os.path.splitext(filename)
        filename = f"{name}_{date.today().isoformat()}{ext}"
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)

        novels = load_novels()
        new_id = max((n['id'] for n in novels), default=0) + 1
        novel = {
            'id': new_id,
            'judul': judul,
            'penulis': penulis,
            'genre': genre,
            'deskripsi': deskripsi,
            'filename': filename,
            'upload_date': date.today().isoformat()
        }
        novels.append(novel)
        save_novels(novels)

        return redirect(url_for('index'))

    return render_template('upload.html', genres=GENRES)


@app.route('/read/<int:novel_id>')
def read(novel_id):
    novels = load_novels()
    novel = next((n for n in novels if n['id'] == novel_id), None)
    if not novel:
        abort(404)
    return render_template('read.html', novel=novel)


@app.route('/delete/<int:novel_id>', methods=['POST'])
def delete(novel_id):
    novels = load_novels()
    novel = next((n for n in novels if n['id'] == novel_id), None)
    if not novel:
        abort(404)

    filepath = os.path.join(UPLOAD_FOLDER, novel['filename'])
    if os.path.exists(filepath):
        os.remove(filepath)

    novels = [n for n in novels if n['id'] != novel_id]
    save_novels(novels)
    return redirect(url_for('index'))


@app.route('/uploads/<filename>')
def serve_pdf(filename):
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    if not os.path.exists(filepath):
        abort(404)
    return send_file(filepath, mimetype='application/pdf')


if __name__ == '__main__':
    app.run(debug=True)
