"""Servidor do front-end do X4Good (somente biblioteca padrão).

- Serve os arquivos estáticos desta pasta.
- Encaminha (proxy) as rotas da API para o backend Flask, evitando CORS.

Uso:
    python frontend/serve.py
Variáveis opcionais:
    BACKEND_URL    (padrão http://127.0.0.1:5000)
    FRONTEND_PORT  (padrão 8080)
"""
import json
import mimetypes
import os
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
BACKEND = os.getenv("BACKEND_URL", "http://127.0.0.1:5000").rstrip("/")
PORT = int(os.getenv("FRONTEND_PORT", "8080"))
PROXY_PREFIXES = ("/users", "/content", "/recommendations")
# Pastas/arquivos que nunca devem ser servidos como estático
HIDDEN = {"serve.py", "tools", "README.md", "__pycache__"}

mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/css", ".css")


class Handler(BaseHTTPRequestHandler):
    server_version = "X4GoodFront/1.0"

    # --- utilidades -------------------------------------------------
    def _send(self, status, body=b"", ctype="application/json; charset=utf-8", extra=None):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, status, data):
        self._send(status, json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def log_message(self, fmt, *args):  # log enxuto
        print(f"[front] {self.address_string()} {fmt % args}")

    # --- proxy ------------------------------------------------------
    def _is_api(self, path):
        return path == "/api-status" or any(
            path == p or path.startswith(p + "/") for p in PROXY_PREFIXES
        )

    @staticmethod
    def _allow(resp):
        # repassa o cabeçalho Allow (o front usa OPTIONS para descobrir rotas existentes)
        allow = resp.headers.get("Allow")
        return {"Allow": allow} if allow else None

    def _proxy(self):
        parts = urlsplit(self.path)
        target_path = "/" if parts.path == "/api-status" else parts.path
        url = BACKEND + target_path + (f"?{parts.query}" if parts.query else "")
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else None
        headers = {"Accept": "application/json"}
        if self.headers.get("Content-Type"):
            headers["Content-Type"] = self.headers["Content-Type"]
        req = urllib.request.Request(url, data=body, method=self.command, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                self._send(resp.status, resp.read(), resp.headers.get("Content-Type", "application/json"),
                           self._allow(resp))
        except urllib.error.HTTPError as err:  # 4xx / 5xx do backend: repassa como veio
            self._send(err.code, err.read(), err.headers.get("Content-Type", "application/json"),
                       self._allow(err))
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
            self._json(502, {"erro": "backend_offline"})

    # --- estáticos --------------------------------------------------
    def _static(self):
        path = unquote(urlsplit(self.path).path)
        if path in ("", "/"):
            path = "/index.html"
        rel = Path(path.lstrip("/"))
        target = (ROOT / rel).resolve()
        inside = ROOT in target.parents or target == ROOT
        if not inside or rel.parts[0] in HIDDEN or not target.is_file():
            # rota desconhecida: o roteador do front (hash) trata; devolve 404 simples
            return self._json(404, {"erro": "não encontrado"})
        ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        self._send(200, target.read_bytes(), ctype)

    def _handle(self):
        path = urlsplit(self.path).path
        if self._is_api(path):
            return self._proxy()
        if self.command in ("GET", "HEAD"):
            return self._static()
        self._json(405, {"erro": "método não permitido"})

    do_GET = do_HEAD = do_POST = do_PUT = do_DELETE = do_PATCH = do_OPTIONS = _handle


def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"X4Good front em http://127.0.0.1:{PORT}  (backend: {BACKEND})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrado.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
