import uuid
from flask import Blueprint, jsonify, request, session
from app.db import db
from app.routes.locais import vincular_localizacao

comunidades_bp = Blueprint("comunidades", __name__)


@comunidades_bp.route("/", methods=["POST"])
def criar_comunidade():
    dados = request.get_json(silent=True) or {}
    nome_usuario = (dados.get("nome_usuario") or "").strip()
    nome = (dados.get("nome") or "").strip()
    descricao = (dados.get("descricao") or "").strip()
    icone_url = (dados.get("icone_url") or "").strip()
    privada = bool(dados.get("privada", False))

    if not nome_usuario or not nome:
        return {"erro": "Nome de usuário e nome da comunidade são obrigatórios"}, 400

    comunidade_id = str(uuid.uuid4())

    # Cria a comunidade, registra quem criou e já adiciona o criador como admin
    resultado = db.query("""
        MATCH (u:User {username: $nome_usuario})
        CREATE (c:Community {
            id: $comunidade_id,
            nome: $nome,
            descricao: $descricao,
            icone_url: $icone_url,
            privada: $privada,
            data_criacao: datetime()
        })
        CREATE (u)-[:CRIOU_COMUNIDADE {data_hora: datetime()}]->(c)
        CREATE (u)-[:MEMBRO_DE {data_hora: datetime(), papel: "admin"}]->(c)
        RETURN c.id AS id,
               c.nome AS nome,
               c.descricao AS descricao,
               c.icone_url AS icone_url,
               c.privada AS privada,
               toString(c.data_criacao) AS data_criacao
    """, {
        "nome_usuario": nome_usuario,
        "comunidade_id": comunidade_id,
        "nome": nome,
        "descricao": descricao,
        "icone_url": icone_url,
        "privada": privada,
    })

    if not resultado:
        return {"erro": "Usuário não encontrado"}, 400

    vincular_localizacao("Community", comunidade_id, "TEM_SEDE_EM", dados.get("localizacao"))

    return resultado[0], 201


@comunidades_bp.route("/", methods=["GET"])
def listar_comunidades():
    busca = (request.args.get("busca") or "").strip()

    comunidades = db.query("""
        MATCH (c:Community)
        WHERE $busca = "" OR toLower(c.nome) CONTAINS toLower($busca)
        OPTIONAL MATCH (m:User)-[:MEMBRO_DE]->(c)
        OPTIONAL MATCH (p:Post)-[:NA_COMUNIDADE]->(c)
        RETURN c.id AS id,
               c.nome AS nome,
               c.descricao AS descricao,
               c.icone_url AS icone_url,
               c.privada AS privada,
               toString(c.data_criacao) AS data_criacao,
               count(DISTINCT m) AS total_membros,
               count(DISTINCT p) AS total_posts
        ORDER BY total_membros DESC, c.nome ASC
    """, {"busca": busca})

    return jsonify(comunidades)


@comunidades_bp.route("/<comunidade_id>/entrar", methods=["POST"])
def entrar_comunidade(comunidade_id):
    dados = request.get_json(silent=True) or {}
    nome_usuario = (dados.get("nome_usuario") or "").strip()

    if not nome_usuario:
        return {"erro": "Nome de usuário é obrigatório"}, 400

    resultado = db.query("""
        MATCH (u:User {username: $nome_usuario}), (c:Community {id: $comunidade_id})
        MERGE (u)-[r:MEMBRO_DE]->(c)
        ON CREATE SET r.data_hora = datetime(), r.papel = "membro"
        RETURN c.id AS comunidade_id, c.nome AS nome, r.papel AS papel
    """, {"nome_usuario": nome_usuario, "comunidade_id": comunidade_id})

    if not resultado:
        return {"erro": "Usuário ou comunidade não encontrados"}, 400

    return {"mensagem": f"Você entrou na comunidade {resultado[0]['nome']}", "dados": resultado[0]}


@comunidades_bp.route("/<comunidade_id>/sair", methods=["DELETE"])
def sair_comunidade(comunidade_id):
    dados = request.get_json(silent=True) or {}
    nome_usuario = (dados.get("nome_usuario") or "").strip()

    if not nome_usuario:
        return {"erro": "Nome de usuário é obrigatório"}, 400

    resultado = db.query("""
        MATCH (u:User {username: $nome_usuario})-[r:MEMBRO_DE]->(c:Community {id: $comunidade_id})
        OPTIONAL MATCH (outro:User)-[r_outro:MEMBRO_DE {papel: "admin"}]->(c)
        WHERE outro.username <> $nome_usuario
        WITH r, r.papel AS papel_atual, count(DISTINCT outro) AS outros_admins
        WHERE papel_atual <> "admin" OR outros_admins > 0
        DELETE r
        RETURN count(r) AS removidos
    """, {"nome_usuario": nome_usuario, "comunidade_id": comunidade_id})

    if resultado and resultado[0]["removidos"] > 0:
        return {"mensagem": "Você saiu da comunidade"}

    return {
        "erro": "Não é possível sair: você é o único administrador desta comunidade (ou não é membro)."
    }, 400


