import json
import os
import sqlite3
import shutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, 'Assets')
IMAGES_DIR = os.path.join(ASSETS_DIR, 'images')
DB_PATH = os.path.join(ASSETS_DIR, 'gallery.db')


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != '/api/delete-image':
            self._send_json({'ok': False, 'error': 'Not found'}, 404)
            return

        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)
        try:
            payload = json.loads(body.decode('utf-8'))
        except Exception:
            self._send_json({'ok': False, 'error': 'Invalid JSON'}, 400)
            return

        image_id = payload.get('id')
        if not image_id:
            self._send_json({'ok': False, 'error': 'Missing image id'}, 400)
            return

        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute('SELECT filename, original_name FROM images WHERE id = ?', (image_id,))
        row = cur.fetchone()
        if not row:
            conn.close()
            self._send_json({'ok': False, 'error': 'Image not found'}, 404)
            return

        file_path = os.path.join(BASE_DIR, row[0])
        if os.path.exists(file_path):
            os.remove(file_path)

        cur.execute('DELETE FROM images WHERE id = ?', (image_id,))
        conn.commit()
        conn.close()

        self._send_json({'ok': True})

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
    server = ThreadingHTTPServer(('127.0.0.1', 3001), Handler)
    print('Delete server running on http://127.0.0.1:3001')
    server.serve_forever()
