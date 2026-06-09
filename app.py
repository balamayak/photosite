import cgi
import json
import os
import sqlite3
import shutil
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, 'Assets')
IMAGES_DIR = os.path.join(ASSETS_DIR, 'images')
DB_PATH = os.path.join(ASSETS_DIR, 'gallery.db')

os.makedirs(IMAGES_DIR, exist_ok=True)


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL UNIQUE,
            original_name TEXT NOT NULL,
            uploaded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()


def sync_seed_images():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    existing = {row[0] for row in cur.execute('SELECT filename FROM images')}

    for file_name in sorted(os.listdir(IMAGES_DIR)):
        if not file_name.lower().endswith(('.jpg', '.jpeg', '.png', '.webp', '.gif')):
            continue
        relative_path = os.path.join('Assets', 'images', file_name).replace('\\', '/')
        if relative_path not in existing:
            cur.execute(
                'INSERT INTO images (filename, original_name) VALUES (?, ?)',
                (relative_path, file_name),
            )
    conn.commit()
    conn.close()


init_db()
sync_seed_images()


class Handler(BaseHTTPRequestHandler):
    server_version = 'PhotoSiteAdmin/1.0'

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == '/api/gallery':
            self._send_json(self._get_gallery())
            return

        if parsed.path == '/admin':
            self._serve_file('admin.html')
            return

        if parsed.path == '/gallery.html':
            self._serve_file('gallery.html')
            return

        if parsed.path.startswith('/Assets/') or parsed.path.startswith('/styles.css') or parsed.path.startswith('/script.js') or parsed.path.startswith('/index.html'):
            self._serve_file(parsed.path.lstrip('/'))
            return

        self._serve_file('index.html')

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == '/api/upload':
            self._handle_upload()
            return

        if parsed.path == '/api/delete-image':
            self._handle_delete()
            return

        self._send_json({'ok': False, 'error': 'Not found'}, status=404)

    def _handle_upload(self):
        try:
            form = cgi.FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={'REQUEST_METHOD': 'POST', 'CONTENT_TYPE': self.headers['Content-Type']},
            )
            file_item = form['image']
            if not file_item.file:
                self._send_json({'ok': False, 'error': 'No image uploaded'}, status=400)
                return

            original_name = os.path.basename(file_item.filename)
            if not original_name:
                self._send_json({'ok': False, 'error': 'Invalid file name'}, status=400)
                return

            ext = os.path.splitext(original_name)[1].lower() or '.jpg'
            safe_name = f"upload-{int(time.time())}{ext}"
            target_path = os.path.join(IMAGES_DIR, safe_name)

            with open(target_path, 'wb') as out:
                shutil.copyfileobj(file_item.file, out)

            relative_path = os.path.join('Assets', 'images', safe_name).replace('\\', '/')
            conn = sqlite3.connect(DB_PATH)
            cur = conn.cursor()
            cur.execute(
                'INSERT INTO images (filename, original_name) VALUES (?, ?)',
                (relative_path, original_name),
            )
            conn.commit()
            conn.close()

            self._send_json({'ok': True, 'path': '/' + relative_path})
        except Exception as exc:
            self._send_json({'ok': False, 'error': str(exc)}, status=500)

    def _handle_delete(self):
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length)
            payload = json.loads(body.decode('utf-8'))
            image_id = payload.get('id')

            if not image_id:
                self._send_json({'ok': False, 'error': 'Missing image id'}, status=400)
                return

            conn = sqlite3.connect(DB_PATH)
            cur = conn.cursor()
            cur.execute('SELECT filename FROM images WHERE id = ?', (image_id,))
            row = cur.fetchone()
            if not row:
                conn.close()
                self._send_json({'ok': False, 'error': 'Image not found'}, status=404)
                return

            file_path = os.path.join(BASE_DIR, row[0])
            if os.path.exists(file_path):
                os.remove(file_path)

            cur.execute('DELETE FROM images WHERE id = ?', (image_id,))
            conn.commit()
            conn.close()

            self._send_json({'ok': True})
        except Exception as exc:
            self._send_json({'ok': False, 'error': str(exc)}, status=500)

    def _get_gallery(self):
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        rows = cur.execute('''
            SELECT id, filename, original_name, uploaded_at
            FROM images
            ORDER BY id DESC
        ''').fetchall()
        conn.close()
        return [
            {
                'id': row[0],
                'filename': row[1],
                'path': '/' + row[1],
                'original_name': row[2],
                'uploaded_at': row[3],
            }
            for row in rows
        ]

    def _serve_file(self, relative_path):
        file_path = os.path.join(BASE_DIR, relative_path)
        if not os.path.exists(file_path):
            self._send_json({'ok': False, 'error': 'File not found'}, status=404)
            return

        ext = os.path.splitext(file_path)[1].lower()
        mime = {
            '.html': 'text/html; charset=utf-8',
            '.css': 'text/css; charset=utf-8',
            '.js': 'application/javascript; charset=utf-8',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.webp': 'image/webp',
            '.gif': 'image/gif',
        }.get(ext, 'application/octet-stream')

        with open(file_path, 'rb') as fh:
            content = fh.read()

        self.send_response(200)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _send_json(self, payload, status=200):
        body = json.dumps(payload).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return


if __name__ == '__main__':
    server = ThreadingHTTPServer(('0.0.0.0', 3000), Handler)
    print('PhotoSite admin server running at http://127.0.0.1:3000/')
    server.serve_forever()
