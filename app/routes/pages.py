from datetime import datetime
from functools import wraps
from flask import Blueprint, flash, redirect, render_template, request, session, url_for, jsonify
from app.db import db
from app.routes.recommendations import recomendar_amigos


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
    usuario_logado = session["usuario"]["nome_usuario"]
    posts, tem_mais = buscar_feed_paginado(usuario_logado, offset=0, limit=5)

    comunidades = db.query("""
        MATCH (eu:User {username: $eu})-[:MEMBRO_DE]->(c:Community)
        RETURN c.id AS id,
               c.nome AS nome,
               c.descricao AS descricao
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

    sugestoes_amigos = recomendar_amigos(usuario_logado).get("recomendacoes", [])

    return render_template(
        "dashboard.html",
        usuario=session["usuario"],
        posts=posts,
        tem_mais=tem_mais,
        comunidades=comunidades,
        eventos=eventos,
        sugestoes_amigos=sugestoes_amigos
    )


@pages_bp.route("/dashboard/mais-posts", methods=["GET"])
@login_obrigatorio
def mais_posts():
    usuario_logado = session["usuario"]["nome_usuario"]
    offset = max(0, request.args.get("offset", default=0, type=int))
    limit = 5

    posts, tem_mais = buscar_feed_paginado(usuario_logado, offset=offset, limit=limit)

    return jsonify({
        "posts": posts,
        "tem_mais": tem_mais,
        "proximo_offset": offset + limit,
    })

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
    usuario_logado = session["usuario"]["nome_usuario"]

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
        MATCH (eu:User {username: $eu})
        MATCH (perfil_u:User {username: $username})
        CALL {
            WITH eu, perfil_u
            MATCH (perfil_u)-[:PUBLICOU]->(p:Post)
            WHERE (p.visibilidade <> "privado" OR perfil_u.username = $eu)
            RETURN p, perfil_u AS autor, null AS compartilhado_por, p.data_criacao AS data_ordenacao
            UNION
            WITH eu, perfil_u
            MATCH (perfil_u)-[comp:COMPARTILHOU]->(p:Post)<-[:PUBLICOU]-(autor:User)
            WHERE coalesce(p.visibilidade, "publico") = "publico"
              AND NOT (eu)-[:BLOQUEOU]->(autor)
              AND NOT (autor)-[:BLOQUEOU]->(eu)
            RETURN p, autor, perfil_u.username AS compartilhado_por, comp.data_hora AS data_ordenacao
        }
        WITH eu, p, autor, compartilhado_por, data_ordenacao
        ORDER BY data_ordenacao DESC
        WITH eu, p, autor,
             head([x IN collect(compartilhado_por) WHERE x IS NOT NULL]) AS compartilhado_por,
             max(data_ordenacao) AS data_ordenacao
        OPTIONAL MATCH (p)-[:NA_COMUNIDADE]->(c:Community)
        OPTIONAL MATCH (p)-[:TEM_TOPICO]->(t:Topic)
        OPTIONAL MATCH (p)-[:TEM_HASHTAG]->(h:Hashtag)
        OPTIONAL MATCH (p)-[rm:TEM_MIDIA]->(m:Media)
        OPTIONAL MATCH (p)-[:EM_LOCAL]->(loc:Location)
        OPTIONAL MATCH (marc:User)-[:MARCADO_EM]->(p)
        OPTIONAL MATCH (cm:Comment)-[:EM_POST]->(p)
        OPTIONAL MATCH (:User)-[cu:CURTIU]->(p)
        OPTIONAL MATCH (:User)-[comp_all:COMPARTILHOU]->(p)
        WITH eu, autor, p, c, t, loc, compartilhado_por, data_ordenacao,
             collect(DISTINCT h.nome) AS hashtags,
             collect(DISTINCT marc.username) AS marcados,
             collect(DISTINCT {id: m.id, url: m.url, tipo: m.tipo, ordem: rm.ordem}) AS midias,
             count(DISTINCT cm) AS total_comentarios,
             count(DISTINCT cu) AS total_curtidas,
             count(DISTINCT comp_all) AS total_compartilhamentos
        RETURN p.id AS id,
               p.conteudo AS conteudo,
               toString(p.data_criacao) AS data_criacao,
               autor.username AS autor,
               compartilhado_por,
               c.nome AS comunidade,
               t.nome AS topico,
               loc.nome AS local_nome,
               loc.cidade AS local_cidade,
               loc.latitude AS local_lat,
               loc.longitude AS local_lon,
               hashtags,
               marcados,
               [m IN midias WHERE m.id IS NOT NULL] AS midias,
               total_comentarios,
               total_curtidas,
               total_compartilhamentos,
               EXISTS((eu)-[:COMPARTILHOU]->(p)) AS eu_compartilhei,
               "Advertisement" IN labels(p) AS eh_anuncio,
               p.titulo AS titulo_anuncio,
               p.url_destino AS url_destino
        ORDER BY data_ordenacao DESC
    """, {"username": username, "eu": usuario_logado})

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

