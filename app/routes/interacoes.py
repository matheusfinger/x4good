import uuid
from flask import Blueprint, jsonify, request, session
from app.db import db

interacoes_bp = Blueprint("interacoes", __name__)


# --- 1. COMENTÁRIOS ---

@interacoes_bp.route("/<post_id>/comentarios", methods=["GET"])
def listar_comentarios(post_id):
    comentarios = db.query("""
        MATCH (u:User)-[r:COMENTOU]->(cm:Comment)-[:EM_POST]->(p:Post {id: $post_id})
        RETURN cm.id AS id,
               cm.conteudo AS conteudo,
               toString(cm.data_criacao) AS data_criacao,
               u.username AS autor
        ORDER BY cm.data_criacao ASC
    """, {"post_id": post_id})
    return jsonify(comentarios)


@interacoes_bp.route("/<post_id>/comentarios", methods=["POST"])
def comentar_post(post_id):
    dados = request.get_json(silent=True) or {}
    nome_usuario = (dados.get("nome_usuario") or "").strip()
    conteudo = (dados.get("conteudo") or "").strip()

    if not nome_usuario or not conteudo:
        return {"erro": "Nome de usuário e conteúdo do comentário são obrigatórios"}, 400

    resultado = db.query("""
        MATCH (u:User {username: $nome_usuario}), (p:Post {id: $post_id})
        CREATE (cm:Comment {
            id: $comment_id,
            conteudo: $conteudo,
            data_criacao: datetime()
        })
        CREATE (u)-[:COMENTOU {data_hora: datetime()}]->(cm)-[:EM_POST]->(p)
        RETURN cm.id AS id,
               cm.conteudo AS conteudo,
               toString(cm.data_criacao) AS data_criacao,
               u.username AS autor
    """, {
        "nome_usuario": nome_usuario,
        "post_id": post_id,
        "comment_id": str(uuid.uuid4()),
        "conteudo": conteudo,
    })

    if not resultado:
        return {"erro": "Usuário ou publicação não encontrados"}, 400

    return resultado[0], 201


# --- 2. CURTIDAS ---

@interacoes_bp.route("/<post_id>/curtir", methods=["POST"])
def curtir_post(post_id):
    dados = request.get_json(silent=True) or {}
    nome_usuario = (dados.get("nome_usuario") or "").strip()
    reacao = (dados.get("reacao") or "curtir").strip()

    if not nome_usuario:
        return {"erro": "Nome de usuário é obrigatório"}, 400

    resultado = db.query("""
        MATCH (u:User {username: $nome_usuario}), (p:Post {id: $post_id})
        MERGE (u)-[r:CURTIU]->(p)
        ON CREATE SET r.data_hora = datetime(), r.reacao = $reacao
        ON MATCH SET r.reacao = $reacao
        RETURN p.id AS post_id, r.reacao AS reacao
    """, {"nome_usuario": nome_usuario, "post_id": post_id, "reacao": reacao})

    if not resultado:
        return {"erro": "Usuário ou publicação não encontrados"}, 400

    return {"mensagem": "Publicação curtida", "reacao": resultado[0]["reacao"]}


@interacoes_bp.route("/<post_id>/curtir", methods=["DELETE"])
def descurtir_post(post_id):
    dados = request.get_json(silent=True) or {}
    nome_usuario = (dados.get("nome_usuario") or "").strip()

    if not nome_usuario:
        return {"erro": "Nome de usuário é obrigatório"}, 400

    resultado = db.query("""
        MATCH (u:User {username: $nome_usuario})-[r:CURTIU]->(p:Post {id: $post_id})
        DELETE r
        RETURN count(r) AS removidos
    """, {"nome_usuario": nome_usuario, "post_id": post_id})

    if resultado and resultado[0]["removidos"] > 0:
        return {"mensagem": "Curtida removida"}
    return {"erro": "Curtida não encontrada"}, 400


# --- 3. COMPARTILHAMENTOS ---

@interacoes_bp.route("/<post_id>/compartilhar", methods=["POST"])
def compartilhar_post(post_id):
    dados = request.get_json(silent=True) or {}
    nome_usuario = (dados.get("nome_usuario") or "").strip()
    comentario_adicional = (dados.get("comentario_adicional") or "").strip()

    if not nome_usuario:
        return {"erro": "Nome de usuário é obrigatório"}, 400

    resultado = db.query("""
        MATCH (u:User {username: $nome_usuario}), (p:Post {id: $post_id})
        MERGE (u)-[r:COMPARTILHOU]->(p)
        ON CREATE SET r.data_hora = datetime(),
                      r.comentario_adicional = $comentario_adicional
        RETURN p.id AS post_id, toString(r.data_hora) AS data_hora
    """, {
        "nome_usuario": nome_usuario,
        "post_id": post_id,
        "comentario_adicional": comentario_adicional,
    })

    if not resultado:
        return {"erro": "Usuário ou publicação não encontrados"}, 400

    return {"mensagem": "Publicação compartilhada", "detalhes": resultado[0]}, 201