@comunidades_bp.route("/<comunidade_id>/posts", methods=["GET"])
def listar_posts_comunidade(comunidade_id):
    posts = db.query("""
        MATCH (u:User)-[:PUBLICOU]->(p:Post)-[:NA_COMUNIDADE]->(c:Community {id: $comunidade_id})
        OPTIONAL MATCH (p)-[:TEM_TOPICO]->(t:Topic)
        OPTIONAL MATCH (p)-[:TEM_HASHTAG]->(h:Hashtag)
        OPTIONAL MATCH (cm:Comment)-[:EM_POST]->(p)
        OPTIONAL MATCH (:User)-[cu:CURTIU]->(p)
        WITH u, p, t,
             collect(DISTINCT h.nome) AS hashtags,
             count(DISTINCT cm) AS total_comentarios,
             count(DISTINCT cu) AS total_curtidas
        RETURN p.id AS id,
               p.conteudo AS conteudo,
               toString(p.data_criacao) AS data_criacao,
               u.username AS autor,
               t.nome AS topico,
               hashtags,
               total_comentarios,
               total_curtidas
        ORDER BY data_criacao DESC
    """, {"comunidade_id": comunidade_id})

    return jsonify(posts)

@comunidades_bp.route("/<comunidade_id>", methods=["PUT"])
def editar_comunidade(comunidade_id):
    dados = request.get_json(silent=True) or {}
    username = (dados.get("nome_usuario") or session.get("usuario", {}).get("nome_usuario") or "").strip()
    nome = (dados.get("nome") or "").strip()
    descricao = (dados.get("descricao") or "").strip()
    icone_url = (dados.get("icone_url") or "").strip()
    privada = bool(dados.get("privada", False))
    loc = dados.get("localizacao") or {}

    if not username or not nome:
        return jsonify({"erro": "Usuário e nome da comunidade são obrigatórios."}), 400

    local_nome = (loc.get("nome") or "").strip()
    local_cidade = (loc.get("cidade") or "").strip()
    local_lat = loc.get("latitude")
    local_lon = loc.get("longitude")

    resultado = db.query("""
        MATCH (u:User {username: $username})-[:MEMBRO_DE {papel: "admin"}]->(c:Community {id: $comunidade_id})
        SET c.nome = $nome,
            c.descricao = $descricao,
            c.icone_url = CASE WHEN $icone_url <> "" THEN $icone_url ELSE null END,
            c.privada = $privada,
            c.editada_em = datetime()
        WITH c
        OPTIONAL MATCH (c)-[rl:TEM_SEDE_EM]->(:Location)
        DELETE rl
        WITH c
        FOREACH (_ IN CASE WHEN $local_nome <> "" THEN [1] ELSE [] END |
            MERGE (l:Location {nome: $local_nome, cidade: $local_cidade})
            ON CREATE SET l.id = randomUUID(),
                          l.latitude = $local_lat,
                          l.longitude = $local_lon
            ON MATCH SET l.latitude = coalesce($local_lat, l.latitude),
                         l.longitude = coalesce($local_lon, l.longitude)
            MERGE (c)-[:TEM_SEDE_EM]->(l)
        )
        RETURN c.id AS id
    """, {
        "username": username,
        "comunidade_id": comunidade_id,
        "nome": nome,
        "descricao": descricao,
        "icone_url": icone_url,
        "privada": privada,
        "local_nome": local_nome,
        "local_cidade": local_cidade,
        "local_lat": local_lat,
        "local_lon": local_lon,
    })

    if not resultado:
        return jsonify({"erro": "Comunidade não encontrada ou você não é administrador."}), 403

    return jsonify({"mensagem": "Comunidade atualizada com sucesso.", "id": comunidade_id}), 200


@comunidades_bp.route("/<comunidade_id>", methods=["DELETE"])
def excluir_comunidade(comunidade_id):
    dados = request.get_json(silent=True) or {}
    username = (dados.get("nome_usuario") or session.get("usuario", {}).get("nome_usuario") or "").strip()

    if not username:
        return jsonify({"erro": "Usuário não autenticado."}), 401

    resultado = db.query("""
        MATCH (u:User {username: $username})-[:MEMBRO_DE {papel: "admin"}]->(c:Community {id: $comunidade_id})
        OPTIONAL MATCH (p:Post)-[:NA_COMUNIDADE]->(c)
        OPTIONAL MATCH (cm:Comment)-[:EM_POST]->(p)
        DETACH DELETE cm, p, c
        RETURN count(*) AS removido
    """, {"username": username, "comunidade_id": comunidade_id})

    if not resultado or resultado[0]["removido"] == 0:
        return jsonify({"erro": "Comunidade não encontrada ou você não é administrador."}), 403

    return jsonify({"mensagem": "Comunidade excluída com sucesso."}), 200