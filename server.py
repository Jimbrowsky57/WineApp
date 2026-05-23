#!/usr/bin/env python3
"""
Wine List Analyzer - Local Server
Run with: python server.py
Then open Chrome and go to: http://localhost:8080
"""

import json
import os
import urllib.request
import urllib.error
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

PORT = int(os.environ.get('PORT', 8080))
ANTHROPIC_API_KEY = os.environ.get('ANTHROPIC_API_KEY', '')

class Handler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        print(f"  {args[0]} {args[1]}")

    def do_GET(self):
        if self.path in ('/', '/index.html', '/wine-list-analyzer.html'):
            self.serve_file('wine-list-analyzer.html', 'text/html')
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path == '/api/claude':
            self.proxy_to_claude()
        else:
            self.send_error(404)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_cors_headers()
        self.end_headers()

    def send_cors_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')

    def serve_file(self, filename, content_type):
        path = Path(filename)
        if not path.exists():
            self.send_error(404, f'File not found: {filename}')
            return
        content = path.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', len(content))
        self.send_cors_headers()
        self.end_headers()
        self.wfile.write(content)

    def proxy_to_claude(self):
        try:
            if not ANTHROPIC_API_KEY:
                self.send_json_error(500, 'API key not configured on server.')
                return

            length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(length)
            payload = json.loads(body)

            req = urllib.request.Request(
                'https://api.anthropic.com/v1/messages',
                data=json.dumps(payload).encode('utf-8'),
                headers={
                    'Content-Type': 'application/json',
                    'x-api-key': ANTHROPIC_API_KEY,
                    'anthropic-version': '2023-06-01'
                },
                method='POST'
            )

            with urllib.request.urlopen(req) as resp:
                response_body = resp.read()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', len(response_body))
                self.send_cors_headers()
                self.end_headers()
                self.wfile.write(response_body)

        except urllib.error.HTTPError as e:
            error_body = e.read()
            self.send_response(e.code)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', len(error_body))
            self.send_cors_headers()
            self.end_headers()
            self.wfile.write(error_body)

        except Exception as e:
            self.send_json_error(500, str(e))

    def send_json_error(self, code, message):
        body = json.dumps({'error': message}).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', len(body))
        self.send_cors_headers()
        self.end_headers()
        self.wfile.write(body)


if __name__ == '__main__':
    server = HTTPServer(('0.0.0.0', PORT), Handler)
    print(f'\n  Wine List Analyzer is running!')
    print(f'  Open Chrome and go to: http://localhost:{PORT}')
    print(f'\n  Press Ctrl+C to stop.\n')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\n  Server stopped.')
