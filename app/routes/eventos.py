import uuid
from datetime import datetime
from flask import Blueprint, jsonify, request
from app.db import db
from app.routes.locais import vincular_localizacao

eventos_bp = Blueprint("eventos", __name__)


@eventos_bp.route("/", methods=["POST"])
def criar_evento():
    dados = request.get_json(silent=True) or {}
    nome_usuario = (dados.get("nome_usuario") or "").strip()
    nome = (dados.get("nome") or "").strip()
    data_evento_str = (dados.get("data_evento") or "").strip()
    imagem_url = (dados.get("imagem_url") or "").strip()
    link_calendario = (dados.get("link_calendario") or "").strip()
    link_transmissao = (dados.get("link_transmissao") or "").strip()
    comunidade_id = (dados.get("comunidade_id") or "").strip() or None

    if not nome_usuario or not nome or not data_evento_str:
        return {"erro": "Nome de usuário, nome do evento e data_evento são obrigatórios"}, 400

    # Valida se a data está no formato ISO (ex.: "2026-12-15T19:00:00" ou "2026-12-15T19:00:00-03:00")
    try:
        datetime.fromisoformat(data_evento_str)
    except ValueError:
        return {"erro": "data_evento deve estar no formato ISO 8601 (ex.: 2026-12-15T19:00:00)"}, 400

    evento_id = str(uuid.uuid4())

    resultado = db.query("""
        MATCH (u:User {username: $nome_usuario})
        CREATE (e:Event {
            id: $evento_id,
            nome: $nome,
            data_evento: datetime($data_evento),
            imagem_url: $imagem_url,
            link_calendario: $link_calendario,
            link_transmissao: $link_transmissao,
            data_criacao: datetime()
        })
        CREATE (u)-[:CRIOU_EVENTO {data_hora: datetime()}]->(e)
        CREATE (u)-[:PARTICIPA_DE {data_hora: datetime(), status: "confirmado"}]->(e)
        RETURN e.id AS id,
               e.nome AS nome,
               toString(e.data_evento) AS data_evento,
               e.imagem_url AS imagem_url,
               e.link_calendario AS link_calendario,
               e.link_transmissao AS link_transmissao,
               toString(e.data_criacao) AS data_criacao
    """, {
        "nome_usuario": nome_usuario,
        "evento_id": evento_id,
        "nome": nome,
        "data_evento": data_evento_str,
        "imagem_url": imagem_url,
        "link_calendario": link_calendario,
        "link_transmissao": link_transmissao,
    })

    if not resultado:
        return {"erro": "Usuário não encontrado"}, 400

    # Vínculo opcional caso o evento pertença a uma comunidade
    if comunidade_id:
        db.query("""
            MATCH (e:Event {id: $evento_id}), (c:Community {id: $comunidade_id})
            MERGE (e)-[:DA_COMUNIDADE {data_hora: datetime()}]->(c)
        """, {"evento_id": evento_id, "comunidade_id": comunidade_id})

    # Vínculo opcional com localização
    vincular_localizacao("Event", evento_id, "OCORRE_EM", dados.get("localizacao"))

    return resultado[0], 201


@eventos_bp.route("/", methods=["GET"])
def listar_eventos():
    incluir_passados = request.args.get("todos", "false").lower() == "true"

    eventos = db.query("""
        MATCH (criador:User)-[:CRIOU_EVENTO]->(e:Event)
        WHERE $incluir_passados OR e.data_evento >= datetime()
        OPTIONAL MATCH (e)-[:DA_COMUNIDADE]->(c:Community)
        OPTIONAL MATCH (p:User)-[r:PARTICIPA_DE]->(e)
        RETURN e.id AS id,
               e.nome AS nome,
               toString(e.data_evento) AS data_evento,
               e.link_calendario AS link_calendario,
               e.link_transmissao AS link_transmissao,
               toString(e.data_criacao) AS data_criacao,
               criador.username AS criador,
               c.nome AS comunidade,
               count(DISTINCT p) AS total_participantes
        ORDER BY e.data_evento ASC
    """, {"incluir_passados": incluir_passados})

    return jsonify(eventos)


@eventos_bp.route("/<evento_id>/participar", methods=["POST"])
def participar_evento(evento_id):
    dados = request.get_json(silent=True) or {}
    nome_usuario = (dados.get("nome_usuario") or "").strip()
    status = (dados.get("status") or "confirmado").strip()

    if not nome_usuario:
        return {"erro": "Nome de usuário é obrigatório"}, 400

    if status not in ("confirmado", "interessado"):
        return {"erro": "Status deve ser 'confirmado' ou 'interessado'"}, 400

    resultado = db.query("""
        MATCH (u:User {username: $nome_usuario}), (e:Event {id: $evento_id})
        MERGE (u)-[r:PARTICIPA_DE]->(e)
        ON CREATE SET r.data_hora = datetime(), r.status = $status
        ON MATCH SET r.status = $status, r.data_hora = datetime()
        RETURN e.id AS evento_id, e.nome AS nome, r.status AS status
    """, {"nome_usuario": nome_usuario, "evento_id": evento_id, "status": status})

    if not resultado:
        return {"erro": "Usuário ou evento não encontrados"}, 400

    return {"mensagem": "Participação registrada", "dados": resultado[0]}


@eventos_bp.route("/<evento_id>/participar", methods=["DELETE"])
def cancelar_participacao(evento_id):
    dados = request.get_json(silent=True) or {}
    nome_usuario = (dados.get("nome_usuario") or "").strip()

    if not nome_usuario:
        return {"erro": "Nome de usuário é obrigatório"}, 400

    resultado = db.query("""
        MATCH (u:User {username: $nome_usuario})-[r:PARTICIPA_DE]->(e:Event {id: $evento_id})
        DELETE r
        RETURN count(r) AS removidos
    """, {"nome_usuario": nome_usuario, "evento_id": evento_id})

    if resultado and resultado[0]["removidos"] > 0:
        return {"mensagem": "Participação cancelada"}
    return {"erro": "Participação não encontrada"}, 400