def buscar_minhas_comunidades_paginadas(usuario_logado, offset=0, limit=5):
    comunidades = db.query("""
        MATCH (eu:User {username: $eu})-[m_eu:MEMBRO_DE]->(c:Community)
        OPTIONAL MATCH (m:User)-[:MEMBRO_DE]->(c)
        OPTIONAL MATCH (c)-[:TEM_SEDE_EM]->(loc:Location)
        WITH c, loc, m_eu.papel AS meu_papel, count(DISTINCT m) AS total_membros
        RETURN c.id AS id,
               c.nome AS nome,
               c.descricao AS descricao,
               coalesce(c.privada, false) AS privada,
               meu_papel,
               total_membros,
               loc.nome AS local_nome,
               loc.cidade AS local_cidade
        ORDER BY c.nome ASC
        SKIP $offset
        LIMIT $limit_mais_um
    """, {"eu": usuario_logado, "offset": offset, "limit_mais_um": limit + 1})

    tem_mais = len(comunidades) > limit
    return comunidades[:limit], tem_mais


def buscar_comunidades_recomendadas_paginadas(usuario_logado, offset=0, limit=5):
    recomendadas = db.query("""
        MATCH (eu:User {username: $eu})-[:SEGUE]->(amigo:User)-[:MEMBRO_DE]->(c:Community)
        WHERE NOT (eu)-[:MEMBRO_DE]->(c)
          AND coalesce(c.privada, false) = false
        WITH c, count(DISTINCT amigo) AS seguidos_membros
        OPTIONAL MATCH (m:User)-[:MEMBRO_DE]->(c)
        OPTIONAL MATCH (c)-[:TEM_SEDE_EM]->(loc:Location)
        WITH c, loc, seguidos_membros, count(DISTINCT m) AS total_membros
        RETURN c.id AS id,
               c.nome AS nome,
               c.descricao AS descricao,
               seguidos_membros,
               total_membros,
               loc.nome AS local_nome,
               loc.cidade AS local_cidade
        ORDER BY seguidos_membros DESC, total_membros DESC, c.nome ASC
        SKIP $offset
        LIMIT $limit_mais_um
    """, {"eu": usuario_logado, "offset": offset, "limit_mais_um": limit + 1})

    tem_mais = len(recomendadas) > limit
    return recomendadas[:limit], tem_mais


@pages_bp.route("/comunidades", methods=["GET"])
@login_obrigatorio
def comunidades():
    usuario_logado = session["usuario"]["nome_usuario"]
    minhas, tem_mais_minhas = buscar_minhas_comunidades_paginadas(usuario_logado, offset=0, limit=5)
    recomendadas, tem_mais_recomendadas = buscar_comunidades_recomendadas_paginadas(usuario_logado, offset=0, limit=5)

    return render_template(
        "comunidades.html",
        usuario=session["usuario"],
        minhas_comunidades=minhas,
        tem_mais_minhas=tem_mais_minhas,
        comunidades_recomendadas=recomendadas,
        tem_mais_recomendadas=tem_mais_recomendadas,
    )

@pages_bp.route("/comunidades/nova", methods=["GET"])
@login_obrigatorio
def nova_comunidade():
    return render_template(
        "criar_comunidade.html",
        usuario=session["usuario"],
    )

@pages_bp.route("/comunidades/mais-minhas", methods=["GET"])
@login_obrigatorio
def mais_minhas_comunidades():
    usuario_logado = session["usuario"]["nome_usuario"]
    offset = max(0, request.args.get("offset", default=0, type=int))
    limit = 5

    lista, tem_mais = buscar_minhas_comunidades_paginadas(usuario_logado, offset=offset, limit=limit)
    return jsonify({
        "comunidades": lista,
        "tem_mais": tem_mais,
        "proximo_offset": offset + limit,
    })


