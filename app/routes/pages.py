from datetime import datetime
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

@pages_bp.app_template_filter("data_br")
def formatar_data_br(valor, com_hora=False):
    if not valor:
        return ""
    try:
        dt = datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
        return dt.strftime("%d/%m/%Y às %H:%M") if com_hora else dt.strftime("%d/%m/%Y")
    except ValueError:
        return str(valor)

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

@pages_bp.route("/verificar-dispositivo", methods=["GET"])
def verificar_dispositivo():
    if "usuario" in session:
        return redirect(url_for("pages.dashboard"))
    if "verificacao_pendente" not in session:
        return redirect(url_for("pages.login"))
    return render_template("verificar_dispositivo.html", pendente=session["verificacao_pendente"])


@pages_bp.route("/dashboard", methods=["GET"])
@login_obrigatorio
def dashboard():
    usuario_logado = session["usuario"]["username"]

    posts = db.query("""
        MATCH (eu:User {username: $eu})
        MATCH (u:User)-[:PUBLICOU]->(p:Post)
        OPTIONAL MATCH (p)-[:NA_COMUNIDADE]->(c:Community)
        WITH eu, u, p, c
        WHERE NOT (eu)-[:SILENCIOU]->(u)
          AND NOT (eu)-[:BLOQUEOU]->(u)
          AND NOT (u)-[:BLOQUEOU]->(eu)
          AND (p.visibilidade <> "privado" OR u.username = $eu)
          AND (
            (c IS NOT NULL AND (eu)-[:MEMBRO_DE]->(c))
            OR
            (c IS NULL AND (u.username = $eu OR (eu)-[:AMIGO_DE]-(u)))
          )
        OPTIONAL MATCH (p)-[:EM_LOCAL]->(loc:Location)
        OPTIONAL MATCH (p)-[:TEM_TOPICO]->(t:Topic)
        OPTIONAL MATCH (p)-[:TEM_HASHTAG]->(h:Hashtag)
        OPTIONAL MATCH (p)-[rm:TEM_MIDIA]->(m:Media)
        OPTIONAL MATCH (marc:User)-[:MARCADO_EM]->(p)
        OPTIONAL MATCH (cm:Comment)-[:EM_POST]->(p)
        OPTIONAL MATCH (:User)-[cu:CURTIU]->(p)
        OPTIONAL MATCH (:User)-[comp:COMPARTILHOU]->(p)
        WITH u, p, c, t, loc,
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
               p.url_destino AS url_destino,
               loc.nome AS local_nome,
               loc.cidade AS local_cidade,
               loc.latitude AS local_lat,
               loc.longitude AS local_lon
        ORDER BY data_criacao DESC
        LIMIT 20
    """, {"eu": usuario_logado})

    comunidades = db.query("""
        MATCH (eu:User {username: $eu})-[:MEMBRO_DE]->(c:Community)
        OPTIONAL MATCH (m:User)-[:MEMBRO_DE]->(c)
        RETURN c.id AS id,
               c.nome AS nome,
               c.descricao AS descricao,
               count(DISTINCT m) AS total_membros
        ORDER BY c.nome ASC
    """, {"eu": usuario_logado})

    eventos = db.query("""
        MATCH (eu:User {username: $eu})-[r:PARTICIPA_DE {status: "confirmado"}]->(e:Event)
        WHERE e.data_evento >= datetime()
        RETURN e.id AS id,
               e.nome AS nome,
               toString(e.data_evento) AS data_evento,
               e.link_transmissao AS link_transmissao
        ORDER BY e.data_evento ASC
    """, {"eu": usuario_logado})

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
        OPTIONAL MATCH (seg:User)-[:SEGUE]->(u)
        OPTIONAL MATCH (u)-[:SEGUE]->(sdo:User)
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
            RETURN EXISTS((eu)-[:SEGUE]->(alvo)) AS segue,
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

    dispositivos = []
    dispositivo_atual_id = request.cookies.get("device_id") or ""
    if usuario_logado == username:
        dispositivos = db.query("""
            MATCH (u:User {username: $username})-[r:USA_DISPOSITIVO]->(d:Device)
            RETURN d.id AS id,
                   d.nome AS nome,
                   d.tipo AS tipo,
                   toString(r.primeiro_acesso) AS primeiro_acesso,
                   toString(r.ultimo_acesso) AS ultimo_acesso,
                   r.total_acessos AS total_acessos
            ORDER BY ultimo_acesso DESC
        """, {"username": username})

    return render_template(
        "perfil.html",
        usuario=session["usuario"],
        perfil=dados_perfil[0],
        eh_proprio_perfil=(usuario_logado == username),
        relacao=relacao,
        posts=posts,
        dispositivos=dispositivos,
        dispositivo_atual_id=dispositivo_atual_id,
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

@pages_bp.route("/buscar", methods=["GET"])
@login_obrigatorio
def buscar():
    tipo = (request.args.get("tipo") or "usuarios").strip()
    if tipo not in ("usuarios", "comunidades", "eventos"):
        tipo = "usuarios"

    q = (request.args.get("q") or "").strip()
    usuario_logado = session["usuario"]["username"]
    resultados = []

    if q:
        if tipo == "usuarios":
            resultados = db.query("""
                MATCH (eu:User {username: $eu})
                MATCH (u:User)
                WHERE (toLower(u.username) CONTAINS toLower($q)
                    OR toLower(u.name) CONTAINS toLower($q))
                  AND NOT (eu)-[:BLOQUEOU]->(u)
                  AND NOT (u)-[:BLOQUEOU]->(eu)
                RETURN u.username AS username,
                       u.name AS name,
                       EXISTS((eu)-[:SEGUE]->(u)) AS segue
                ORDER BY u.username ASC
            """, {"q": q, "eu": usuario_logado})

        elif tipo == "comunidades":
            resultados = db.query("""
                MATCH (eu:User {username: $eu})
                MATCH (c:Community)
                WHERE toLower(c.nome) CONTAINS toLower($q)
                   OR toLower(coalesce(c.descricao, "")) CONTAINS toLower($q)
                OPTIONAL MATCH (m:User)-[:MEMBRO_DE]->(c)
                RETURN c.id AS id,
                       c.nome AS nome,
                       c.descricao AS descricao,
                       c.privada AS privada,
                       count(DISTINCT m) AS total_membros,
                       EXISTS((eu)-[:MEMBRO_DE]->(c)) AS sou_membro
                ORDER BY total_membros DESC, c.nome ASC
            """, {"q": q, "eu": usuario_logado})

        elif tipo == "eventos":
            resultados = db.query("""
                MATCH (criador:User)-[:CRIOU_EVENTO]->(e:Event)
                WHERE toLower(e.nome) CONTAINS toLower($q)
                OPTIONAL MATCH (e)-[:DA_COMUNIDADE]->(c:Community)
                OPTIONAL MATCH (p:User)-[:PARTICIPA_DE]->(e)
                WITH e, criador, c, count(DISTINCT p) AS total_participantes
                OPTIONAL MATCH (eu:User {username: $eu})-[r:PARTICIPA_DE]->(e)
                RETURN e.id AS id,
                       e.nome AS nome,
                       toString(e.data_evento) AS data_evento,
                       e.link_transmissao AS link_transmissao,
                       criador.username AS criador,
                       c.nome AS comunidade,
                       total_participantes,
                       r.status AS meu_status
                ORDER BY e.data_evento ASC
            """, {"q": q, "eu": usuario_logado})

    return render_template(
        "buscar.html",
        usuario=session["usuario"],
        tipo=tipo,
        q=q,
        resultados=resultados,
    )

@pages_bp.route("/comunidades/<comunidade_id>/painel", methods=["GET"])
@login_obrigatorio
def detalhe_comunidade(comunidade_id):
    usuario_logado = session["usuario"]["username"]

    dados = db.query("""
        MATCH (c:Community {id: $comunidade_id})
        OPTIONAL MATCH (m:User)-[:MEMBRO_DE]->(c)
        OPTIONAL MATCH (adm:User)-[:MEMBRO_DE {papel: "admin"}]->(c)
        OPTIONAL MATCH (eu:User {username: $eu})
        OPTIONAL MATCH (c)-[:TEM_SEDE_EM]->(loc:Location)
        RETURN c.id AS id,
               c.nome AS nome,
               c.descricao AS descricao,
               c.icone_url AS icone_url,
               c.privada AS privada,
               toString(c.data_criacao) AS data_criacao,
               count(DISTINCT m) AS total_membros,
               collect(DISTINCT {username: adm.username, name: adm.name}) AS admins,
               EXISTS((eu)-[:MEMBRO_DE]->(c)) AS sou_membro,
               loc.nome AS local_nome,
               loc.cidade AS local_cidade,
               loc.latitude AS local_lat,
               loc.longitude AS local_lon
    """, {"comunidade_id": comunidade_id, "eu": usuario_logado})

    if not dados:
        flash("Comunidade não encontrada.", "erro")
        return redirect(url_for("pages.comunidades"))

    comunidade = dados[0]
    comunidade["admins"] = [a for a in comunidade["admins"] if a["username"]]

    posts = []
    if not comunidade["privada"] or comunidade["sou_membro"]:
        posts = db.query("""
            MATCH (eu:User {username: $eu})
            MATCH (u:User)-[:PUBLICOU]->(p:Post)-[:NA_COMUNIDADE]->(c:Community {id: $comunidade_id})
            WHERE NOT (eu)-[:BLOQUEOU]->(u)
              AND NOT (u)-[:BLOQUEOU]->(eu)
            OPTIONAL MATCH (p)-[:TEM_TOPICO]->(t:Topic)
            OPTIONAL MATCH (p)-[:TEM_HASHTAG]->(h:Hashtag)
            OPTIONAL MATCH (p)-[rm:TEM_MIDIA]->(m:Media)
            OPTIONAL MATCH (marc:User)-[:MARCADO_EM]->(p)
            OPTIONAL MATCH (cm:Comment)-[:EM_POST]->(p)
            OPTIONAL MATCH (:User)-[cu:CURTIU]->(p)
            OPTIONAL MATCH (:User)-[comp:COMPARTILHOU]->(p)
            WITH u, p, t,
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
        """, {"comunidade_id": comunidade_id, "eu": usuario_logado})

    comunidade["data_criacao"] = formatar_data_br(comunidade["data_criacao"])

    return render_template(
        "comunidade_detalhe.html",
        usuario=session["usuario"],
        comunidade=comunidade,
        posts=posts,
    )

@pages_bp.route("/eventos/<evento_id>/painel", methods=["GET"])
@login_obrigatorio
def detalhe_evento(evento_id):
    usuario_logado = session["usuario"]["username"]

    dados = db.query("""
        MATCH (criador:User)-[:CRIOU_EVENTO]->(e:Event {id: $evento_id})
        OPTIONAL MATCH (e)-[:DA_COMUNIDADE]->(c:Community)
        OPTIONAL MATCH (eu:User {username: $eu})-[meu_r:PARTICIPA_DE]->(e)
        OPTIONAL MATCH (conf:User)-[:PARTICIPA_DE {status: "confirmado"}]->(e)
        OPTIONAL MATCH (inter:User)-[:PARTICIPA_DE {status: "interessado"}]->(e)
        OPTIONAL MATCH (e)-[:OCORRE_EM]->(loc:Location)
        RETURN e.id AS id,
               e.nome AS nome,
               toString(e.data_evento) AS data_evento,
               toString(e.data_criacao) AS data_criacao,
               e.imagem_url AS imagem_url,
               e.link_calendario AS link_calendario,
               e.link_transmissao AS link_transmissao,
               criador.username AS criador,
               c.id AS comunidade_id,
               c.nome AS comunidade,
               meu_r.status AS meu_status,
               count(DISTINCT conf) AS total_confirmados,
               count(DISTINCT inter) AS total_interessados,
               loc.nome AS local_nome,
               loc.cidade AS local_cidade,
               loc.latitude AS local_lat,
               loc.longitude AS local_lon
    """, {"evento_id": evento_id, "eu": usuario_logado})

    if not dados:
        flash("Evento não encontrado.", "erro")
        return redirect(url_for("pages.eventos"))

    amigos_participantes = db.query("""
        MATCH (eu:User {username: $eu})-[:AMIGO_DE]-(amigo:User)-[r:PARTICIPA_DE]->(e:Event {id: $evento_id})
        WHERE NOT (eu)-[:BLOQUEOU]->(amigo)
          AND NOT (amigo)-[:BLOQUEOU]->(eu)
        RETURN amigo.username AS username,
               amigo.name AS name,
               r.status AS status
        ORDER BY amigo.name ASC
    """, {"evento_id": evento_id, "eu": usuario_logado})

    amigos_confirmados = [a for a in amigos_participantes if a["status"] == "confirmado"]
    amigos_interessados = [a for a in amigos_participantes if a["status"] == "interessado"]

    return render_template(
        "evento_detalhe.html",
        usuario=session["usuario"],
        evento=dados[0],
        amigos_confirmados=amigos_confirmados,
        amigos_interessados=amigos_interessados,
    )