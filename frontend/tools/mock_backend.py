"""Backend FALSO em memória, só para testar/demonstrar o front sem tocar no Neo4j.

Imita as rotas que existem hoje no Flask (inclusive as manias: erros de "não
encontrado" voltam 400, chaves em PT/EN misturadas) e, por padrão, também as rotas
futuras que o front já espera.

Uso (porta 5000, no lugar do Flask real):
    python frontend/tools/mock_backend.py                  # existente + futuras
    python frontend/tools/mock_backend.py --only-existing  # só o que existe hoje
    python frontend/tools/mock_backend.py --break-posts    # GET /content/posts -> 500 HTML
"""
import argparse
import json
import re
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ARGS = None


def now():
    # formato parecido com toString(datetime()) do Neo4j (nanossegundos)
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f") + "000Z"


users = {
    "matheus": {"id": "u1", "name": "Matheus", "created_at": "2025-03-01T10:00:00.123456789Z"},
    "dupla": {"id": "u2", "name": "Parceiro", "created_at": "2025-03-02T10:00:00Z"},
    "ana": {"id": "u3", "name": "Ana", "created_at": "2025-03-03T10:00:00.5Z"},
    "bia.dev": {"id": "u4", "name": "Beatriz Souza", "created_at": "2025-04-01T10:00:00Z"},
    "carlos_g": {"id": "u5", "name": "Carlos Gomes", "created_at": "2025-04-05T10:00:00Z"},
}
follows = {("matheus", "dupla"), ("dupla", "ana"), ("dupla", "bia.dev"), ("ana", "carlos_g")}
friends = set()
blocks, mutes = set(), set()
posts = [
    {"id": "p1", "content": "Primeiro post do X4Good no Neo4j!", "created_at": "2025-05-01T12:00:00.123456789Z",
     "author": "matheus", "community": "Ciência de Dados UFC", "hashtags": ["neo4j"], "likes": 2, "comments": []},
    {"id": "p2", "content": "Grafos deixam recomendações muito mais naturais. <b>Teste</b> de & e \"aspas\".",
     "created_at": "2025-05-02T09:30:00Z", "author": "ana", "community": None, "hashtags": ["grafos", "cypher"],
     "likes": 0, "comments": []},
    {"id": "p3", "content": "Alguém já usou MERGE com ON CREATE SET em produção? " + "texto longo " * 25,
     "created_at": "2025-05-03T18:45:00Z", "author": "dupla", "community": "Ciência de Dados UFC",
     "hashtags": [], "likes": 5, "comments": []},
]
communities = ["Ciência de Dados UFC", "Grafos & Cia"]