@pages_bp.route("/comunidades/mais-recomendadas", methods=["GET"])
@login_obrigatorio
def mais_comunidades_recomendadas():
    usuario_logado = session["usuario"]["nome_usuario"]
    offset = max(0, request.args.get("offset", default=0, type=int))
    limit = 5

    lista, tem_mais = buscar_comunidades_recomendadas_paginadas(usuario_logado, offset=offset, limit=limit)
    return jsonify({
        "comunidades": lista,
        "tem_mais": tem_mais,
        "proximo_offset": offset + limit,
    })

def buscar_meus_eventos_paginados(usuario_logado, offset=0, limit=5):
    eventos = db.query("""
        MATCH (eu:User {username: $eu})-[:CRIOU_EVENTO|PARTICIPA_DE]->(e:Event)
        WHERE e.data_evento >= datetime()
        WITH DISTINCT eu, e
        OPTIONAL MATCH (eu)-[p:PARTICIPA_DE]->(e)
        OPTIONAL MATCH (e)-[:NA_COMUNIDADE]->(c:Community)
        OPTIONAL MATCH (e)-[:OCORRE_EM]->(loc:Location)
        OPTIONAL MATCH (part:User)-[:PARTICIPA_DE {status: "confirmado"}]->(e)
        WITH e, c, loc, p.status AS meu_status,
             exists((eu)-[:CRIOU_EVENTO]->(e)) AS sou_organizador,
             count(DISTINCT part) AS total_confirmados
        RETURN e.id AS id,
               e.nome AS nome,
               e.descricao AS descricao,
               toString(e.data_evento) AS data_evento,
               e.link_transmissao AS link_transmissao,
               meu_status,
               sou_organizador,
               total_confirmados,
               c.nome AS comunidade_nome,
               loc.nome AS local_nome,
               loc.cidade AS local_cidade
        ORDER BY e.data_evento ASC
        SKIP $offset
        LIMIT $limit_mais_um
    """, {"eu": usuario_logado, "offset": offset, "limit_mais_um": limit + 1})

    tem_mais = len(eventos) > limit
    return eventos[:limit], tem_mais


def buscar_eventos_recomendados_paginados(usuario_logado, offset=0, limit=5):
    recomendados = db.query("""
        MATCH (eu:User {username: $eu})
        MATCH (e:Event)
        WHERE e.data_evento >= datetime()
          AND NOT (eu)-[:PARTICIPA_DE]->(e)
          AND NOT (eu)-[:CRIOU_EVENTO]->(e)
        OPTIONAL MATCH (eu)-[:SEGUE]->(amigo:User)-[p:PARTICIPA_DE]->(e)
        WHERE p.status IN ["confirmado", "interessado"]
        OPTIONAL MATCH (eu)-[:MEMBRO_DE]->(c_minha:Community)<-[:NA_COMUNIDADE]-(e)
        WITH e,
             count(DISTINCT amigo) AS amigos_interessados,
             count(DISTINCT c_minha) AS da_minha_comunidade
        WHERE amigos_interessados > 0 OR da_minha_comunidade > 0
        OPTIONAL MATCH (e)-[:NA_COMUNIDADE]->(c:Community)
        OPTIONAL MATCH (e)-[:OCORRE_EM]->(loc:Location)
        OPTIONAL MATCH (part:User)-[:PARTICIPA_DE {status: "confirmado"}]->(e)
        WITH e, c, loc, amigos_interessados, da_minha_comunidade,
             count(DISTINCT part) AS total_confirmados
        RETURN e.id AS id,
               e.nome AS nome,
               e.descricao AS descricao,
               toString(e.data_evento) AS data_evento,
               e.link_transmissao AS link_transmissao,
               amigos_interessados,
               da_minha_comunidade,
               total_confirmados,
               c.nome AS comunidade_nome,
               loc.nome AS local_nome,
               loc.cidade AS local_cidade
        ORDER BY amigos_interessados DESC, da_minha_comunidade DESC, e.data_evento ASC
        SKIP $offset
        LIMIT $limit_mais_um
    """, {"eu": usuario_logado, "offset": offset, "limit_mais_um": limit + 1})

    tem_mais = len(recomendados) > limit
    return recomendados[:limit], tem_mais


