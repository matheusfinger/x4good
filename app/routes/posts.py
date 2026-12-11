import uuid
from datetime import datetime
from flask import Blueprint, jsonify, request, session
from app.db import db
from app.routes.locais import vincular_localizacao

posts_bp = Blueprint("posts", __name__)


@posts_bp.route("/", methods=["GET"])
def listar_posts():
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
               p.visibilidade AS visibilidade,
               p.idioma AS idioma,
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
               p.topico_alvo AS topico_alvo,
               toString(p.expira_em) AS expira_em
        ORDER BY data_criacao DESC
    """)
    return jsonify(posts)


@posts_bp.route("/", methods=["POST"])
def criar_post():
    dados = request.get_json(silent=True) or {}
    nome_usuario = (dados.get("nome_usuario") or "").strip()
    conteudo = (dados.get("conteudo") or "").strip()
    visibilidade = (dados.get("visibilidade") or "publico").strip()
    idioma = (dados.get("idioma") or "pt").strip()

    # Campos opcionais de contexto, anexos e marcações
    hashtags_brutas = dados.get("hashtags") or []
    hashtags = list({tag.strip().lstrip("#").lower() for tag in hashtags_brutas if tag.strip()})
    topico = (dados.get("topico") or "").strip() or None
    comunidade_id = (dados.get("comunidade_id") or "").strip() or None
    midias = dados.get("midias") or []  # [{"url": "...", "tipo": "jpeg"}]
    marcados = list({u.strip() for u in (dados.get("marcados") or []) if u.strip()})

    # Campos opcionais caso seja um Anúncio (:Post:Advertisement)
    eh_anuncio = bool(dados.get("eh_anuncio", False))
    titulo_anuncio = (dados.get("titulo") or "").strip()
    url_destino = (dados.get("url_destino") or "").strip()
    topico_alvo = (dados.get("topico_alvo") or "").strip()
    expira_em_str = (dados.get("expira_em") or "").strip() or None

    if not nome_usuario or not conteudo:
        return {"erro": "Nome de usuário e conteúdo são obrigatórios"}, 400

    if eh_anuncio and expira_em_str:
        try:
            datetime.fromisoformat(expira_em_str)
        except ValueError:
            return {"erro": "expira_em deve estar no formato ISO 8601"}, 400

    post_id = str(uuid.uuid4())

    # 1. Cria o Post ligado ao User
    resultado = db.query("""
        MATCH (u:User {username: $nome_usuario})
        CREATE (p:Post {
            id: $post_id,
            conteudo: $conteudo,
            visibilidade: $visibilidade,
            idioma: $idioma,
            data_criacao: datetime()
        })
        CREATE (u)-[:PUBLICOU {data_hora: datetime()}]->(p)
        RETURN p.id AS id, p.conteudo AS conteudo, toString(p.data_criacao) AS data_criacao
    """, {
        "nome_usuario": nome_usuario,
        "post_id": post_id,
        "conteudo": conteudo,
        "visibilidade": visibilidade,
        "idioma": idioma,
    })

    if not resultado:
        return {"erro": "Usuário não encontrado"}, 400

    # 2. Se for anúncio, adiciona o rótulo duplo :Advertisement e os metadados de campanha
    if eh_anuncio:
        db.query("""
            MATCH (p:Post {id: $post_id})
            SET p:Advertisement,
                p.titulo = $titulo,
                p.url_destino = $url_destino,
                p.topico_alvo = $topico_alvo,
                p.expira_em = CASE WHEN $expira_em IS NOT NULL THEN datetime($expira_em) ELSE null END
        """, {
            "post_id": post_id,
            "titulo": titulo_anuncio,
            "url_destino": url_destino,
            "topico_alvo": topico_alvo,
            "expira_em": expira_em_str,
        })

    # 3. Associa Hashtags
    if hashtags:
        db.query("""
            MATCH (p:Post {id: $post_id})
            UNWIND $hashtags AS tag_nome
            MERGE (h:Hashtag {nome: tag_nome})
            ON CREATE SET h.data_criacao = datetime()
            MERGE (p)-[:TEM_HASHTAG {data_hora: datetime()}]->(h)
        """, {"post_id": post_id, "hashtags": hashtags})

    # 4. Associa Tópico
    if topico:
        db.query("""
            MATCH (p:Post {id: $post_id})
            MERGE (t:Topic {nome: $topico})
            ON CREATE SET t.id = $topico_id, t.descricao = "", t.data_criacao = datetime()
            MERGE (p)-[:TEM_TOPICO {data_hora: datetime()}]->(t)
        """, {"post_id": post_id, "topico": topico, "topico_id": str(uuid.uuid4())})

    # 5. Associa Comunidade
    if comunidade_id:
        db.query("""
            MATCH (p:Post {id: $post_id}), (c:Community {id: $comunidade_id})
            MERGE (p)-[:NA_COMUNIDADE {data_hora: datetime()}]->(c)
        """, {"post_id": post_id, "comunidade_id": comunidade_id})

    # 6. Marca usuários mencionados na criação do post
    if marcados:
        db.query("""
            MATCH (p:Post {id: $post_id})
            UNWIND $marcados AS alvo_username
            MATCH (alvo:User {username: alvo_username})
            MERGE (alvo)-[r:MARCADO_EM]->(p)
            ON CREATE SET r.data_hora = datetime(), r.marcado_por = $nome_usuario
        """, {"post_id": post_id, "marcados": marcados, "nome_usuario": nome_usuario})

    # 7. Cria e associa Mídias anexadas
    if midias:
        midias_preparadas = [
            {
                "id": str(uuid.uuid4()),
                "url": m["url"],
                "tipo": m.get("tipo", "jpeg"),
                "ordem": idx + 1,
            }
            for idx, m in enumerate(midias) if m.get("url")
        ]
        if midias_preparadas:
            db.query("""
                MATCH (p:Post {id: $post_id})
                UNWIND $midias AS item
                CREATE (m:Media {
                    id: item.id,
                    url: item.url,
                    tipo: item.tipo,
                    data_criacao: datetime()
                })
                CREATE (p)-[:TEM_MIDIA {ordem: item.ordem}]->(m)
            """, {"post_id": post_id, "midias": midias_preparadas})

    # 8. Associa Localização
    vincular_localizacao("Post", post_id, "EM_LOCAL", dados.get("localizacao"))

    return resultado[0], 201


@posts_bp.route("/<post_id>", methods=["DELETE"])
def deletar_post(post_id):
    dados = request.get_json(silent=True) or {}
    nome_usuario = (dados.get("nome_usuario") or "").strip()

    if not nome_usuario:
        return {"erro": "Nome de usuário é obrigatório para confirmar a autoria"}, 400

    # Garante que só o autor apague e remove também os comentários do post para não ficarem órfãos
    resultado = db.query("""
        MATCH (u:User {username: $nome_usuario})-[:PUBLICOU]->(p:Post {id: $post_id})
        OPTIONAL MATCH (cm:Comment)-[:EM_POST]->(p)
        DETACH DELETE cm, p
        RETURN count(p) AS removidos
    """, {"nome_usuario": nome_usuario, "post_id": post_id})

    if resultado and resultado[0]["removidos"] > 0:
        return {"mensagem": "Publicação removida com sucesso"}
    return {"erro": "Publicação não encontrada ou usuário não é o autor"}, 400

@posts_bp.route("/<post_id>", methods=["PUT"])
def editar_post(post_id):
    dados = request.get_json(silent=True) or {}
    username = (dados.get("nome_usuario") or session.get("usuario", {}).get("nome_usuario") or "").strip()
    conteudo = (dados.get("conteudo") or "").strip()
    visibilidade = (dados.get("visibilidade") or "publico").strip()
    topico = (dados.get("topico") or "").strip()
    hashtags_raw = dados.get("hashtags") or []

    if not username or not conteudo:
        return jsonify({"erro": "Usuário e conteúdo são obrigatórios."}), 400

    # Garante que apenas o autor edite e atualiza conteúdo, visibilidade, tópico e hashtags
    hashtags = sorted({h.strip().lstrip("#").lower() for h in hashtags_raw if h and h.strip()})

    resultado = db.query("""
        MATCH (u:User {username: $username})-[:PUBLICOU]->(p:Post {id: $post_id})
        SET p.conteudo = $conteudo,
            p.visibilidade = $visibilidade,
            p.editado_em = datetime()
        WITH p
        OPTIONAL MATCH (p)-[rt:TEM_TOPICO]->(:Topic)
        DELETE rt
        WITH p
        OPTIONAL MATCH (p)-[rh:TEM_HASHTAG]->(:Hashtag)
        DELETE rh
        WITH p
        FOREACH (_ IN CASE WHEN $topico <> "" THEN [1] ELSE [] END |
            MERGE (t:Topic {nome: $topico})
            ON CREATE SET t.id = randomUUID(), t.data_criacao = datetime()
            MERGE (p)-[:TEM_TOPICO]->(t)
        )
        FOREACH (tag IN $hashtags |
            MERGE (h:Hashtag {nome: tag})
            ON CREATE SET h.data_criacao = datetime()
            MERGE (p)-[:TEM_HASHTAG]->(h)
        )
        RETURN p.id AS id
    """, {
        "username": username,
        "post_id": post_id,
        "conteudo": conteudo,
        "visibilidade": visibilidade,
        "topico": topico,
        "hashtags": hashtags,
    })

    if not resultado:
        return jsonify({"erro": "Publicação não encontrada ou você não tem permissão para editá-la."}), 403

    return jsonify({"mensagem": "Publicação atualizada com sucesso.", "id": post_id}), 200


@posts_bp.route("/<post_id>", methods=["DELETE"])
def excluir_post(post_id):
    dados = request.get_json(silent=True) or {}
    username = (dados.get("nome_usuario") or session.get("usuario", {}).get("nome_usuario") or "").strip()

    if not username:
        return jsonify({"erro": "Usuário não autenticado."}), 401

    resultado = db.query("""
        MATCH (u:User {username: $username})-[:PUBLICOU]->(p:Post {id: $post_id})
        OPTIONAL MATCH (cm:Comment)-[:EM_POST]->(p)
        OPTIONAL MATCH (p)-[:TEM_MIDIA]->(m:Media)
        WHERE NOT EXISTS {
            MATCH (outro:Post)-[:TEM_MIDIA]->(m)
            WHERE outro <> p
        }
        DETACH DELETE cm, m, p
        RETURN count(*) AS removido
    """, {"username": username, "post_id": post_id})

    if not resultado or resultado[0]["removido"] == 0:
        return jsonify({"erro": "Publicação não encontrada ou você não tem permissão para excluí-la."}), 403

    return jsonify({"mensagem": "Publicação excluída com sucesso."}), 200