@interacoes_bp.route("/<post_id>/compartilhar", methods=["DELETE"])
def descompartilhar_post(post_id):
    dados = request.get_json(silent=True) or {}
    nome_usuario = (dados.get("nome_usuario") or "").strip()

    if not nome_usuario:
        return {"erro": "Nome de usuário é obrigatório"}, 400

    resultado = db.query("""
        MATCH (u:User {username: $nome_usuario})-[r:COMPARTILHOU]->(p:Post {id: $post_id})
        DELETE r
        RETURN count(r) AS removidos
    """, {"nome_usuario": nome_usuario, "post_id": post_id})

    if resultado and resultado[0]["removidos"] > 0:
        return {"mensagem": "Compartilhamento desfeito"}
    return {"erro": "Você ainda não compartilhou esta publicação"}, 400


# --- 4. MARCAÇÃO DE USUÁRIOS ---

@interacoes_bp.route("/<post_id>/marcar", methods=["POST"])
def marcar_usuarios(post_id):
    dados = request.get_json(silent=True) or {}
    marcado_por = (dados.get("marcado_por") or "").strip()
    usuarios_marcados = dados.get("usuarios") or []  # Lista de usernames: ["felipe", "ana"]

    if not marcado_por or not usuarios_marcados:
        return {"erro": "Autor da marcação e lista de usuários são obrigatórios"}, 400

    resultado = db.query("""
        MATCH (p:Post {id: $post_id})
        UNWIND $usuarios AS alvo_username
        MATCH (alvo:User {username: alvo_username})
        MERGE (alvo)-[r:MARCADO_EM]->(p)
        ON CREATE SET r.data_hora = datetime(), r.marcado_por = $marcado_por
        RETURN collect(alvo.username) AS marcados
    """, {
        "post_id": post_id,
        "usuarios": usuarios_marcados,
        "marcado_por": marcado_por,
    })

    if not resultado or not resultado[0]["marcados"]:
        return {"erro": "Publicação ou usuários informados não encontrados"}, 400

    return {"mensagem": "Usuários marcados", "marcados": resultado[0]["marcados"]}, 201


# --- 5. VISUALIZAÇÕES (APOIO À RECOMENDAÇÃO 3.3) ---

@interacoes_bp.route("/<post_id>/visualizar", methods=["POST"])
def registrar_visualizacao(post_id):
    dados = request.get_json(silent=True) or {}
    nome_usuario = (dados.get("nome_usuario") or "").strip()
    tempo_segundos = dados.get("tempo_segundos", 0)

    if not nome_usuario:
        return {"erro": "Nome de usuário é obrigatório"}, 400

    resultado = db.query("""
        MATCH (u:User {username: $nome_usuario}), (p:Post {id: $post_id})
        CREATE (u)-[r:VISUALIZOU {
            data_hora: datetime(),
            tempo_segundos: $tempo_segundos
        }]->(p)
        RETURN p.id AS post_id
    """, {
        "nome_usuario": nome_usuario,
        "post_id": post_id,
        "tempo_segundos": tempo_segundos,
    })

    if not resultado:
        return {"erro": "Usuário ou publicação não encontrados"}, 400

    return {"mensagem": "Visualização registrada"}, 201

@interacoes_bp.route("/comentarios/<comentario_id>", methods=["DELETE"])
def excluir_comentario(comentario_id):
    dados = request.get_json(silent=True) or {}
    username = (dados.get("nome_usuario") or session.get("usuario", {}).get("nome_usuario") or "").strip()

    if not username:
        return jsonify({"erro": "Usuário não autenticado."}), 401

    resultado = db.query("""
        MATCH (u:User {username: $username})
        MATCH (cm:Comment {id: $comentario_id})-[:EM_POST]->(p:Post)
        WHERE (u)-[:COMENTOU]->(cm) OR (u)-[:PUBLICOU]->(p)
        DETACH DELETE cm
        RETURN count(*) AS removido
    """, {"username": username, "comentario_id": comentario_id})

    if not resultado or resultado[0]["removido"] == 0:
        return jsonify({"erro": "Comentário não encontrado ou você não tem permissão para excluí-lo."}), 403

    return jsonify({"mensagem": "Comentário excluído com sucesso."}), 200