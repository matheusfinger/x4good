from functools import wraps
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from app.db import db

pages_bp = Blueprint("pages", __name__)


def login_obrigatorio(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "usuario" not in session:
            flash("Faça login para acessar esta página.", "erro")
            return redirect(url_for("pages.login"))
        return f(*args, **kwargs)
    return decorated


@pages_bp.route("/")
def index():
    if "usuario" in session:
        return redirect(url_for("pages.dashboard"))
    return render_template("index.html")


@pages_bp.route("/login", methods=["GET"])
def login():
    if "usuario" in session:
        return redirect(url_for("pages.dashboard"))
    return render_template("login.html")


@pages_bp.route("/cadastro", methods=["GET"])
def cadastro():
    if "usuario" in session:
        return redirect(url_for("pages.dashboard"))
    return render_template("cadastro.html")


@pages_bp.route("/dashboard", methods=["GET"])
@login_obrigatorio
def dashboard():
    posts = db.query("""
        MATCH (u:User)-[:PUBLICOU]->(p:Post)
        OPTIONAL MATCH (p)-[:NA_COMUNIDADE]->(c:Community)
        OPTIONAL MATCH (p)-[:TEM_TOPICO]->(t:Topic)
        OPTIONAL MATCH (p)-[:TEM_HASHTAG]->(h:Hashtag)
        OPTIONAL MATCH (p)-[rm:TEM_MIDIA]->(m:Media)
        OPTIONAL MATCH (marc:User)-[:MARCADO_EM]->(p)
        OPTIONAL MATCH (cm:Comment)-[:EM_POST]->(p)
        OPTIONAL MATCH (:User)-[cu:CURTIU]->(p)
        OPTIONAL MATCH (:User)-[comp:COMPARTILHOU]->(p)
        WITH u, p, c, t,
             collect(DISTINCT h.nome) AS hashtags,
             collect(DISTINCT marc.username) AS marcados,
             collect(DISTINCT {id: m.id, url: m.url, tipo: m.tipo, ordem: rm.ordem}) AS midias,
             count(DISTINCT cm) AS total_comentarios,
             count(DISTINCT cu) AS total_curtidas,
             count(DISTINCT comp) AS total_compartilhamentos
        RETURN p.id AS id,
               p.conteudo AS conteudo,
               toString(p.data_criacao) AS data_criacao,
               u.username AS autor,
               c.nome AS comunidade,
               t.nome AS topico,
               hashtags,
               marcados,
               [m IN midias WHERE m.id IS NOT NULL] AS midias,
               total_comentarios,
               total_curtidas,
               total_compartilhamentos,
               "Advertisement" IN labels(p) AS eh_anuncio,
               p.titulo AS titulo_anuncio,
               p.url_destino AS url_destino
        ORDER BY data_criacao DESC
        LIMIT 20
    """)

    comunidades = db.query("""
        MATCH (c:Community)
        OPTIONAL MATCH (m:User)-[:MEMBRO_DE]->(c)
        RETURN c.id AS id,
               c.nome AS nome,
               c.descricao AS descricao,
               count(DISTINCT m) AS total_membros
        ORDER BY total_membros DESC
        LIMIT 5
    """)

    eventos = db.query("""
        MATCH (e:Event)
        WHERE e.data_evento >= datetime()
        RETURN e.id AS id,
               e.nome AS nome,
               toString(e.data_evento) AS data_evento,
               e.link_transmissao AS link_transmissao
        ORDER BY e.data_evento ASC
        LIMIT 5
    """)

    return render_template(
        "dashboard.html",
        usuario=session["usuario"],
        posts=posts,
        comunidades=comunidades,
        eventos=eventos,
    )

@pages_bp.route("/posts/novo", methods=["GET"])
@login_obrigatorio
def novo_post():
    comunidades = db.query("""
        MATCH (c:Community)
        RETURN c.id AS id, c.nome AS nome
        ORDER BY c.nome ASC
    """)
    return render_template(
        "criar_post.html",
        usuario=session["usuario"],
        comunidades=comunidades,
    )

@pages_bp.route("/perfil/<username>", methods=["GET"])
@login_obrigatorio
def perfil(username):
    usuario_logado = session["usuario"]["username"]

    dados_perfil = db.query("""
        MATCH (u:User {username: $username})
        OPTIONAL MATCH (seg:User)-[:FOLLOWS]->(u)
        OPTIONAL MATCH (u)-[:FOLLOWS]->(sdo:User)
        OPTIONAL MATCH (u)-[:AMIGO_DE]-(amg:User)
        RETURN u.id AS id,
               u.username AS username,
               u.name AS name,
               toString(u.created_at) AS criado_em,
               count(DISTINCT seg) AS total_seguidores,
               count(DISTINCT sdo) AS total_seguindo,
               count(DISTINCT amg) AS total_amigos
    """, {"username": username})

    if not dados_perfil:
        flash("Usuário não encontrado.", "erro")
        return redirect(url_for("pages.dashboard"))

    relacao = {"segue": False, "bloqueou": False, "silenciou": False}
    if usuario_logado != username:
        res_rel = db.query("""
            MATCH (eu:User {username: $eu}), (alvo:User {username: $alvo})
            RETURN EXISTS((eu)-[:FOLLOWS]->(alvo)) AS segue,
                   EXISTS((eu)-[:BLOQUEOU]->(alvo)) AS bloqueou,
                   EXISTS((eu)-[:SILENCIOU]->(alvo)) AS silenciou
        """, {"eu": usuario_logado, "alvo": username})
        if res_rel:
            relacao = res_rel[0]

    posts = db.query("""
        MATCH (u:User {username: $username})-[:PUBLICOU]->(p:Post)
        OPTIONAL MATCH (p)-[:NA_COMUNIDADE]->(c:Community)
        OPTIONAL MATCH (p)-[:TEM_TOPICO]->(t:Topic)
        OPTIONAL MATCH (p)-[:TEM_HASHTAG]->(h:Hashtag)
        OPTIONAL MATCH (cm:Comment)-[:EM_POST]->(p)
        OPTIONAL MATCH (:User)-[cu:CURTIU]->(p)
        OPTIONAL MATCH (:User)-[comp:COMPARTILHOU]->(p)
        WITH p, c, t,
             collect(DISTINCT h.nome) AS hashtags,
             count(DISTINCT cm) AS total_comentarios,
             count(DISTINCT cu) AS total_curtidas,
             count(DISTINCT comp) AS total_compartilhamentos
        RETURN p.id AS id, p.conteudo AS conteudo, toString(p.data_criacao) AS data_criacao,
               c.nome AS comunidade, t.nome AS topico,
               hashtags, total_comentarios, total_curtidas, total_compartilhamentos
        ORDER BY data_criacao DESC
    """, {"username": username})

    return render_template(
        "perfil.html",
        usuario=session["usuario"],
        perfil=dados_perfil[0],
        eh_proprio_perfil=(usuario_logado == username),
        relacao=relacao,
        posts=posts,
    )

@pages_bp.route("/comunidades/painel", methods=["GET"])
@login_obrigatorio
def comunidades():
    busca = (request.args.get("busca") or "").strip()
    usuario_logado = session["usuario"]["username"]

    lista = db.query("""
        MATCH (c:Community)
        WHERE $busca = "" OR toLower(c.nome) CONTAINS toLower($busca)
        OPTIONAL MATCH (m:User)-[:MEMBRO_DE]->(c)
        OPTIONAL MATCH (p:Post)-[:NA_COMUNIDADE]->(c)
        OPTIONAL MATCH (eu:User {username: $eu})
        RETURN c.id AS id,
               c.nome AS nome,
               c.descricao AS descricao,
               c.icone_url AS icone_url,
               c.privada AS privada,
               count(DISTINCT m) AS total_membros,
               count(DISTINCT p) AS total_posts,
               EXISTS((eu)-[:MEMBRO_DE]->(c)) AS sou_membro
        ORDER BY total_membros DESC, c.nome ASC
    """, {"busca": busca, "eu": usuario_logado})

    return render_template(
        "comunidades.html",
        usuario=session["usuario"],
        comunidades=lista,
        busca=busca,
    )

@pages_bp.route("/eventos/painel", methods=["GET"])
@login_obrigatorio
def eventos():
    mostrar_todos = request.args.get("todos", "false").lower() == "true"
    usuario_logado = session["usuario"]["username"]

    lista_eventos = db.query("""
        MATCH (criador:User)-[:CRIOU_EVENTO]->(e:Event)
        WHERE $mostrar_todos OR e.data_evento >= datetime()
        OPTIONAL MATCH (e)-[:DA_COMUNIDADE]->(c:Community)
        OPTIONAL MATCH (p:User)-[:PARTICIPA_DE]->(e)
        WITH e, criador, c, count(DISTINCT p) AS total_participantes
        OPTIONAL MATCH (eu:User {username: $eu})-[r:PARTICIPA_DE]->(e)
        RETURN e.id AS id,
               e.nome AS nome,
               toString(e.data_evento) AS data_evento,
               e.link_calendario AS link_calendario,
               e.link_transmissao AS link_transmissao,
               criador.username AS criador,
               c.nome AS comunidade,
               total_participantes,
               r.status AS meu_status
        ORDER BY e.data_evento ASC
    """, {"mostrar_todos": mostrar_todos, "eu": usuario_logado})

    comunidades = db.query("""
        MATCH (c:Community)
        RETURN c.id AS id, c.nome AS nome
        ORDER BY c.nome ASC
    """)

    return render_template(
        "eventos.html",
        usuario=session["usuario"],
        eventos=lista_eventos,
        comunidades=comunidades,
        mostrar_todos=mostrar_todos,
    )