def err(msg, status=400):
    return status, {"erro": msg}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *a):
        print(f"[mock] {fmt % a}")

    def _reply(self, status, data, ctype="application/json; charset=utf-8"):
        body = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        try:
            return json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return {}

    def _route(self, method):
        path = self.path.split("?")[0].rstrip("/") or "/"
        body = self._body() if method in ("POST", "PUT") else {}
        status, data = self.dispatch(method, path, body)
        if isinstance(data, bytes):
            return self._reply(status, data, "text/html; charset=utf-8")
        self._reply(status, data)

    def do_OPTIONS(self):
        # como o Flask: 200 + Allow para rotas que existem, 404 para as que não existem
        path = self.path.split("?")[0].rstrip("/") or "/"
        future = not ARGS.only_existing
        table = [
            (r"/content/posts", "GET, HEAD, OPTIONS" + (", POST" if future else "")),
            (r"/content/posts/[^/]+/comments", "GET, POST, HEAD, OPTIONS" if future else None),
            (r"/content/posts/[^/]+/curtir", "POST, OPTIONS" if future else None),
            (r"/content/communities", "GET, POST, HEAD, OPTIONS" if future else None),
            (r"/recommendations/friends/[^/]+", "GET, HEAD, OPTIONS"),
            (r"/recommendations/(communities|content)/[^/]+", "GET, HEAD, OPTIONS" if future else None),
        ]
        for pat, allow in table:
            if re.fullmatch(pat, path):
                if allow is None:
                    break
                self.send_response(200)
                self.send_header("Allow", allow)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
        self._reply(404, b"<!doctype html><title>404</title>", "text/html; charset=utf-8")

    do_GET = lambda self: self._route("GET")
    do_POST = lambda self: self._route("POST")
    do_PUT = lambda self: self._route("PUT")

    # ------------------------------------------------------------------
    def dispatch(self, method, path, b):
        future = not ARGS.only_existing
        html404 = b"<!doctype html><title>404 Not Found</title><h1>Not Found</h1>"
        html405 = b"<!doctype html><title>405 Method Not Allowed</title><h1>Method Not Allowed</h1>"

        if path == "/" and method == "GET":
            return 200, {"status": "online", "posts": [{"autor": p["author"], "texto": p["content"]} for p in posts[:20]]}

        # ---------- usuários (existente) ----------
        if path == "/users":
            if method != "POST":
                return 405, html405
            u, n = b.get("nome_usuario"), b.get("nome")
            if not u or not n:
                return err("Nome de usuário e nome são obrigatórios")
            if u in users:
                return err("Nome de usuário já existe")
            users[u] = {"id": str(uuid.uuid4()), "name": n, "created_at": now()}
            return 200, {"id": users[u]["id"], "username": u, "name": n}

        m = re.fullmatch(r"/users/([^/]+)", path)
        if m:
            name = m.group(1)
            from urllib.parse import unquote
            name = unquote(name)
            if method == "GET":
                found = [{"id": v["id"], "nome_usuario": k, "nome": v["name"], "criado_em": v["created_at"]}
                         for k, v in sorted(users.items()) if name.lower() in k.lower()]
                return (200, {"usuarios": found}) if found else err("Nenhum Usuário encontrado")
            if method == "PUT":
                nn = (b.get("nome_novo") or "").strip() or None
                nu = (b.get("nome_usuario_novo") or "").strip() or None
                if not nn and not nu:
                    return err("Nenhum campo foi preenchido")
                if nu and nu != name and nu in users:
                    return err("Nome de usuário já existe")
                if name not in users:
                    return err("Usuário não encontrado")
                if nn:
                    users[name]["name"] = nn
                if nu and nu != name:
                    users[nu] = users.pop(name)
                return 200, {"mensagem": "Atualizado com sucesso"}
            return 405, html405

        m = re.fullmatch(r"/users/([^/]+)/(seguir|deixar-de-seguir|bloquear|mutar)", path)
        if m:
            from urllib.parse import unquote
            target, action = unquote(m.group(1)), m.group(2)
            if method != "POST":
                return 405, html405
            me = b.get("nome_usuario")
            if me == target:
                return err("Não é possível fazer isso consigo mesmo")
            if action == "deixar-de-seguir":
                if (me, target) not in follows:
                    return err("Você não segue esse usuário")
                follows.discard((me, target))
                friends.discard(frozenset((me, target)))
                return 200, {"mensagem": "Você deixou de seguir o usuário"}
            if me not in users or target not in users:
                return err("Usuário não encontrado")
            if action == "seguir":
                follows.add((me, target))
                if (target, me) in follows:
                    friends.add(frozenset((me, target)))
                    return 200, {"mensagem": "Você começou a seguir o usuário e vocês agora são amigos"}
                return 200, {"mensagem": "Você começou a seguir o usuário"}
            if action == "bloquear":
                blocks.add((me, target))
                return 200, {"mensagem": "Você bloqueou o usuário"}
            mutes.add((me, target))
            return 200, {"mensagem": "Você mutou o usuário"}

        # ---------- conteúdo ----------
        if path == "/content/posts":
            if method == "GET":
                if ARGS.break_posts:
                    return 500, b"<!doctype html><title>500</title><h1>Internal Server Error</h1>"
                return 200, [{k: v for k, v in p.items() if k not in ("likes", "comments")} | (
                    {"likes": p["likes"], "comments_count": len(p["comments"])} if future else {})
                    for p in sorted(posts, key=lambda x: x["created_at"], reverse=True)]
            if method == "POST" and future:
                text = (b.get("conteudo") or "").strip()
                if not text or b.get("nome_usuario") not in users:
                    return err("Conteúdo e usuário válidos são obrigatórios")
                p = {"id": "p" + uuid.uuid4().hex[:6], "content": text, "created_at": now(),
                     "author": b["nome_usuario"], "community": b.get("comunidade") or None,
                     "hashtags": b.get("hashtags") or [], "likes": 0, "comments": []}
                posts.append(p)
                return 200, {"id": p["id"], "mensagem": "Post criado"}
            return 405, html405

        m = re.fullmatch(r"/content/posts/([^/]+)/(comments|curtir)", path)
        if m and future:
            post = next((p for p in posts if p["id"] == m.group(1)), None)
            if not post:
                return err("Post não encontrado")
            if m.group(2) == "curtir" and method == "POST":
                post["likes"] += 1
                return 200, {"mensagem": "Curtido", "curtidas": post["likes"]}
            if m.group(2) == "comments" and method == "POST":
                text = (b.get("texto") or "").strip()
                if not text:
                    return err("Texto obrigatório")
                post["comments"].append({"id": uuid.uuid4().hex[:6], "author": b.get("nome_usuario"),
                                         "content": text, "created_at": now()})
                return 200, {"mensagem": "Comentário criado"}
            if m.group(2) == "comments" and method == "GET":
                return 200, post["comments"]
            return 405, html405

        if path == "/content/communities" and future:
            if method == "GET":
                return 200, [{"id": f"c{i}", "name": n} for i, n in enumerate(communities)]
            if method == "POST":
                n = (b.get("nome") or "").strip()
                if not n:
                    return err("Nome obrigatório")
                if n in communities:
                    return err("Comunidade já existe")
                communities.append(n)
                return 200, {"mensagem": "Comunidade criada"}

        # ---------- recomendações ----------
        m = re.fullmatch(r"/recommendations/(friends|communities|content)/([^/]+)", path)
        if m and method == "GET":
            kind, uid = m.groups()
            me = next((k for k, v in users.items() if v["id"] == uid), None)
            if kind == "friends":
                if not me:
                    return 200, []
                out = {}
                for a, b2 in follows:
                    if a == me:
                        for c, d in follows:
                            if c == b2 and d != me and (me, d) not in follows:
                                out[d] = out.get(d, 0) + 1
                return 200, [{"id": users[k]["id"], "username": k, "amigos_em_comum": v}
                             for k, v in sorted(out.items(), key=lambda kv: -kv[1])][:5]
            if future and kind == "communities":
                return 200, [{"id": "c1", "name": "Grafos & Cia", "membros_em_comum": 2}]
            if future and kind == "content":
                return 200, [{"id": "p3", "content": posts[2]["content"][:80], "author": "dupla"}]

        return 404, html404


def main():
    global ARGS
    ap = argparse.ArgumentParser()
    ap.add_argument("--only-existing", action="store_true")
    ap.add_argument("--break-posts", action="store_true")
    ap.add_argument("--port", type=int, default=5000)
    ARGS = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", ARGS.port), Handler)
    print(f"Mock backend em http://127.0.0.1:{ARGS.port}  only_existing={ARGS.only_existing} break_posts={ARGS.break_posts}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