@pages_bp.route("/eventos", methods=["GET"])
@login_obrigatorio
def eventos():
    usuario_logado = session["usuario"]["nome_usuario"]
    meus, tem_mais_meus = buscar_meus_eventos_paginados(usuario_logado, offset=0, limit=5)
    recomendados, tem_mais_recomendados = buscar_eventos_recomendados_paginados(usuario_logado, offset=0, limit=5)

    return render_template(
        "eventos.html",
        usuario=session["usuario"],
        meus_eventos=meus,
        tem_mais_meus=tem_mais_meus,
        eventos_recomendados=recomendados,
        tem_mais_recomendados=tem_mais_recomendados,
    )

@pages_bp.route("/eventos/novo", methods=["GET"])
@login_obrigatorio
def novo_evento():
    comunidades = db.query("""
        MATCH (c:Community)
        RETURN c.id AS id, c.nome AS nome
        ORDER BY c.nome ASC
    """)
    return render_template(
        "criar_evento.html",
        usuario=session["usuario"],
        comunidades=comunidades,
    )

@pages_bp.route("/eventos/mais-meus", methods=["GET"])
@login_obrigatorio
def mais_meus_eventos():
    usuario_logado = session["usuario"]["nome_usuario"]
    offset = max(0, request.args.get("offset", default=0, type=int))
    limit = 5

    lista, tem_mais = buscar_meus_eventos_paginados(usuario_logado, offset=offset, limit=limit)
    return jsonify({
        "eventos": lista,
        "tem_mais": tem_mais,
        "proximo_offset": offset + limit,
    })


@pages_bp.route("/eventos/mais-recomendados", methods=["GET"])
@login_obrigatorio
def mais_eventos_recomendados():
    usuario_logado = session["usuario"]["nome_usuario"]
    offset = max(0, request.args.get("offset", default=0, type=int))
    limit = 5

    lista, tem_mais = buscar_eventos_recomendados_paginados(usuario_logado, offset=offset, limit=limit)
    return jsonify({
        "eventos": lista,
        "tem_mais": tem_mais,
        "proximo_offset": offset + limit,
    })

@pages_bp.route("/buscar", methods=["GET"])
@login_obrigatorio
def buscar():
    tipo = (request.args.get("tipo") or "usuarios").strip()
    if tipo not in ("usuarios", "comunidades", "eventos"):
        tipo = "usuarios"

    q = (request.args.get("q") or "").strip()
    usuario_logado = session["usuario"]["nome_usuario"]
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
    usuario_logado = session["usuario"]["nome_usuario"]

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
               loc.longitude AS local_lon,
               EXISTS((eu)-[:MEMBRO_DE {papel: "admin"}]->(c)) AS sou_admin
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
            OPTIONAL MATCH (p)-[:EM_LOCAL]->(loc:Location)
            WITH eu, u, p, t, loc,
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
                   loc.nome AS local_nome, loc.cidade AS local_cidade, loc.latitude AS local_lat, loc.longitude AS local_lon,
                   EXISTS((eu)-[:COMPARTILHOU]->(p)) AS eu_compartilhei,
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
    usuario_logado = session["usuario"]["nome_usuario"]

    dados = db.query("""
        MATCH (criador:User)-[:CRIOU_EVENTO]->(e:Event {id: $evento_id})
        OPTIONAL MATCH (e)-[:NA_COMUNIDADE|DA_COMUNIDADE]->(c:Community)
        OPTIONAL MATCH (eu:User {username: $eu})-[meu_r:PARTICIPA_DE]->(e)
        OPTIONAL MATCH (conf:User)-[:PARTICIPA_DE {status: "confirmado"}]->(e)
        OPTIONAL MATCH (inter:User)-[:PARTICIPA_DE {status: "interessado"}]->(e)
        OPTIONAL MATCH (e)-[:OCORRE_EM]->(loc:Location)
        RETURN e.id AS id,
               e.nome AS nome,
               e.descricao AS descricao,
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

@pages_bp.route("/eventos/<evento_id>/editar", methods=["GET"])
@login_obrigatorio
def pagina_editar_evento(evento_id):
    usuario_logado = session["usuario"]["nome_usuario"]
    dados = db.query("""
        MATCH (u:User {username: $username})-[:CRIOU_EVENTO]->(e:Event {id: $evento_id})
        OPTIONAL MATCH (e)-[:NA_COMUNIDADE|DA_COMUNIDADE]->(c:Community)
        OPTIONAL MATCH (e)-[:OCORRE_EM]->(loc:Location)
        RETURN e.id AS id,
               e.nome AS nome,
               e.descricao AS descricao,
               toString(e.data_evento) AS data_evento,
               e.link_transmissao AS link_transmissao,
               e.link_calendario AS link_calendario,
               e.imagem_url AS imagem_url,
               c.id AS comunidade_id,
               loc.nome AS local_nome,
               loc.cidade AS local_cidade,
               loc.latitude AS local_lat,
               loc.longitude AS local_lon
    """, {"username": usuario_logado, "evento_id": evento_id})

    if not dados:
        flash("Evento não encontrado ou você não tem permissão para editá-lo.", "erro")
        return redirect(url_for("pages.eventos"))

    evento = dados[0]
    if evento.get("data_evento"):
        evento["data_evento_input"] = str(evento["data_evento"])[:16]
    else:
        evento["data_evento_input"] = ""

    comunidades = db.query("""
        MATCH (c:Community)
        RETURN c.id AS id, c.nome AS nome
        ORDER BY c.nome ASC
    """)

    return render_template(
        "editar_evento.html",
        usuario=session["usuario"],
        evento=evento,
        comunidades=comunidades,
    )

def buscar_feed_paginado(usuario_logado, offset=0, limit=5):
    # 1. Busca limit + 1 posts orgânicos (para saber se existe próxima página)
    posts_organicos = db.query("""
        MATCH (eu:User {username: $eu})
        CALL {
            WITH eu
            MATCH (autor:User)-[:PUBLICOU]->(p:Post)
            WHERE NOT "Advertisement" IN labels(p)
              AND NOT (eu)-[:SILENCIOU]->(autor)
              AND NOT (eu)-[:BLOQUEOU]->(autor)
              AND NOT (autor)-[:BLOQUEOU]->(eu)
              AND (p.visibilidade <> "privado" OR autor.username = $eu)
            OPTIONAL MATCH (p)-[:NA_COMUNIDADE]->(c:Community)
            WITH eu, autor, p, c
            WHERE (c IS NOT NULL AND (eu)-[:MEMBRO_DE]->(c))
               OR (c IS NULL AND (autor.username = $eu OR (eu)-[:AMIGO_DE]-(autor)))
            RETURN p, autor, null AS compartilhado_por, p.data_criacao AS data_ordenacao
            UNION
            WITH eu
            MATCH (sharer:User)-[comp:COMPARTILHOU]->(p:Post)<-[:PUBLICOU]-(autor:User)
            WHERE NOT "Advertisement" IN labels(p)
              AND (sharer.username = $eu OR (eu)-[:AMIGO_DE]-(sharer))
              AND NOT (eu)-[:SILENCIOU]->(sharer)
              AND NOT (eu)-[:BLOQUEOU]->(sharer)
              AND NOT (sharer)-[:BLOQUEOU]->(eu)
              AND NOT (eu)-[:SILENCIOU]->(autor)
              AND NOT (eu)-[:BLOQUEOU]->(autor)
              AND NOT (autor)-[:BLOQUEOU]->(eu)
              AND coalesce(p.visibilidade, "publico") = "publico"
            OPTIONAL MATCH (p)-[:NA_COMUNIDADE]->(c:Community)
            WITH eu, autor, p, c, sharer, comp
            WHERE c IS NULL OR coalesce(c.privada, false) = false OR (eu)-[:MEMBRO_DE]->(c)
            RETURN p, autor, sharer.username AS compartilhado_por, comp.data_hora AS data_ordenacao
        }
        WITH eu, p, autor, compartilhado_por, data_ordenacao
        ORDER BY data_ordenacao DESC
        WITH eu, p, autor,
             head([x IN collect(compartilhado_por) WHERE x IS NOT NULL]) AS compartilhado_por,
             max(data_ordenacao) AS data_ordenacao
        OPTIONAL MATCH (p)-[:NA_COMUNIDADE]->(c:Community)
        OPTIONAL MATCH (p)-[:TEM_TOPICO]->(t:Topic)
        OPTIONAL MATCH (p)-[:TEM_HASHTAG]->(h:Hashtag)
        OPTIONAL MATCH (p)-[rm:TEM_MIDIA]->(m:Media)
        OPTIONAL MATCH (p)-[:EM_LOCAL]->(loc:Location)
        OPTIONAL MATCH (marc:User)-[:MARCADO_EM]->(p)
        OPTIONAL MATCH (cm:Comment)-[:EM_POST]->(p)
        OPTIONAL MATCH (:User)-[cu:CURTIU]->(p)
        OPTIONAL MATCH (:User)-[comp_all:COMPARTILHOU]->(p)
        WITH eu, autor, p, c, t, loc, compartilhado_por, data_ordenacao,
             collect(DISTINCT h.nome) AS hashtags,
             collect(DISTINCT marc.username) AS marcados,
             collect(DISTINCT {id: m.id, url: m.url, tipo: m.tipo, ordem: rm.ordem}) AS midias,
             count(DISTINCT cm) AS total_comentarios,
             count(DISTINCT cu) AS total_curtidas,
             count(DISTINCT comp_all) AS total_compartilhamentos
        RETURN p.id AS id,
               p.conteudo AS conteudo,
               toString(p.data_criacao) AS data_criacao,
               autor.username AS autor,
               compartilhado_por,
               c.nome AS comunidade,
               t.nome AS topico,
               loc.nome AS local_nome,
               loc.cidade AS local_cidade,
               loc.latitude AS local_lat,
               loc.longitude AS local_lon,
               hashtags,
               marcados,
               [m IN midias WHERE m.id IS NOT NULL] AS midias,
               total_comentarios,
               total_curtidas,
               total_compartilhamentos,
               EXISTS((eu)-[:COMPARTILHOU]->(p)) AS eu_compartilhei,
               false AS eh_anuncio,
               null AS titulo_anuncio,
               null AS url_destino
        ORDER BY data_ordenacao DESC
        SKIP $offset
        LIMIT $limit_mais_um
    """, {"eu": usuario_logado, "offset": offset, "limit_mais_um": limit + 1})
    
    tem_mais = len(posts_organicos) > limit
    posts_pagina = posts_organicos[:limit]

    if not posts_pagina:
        return [], False

    # 2. Busca anúncios ativos, priorizando tópicos com os quais o usuário já interagiu
    anuncios = db.query("""
        MATCH (eu:User {username: $eu})
        MATCH (u:User)-[:PUBLICOU]->(ad:Post:Advertisement)
        WHERE (ad.expira_em IS NULL OR ad.expira_em >= datetime())
          AND NOT (eu)-[:SILENCIOU]->(u)
          AND NOT (eu)-[:BLOQUEOU]->(u)
          AND NOT (u)-[:BLOQUEOU]->(eu)
        OPTIONAL MATCH (eu)-[:CURTIU|PUBLICOU|VISUALIZOU]->(:Post)-[:TEM_TOPICO]->(t_int:Topic)
        WITH eu, u, ad, collect(DISTINCT toLower(t_int.nome)) AS meus_topicos
        WITH eu, u, ad,
             CASE
               WHEN ad.topico_alvo IS NOT NULL AND toLower(ad.topico_alvo) IN meus_topicos THEN 1
               ELSE 0
             END AS relevancia
        OPTIONAL MATCH (ad)-[:NA_COMUNIDADE]->(c:Community)
        OPTIONAL MATCH (ad)-[:TEM_TOPICO]->(t:Topic)
        OPTIONAL MATCH (ad)-[:TEM_HASHTAG]->(h:Hashtag)
        OPTIONAL MATCH (ad)-[rm:TEM_MIDIA]->(m:Media)
        OPTIONAL MATCH (ad)-[:EM_LOCAL]->(loc:Location)
        OPTIONAL MATCH (marc:User)-[:MARCADO_EM]->(ad)
        OPTIONAL MATCH (cm:Comment)-[:EM_POST]->(ad)
        OPTIONAL MATCH (:User)-[cu:CURTIU]->(ad)
        OPTIONAL MATCH (:User)-[comp:COMPARTILHOU]->(ad)
        WITH eu, u, ad, c, t, loc, relevancia,
             collect(DISTINCT h.nome) AS hashtags,
             collect(DISTINCT marc.username) AS marcados,
             collect(DISTINCT {id: m.id, url: m.url, tipo: m.tipo, ordem: rm.ordem}) AS midias,
             count(DISTINCT cm) AS total_comentarios,
             count(DISTINCT cu) AS total_curtidas,
             count(DISTINCT comp) AS total_compartilhamentos
        RETURN ad.id AS id,
               ad.conteudo AS conteudo,
               toString(ad.data_criacao) AS data_criacao,
               u.username AS autor,
               null AS compartilhado_por,
               c.nome AS comunidade,
               t.nome AS topico,
               loc.nome AS local_nome,
               loc.cidade AS local_cidade,
               loc.latitude AS local_lat,
               loc.longitude AS local_lon,
               EXISTS((eu)-[:COMPARTILHOU]->(ad)) AS eu_compartilhei,
               hashtags,
               marcados,
               [m IN midias WHERE m.id IS NOT NULL] AS midias,
               total_comentarios,
               total_curtidas,
               total_compartilhamentos,
               true AS eh_anuncio,
               ad.titulo AS titulo_anuncio,
               ad.url_destino AS url_destino
        ORDER BY relevancia DESC, data_criacao DESC
        LIMIT 10
    """, {"eu": usuario_logado})

    # 3. Intercala 1 anúncio a cada 3 posts orgânicos (considerando a posição global)
    feed_final = []
    for idx, post in enumerate(posts_pagina):
        feed_final.append(post)
        posicao_global = offset + idx + 1
        if posicao_global % 3 == 0 and anuncios:
            indice_anuncio = ((posicao_global // 3) - 1) % len(anuncios)
            feed_final.append(anuncios[indice_anuncio])

    return feed_final, tem_mais

@pages_bp.route("/perfil/editar", methods=["GET"])
@login_obrigatorio
def editar_perfil():
    usuario_logado = session["usuario"]["nome_usuario"]
    dados = db.query("""
        MATCH (u:User {username: $username})
        RETURN u.id AS id,
               u.username AS username,
               u.name AS name,
               u.bio AS bio
    """, {"username": usuario_logado})

    if not dados:
        flash("Usuário não encontrado.", "erro")
        return redirect(url_for("pages.dashboard"))

    return render_template(
        "alterar_perfil.html",
        usuario=session["usuario"],
        perfil=dados[0],
    )

@pages_bp.route("/posts/<post_id>/editar", methods=["GET"])
@login_obrigatorio
def pagina_editar_post(post_id):
    usuario_logado = session["usuario"]["nome_usuario"]
    dados = db.query("""
        MATCH (u:User {username: $username})-[:PUBLICOU]->(p:Post {id: $post_id})
        OPTIONAL MATCH (p)-[:TEM_TOPICO]->(t:Topic)
        OPTIONAL MATCH (p)-[:TEM_HASHTAG]->(h:Hashtag)
        RETURN p.id AS id,
               p.conteudo AS conteudo,
               coalesce(p.visibilidade, "publico") AS visibilidade,
               t.nome AS topico,
               collect(DISTINCT h.nome) AS hashtags
    """, {"username": usuario_logado, "post_id": post_id})

    if not dados:
        flash("Publicação não encontrada ou sem permissão para editar.", "erro")
        return redirect(url_for("pages.dashboard"))

    return render_template(
        "editar_post.html",
        usuario=session["usuario"],
        post=dados[0],
    )

@pages_bp.route("/comunidades/<comunidade_id>/editar", methods=["GET"])
@login_obrigatorio
def pagina_editar_comunidade(comunidade_id):
    usuario_logado = session["usuario"]["nome_usuario"]
    dados = db.query("""
        MATCH (u:User {username: $username})-[:MEMBRO_DE {papel: "admin"}]->(c:Community {id: $comunidade_id})
        OPTIONAL MATCH (c)-[:TEM_SEDE_EM]->(loc:Location)
        RETURN c.id AS id,
               c.nome AS nome,
               c.descricao AS descricao,
               c.icone_url AS icone_url,
               coalesce(c.privada, false) AS privada,
               loc.nome AS local_nome,
               loc.cidade AS local_cidade,
               loc.latitude AS local_lat,
               loc.longitude AS local_lon
    """, {"username": usuario_logado, "comunidade_id": comunidade_id})

    if not dados:
        flash("Comunidade não encontrada ou você não tem permissão para editá-la.", "erro")
        return redirect(url_for("pages.comunidades"))

    return render_template(
        "editar_comunidade.html",
        usuario=session["usuario"],
        comunidade=dados[0],
    )