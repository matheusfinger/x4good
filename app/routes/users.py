import uuid
from flask import Blueprint, request
from app.db import db
users_bp = Blueprint("users", __name__)
    
@users_bp.route("/", methods=["POST"])
def criar_usuario():
    dados = request.get_json(silent=True) or {}
    nomes_usuario = dados.get("nome_usuario")
    nome = dados.get("nome")

    #verificar se o nome_usuario e nome foram fornecidos
    if not nomes_usuario or not nome:
        return {"erro": "Nome de usuário e nome são obrigatórios"}, 400

    #verificar se o nome_usuario já existe
    usuario_existente = db.query(
        "MATCH (u:User {username: $nome_usuario}) RETURN u.id AS id",
        {"nome_usuario": nomes_usuario})
    if usuario_existente:
        return {"erro": "Nome de usuário já existe"}, 400
    #criar o usuário no banco de dados
    else:
        resultado = db.query(
            """CREATE (u:User {id: $id, username: $nome_usuario, name: $nome, created_at: datetime()})
            RETURN u.id AS id, u.username AS username, u.name AS name""",
            {"id": str(uuid.uuid4()), "nome_usuario": nomes_usuario, "nome": nome})
        return resultado[0]


@users_bp.route("/<nome_usuario>", methods=["GET"])
def pesquisar_usuario(nome_usuario):
    #buscar o usuário no banco de dados
    resultado = db.query("""
        MATCH (u:User)
        WHERE toLower(u.username) CONTAINS toLower($nome_usuario)
        RETURN u.id AS id, u.username AS nome_usuario, u.name AS nome,
               toString(u.created_at) AS criado_em
        ORDER BY u.username
    """, {"nome_usuario": nome_usuario})
    #Mostra os usuarios encontrados
    if resultado:
        return {"usuarios": resultado}
    #Se nã oachar ninguem retorna erro
    else:
        return {"erro": "Nenhum Usuário encontrado"}, 400

@users_bp.route("/<nome_usuario_atual>", methods=["PUT"])
def atualizar_perfil(nome_usuario_atual):
    dados = request.get_json(silent=True) or {}
    nome_novo = (dados.get("nome_novo") or "").strip() or None
    nome_usuario_novo = (dados.get("nome_usuario_novo") or "").strip() or None

    #verificar se pelo menos um campo foi preenchido
    if not nome_novo and not nome_usuario_novo:
        return {"erro": "Nenhum campo foi preenchido"}, 400

    #verificar se o novo nome_usuario já está em uso por outra pessoa
    if  nome_usuario_novo is not None and nome_usuario_novo != nome_usuario_atual:
        usuario_existente = db.query(
            "MATCH (u:User {username: $nome_usuario_novo}) RETURN u.id AS id",
            {"nome_usuario_novo": nome_usuario_novo})
        if usuario_existente:
            return {"erro": "Nome de usuário já existe"}, 400

    #atualizar o perfil no banco de dados
    resultado = db.query("""
        MATCH (u:User {username: $nome_usuario_atual})
        SET u.name = coalesce($nome_novo, u.name),
            u.username = coalesce($nome_usuario_novo, u.username)
        RETURN u.id AS id, u.username AS nome_usuario, u.name AS nome
    """, {
        "nome_usuario_atual": nome_usuario_atual,
        "nome_novo": nome_novo,
        "nome_usuario_novo": nome_usuario_novo,
    })
    if resultado:
        return {"mensagem": "Atualizado com sucesso"}
    else:
        return {"erro": "Usuário não encontrado"}, 400

@users_bp.route("/<nome_usuario_alvo>/deixar-de-seguir", methods=["POST"])
def deixar_de_seguir_usuario(nome_usuario_alvo):
    dados = request.get_json(silent=True) or {}
    nome_usuario = dados.get("nome_usuario")

    #busca o relacionamento fllows e o relacionamento friend_of e deleta ambos
    resultado = db.query("""
        MATCH (a:User {username: $nome_usuario})-[r:FOLLOWS]->(b:User {username: $nome_usuario_alvo})
        OPTIONAL MATCH (a)-[f:AMIGO_DE]-(b)
        DELETE r, f
        RETURN count(r) AS removidos""",
        {"nome_usuario": nome_usuario, "nome_usuario_alvo": nome_usuario_alvo})
    if resultado[0]["removidos"] > 0:
        return {"mensagem": "Você deixou de seguir o usuário"}
    else:
        return {"erro": "Você não segue esse usuário"}, 400

@users_bp.route("/<nome_usuario_alvo>/seguir", methods=["POST"])
def seguir_usuario(nome_usuario_alvo):
    dados = request.get_json(silent=True) or {}
    nome_usuario = dados.get("nome_usuario")
    #guarda quem seguiu
    origem = (dados.get("origem") or "").strip() or "perfil"

    #verificar se o usuário está tentando seguir a si mesmo
    if nome_usuario == nome_usuario_alvo:
        return {"erro": "Não é possível seguir a si mesmo"}, 400

    #criar o relacionamento no banco de dados
    parametros = {"nome_usuario": nome_usuario, "nome_usuario_alvo": nome_usuario_alvo, "origem": origem}
    resultado = db.query("""
        MATCH (a:User {username: $nome_usuario}), (b:User {username: $nome_usuario_alvo})
        MERGE (a)-[r:FOLLOWS]->(b)
        ON CREATE SET r.data_hora = datetime(), r.origem = $origem
        RETURN b.username AS nome_usuario_alvo
    """, parametros)
    if not resultado:
        return {"erro": "Usuário não encontrado"}, 400

    #se os dois se seguem, cria a amizade (AMIGO_DE)
    amizade = db.query("""
        MATCH (b:User {username: $nome_usuario_alvo})-[:FOLLOWS]->(a:User {username: $nome_usuario})
        MERGE (a)-[f:AMIGO_DE]-(b)
        ON CREATE SET f.data_hora = datetime(), f.origem = "seguimento_mutuo"
        RETURN f
    """, parametros)
    if amizade:
        return {"mensagem": "Você começou a seguir o usuário e vocês agora são amigos"}
    return {"mensagem": "Você começou a seguir o usuário"}

@users_bp.route("/<nome_usuario_alvo>/bloquear", methods=["POST"])
def bloquear_usuario(nome_usuario_alvo):
    dados = request.get_json(silent=True) or {}
    nome_usuario = dados.get("nome_usuario")
    #motivo do bloqueio
    motivo = (dados.get("motivo") or "").strip() or "não informado"

    #verificar se o usuário está tentando bloquear a si mesmo
    if nome_usuario == nome_usuario_alvo:
        return {"erro": "Não é possível bloquear a si mesmo"}, 400

    #criar o relacionamento no banco de dados
    resultado = db.query("""
        MATCH (a:User {username: $nome_usuario}), (b:User {username: $nome_usuario_alvo})
        MERGE (a)-[r:BLOQUEOU]->(b)
        ON CREATE SET r.data_hora = datetime(), r.motivo = $motivo
        RETURN b.username AS nome_usuario_alvo
    """, {"nome_usuario": nome_usuario, "nome_usuario_alvo": nome_usuario_alvo, "motivo": motivo})
    if resultado:
        return {"mensagem": "Você bloqueou o usuário"}
    else:
        return {"erro": "Usuário não encontrado"}, 400

@users_bp.route("/<nome_usuario_alvo>/mutar", methods=["POST"])
def mutar_usuario(nome_usuario_alvo):
    dados = request.get_json(silent=True) or {}
    nome_usuario = dados.get("nome_usuario")
    #guarda o motivo do silenciamento
    motivo = (dados.get("motivo") or "").strip() or "não informado"

    #verificar se o usuário está tentando mutar a si mesmo
    if nome_usuario == nome_usuario_alvo:
        return {"erro": "Não é possível mutar a si mesmo"}, 400

    #criar o relacionamento no banco de dados
    resultado = db.query("""
        MATCH (a:User {username: $nome_usuario}), (b:User {username: $nome_usuario_alvo})
        MERGE (a)-[r:SILENCIOU]->(b)
        ON CREATE SET r.data_hora = datetime(), r.motivo = $motivo
        RETURN b.username AS nome_usuario_alvo
    """, {"nome_usuario": nome_usuario, "nome_usuario_alvo": nome_usuario_alvo, "motivo": motivo})
    if resultado:
        return {"mensagem": "Você mutou o usuário"}
    else:
        return {"erro": "Usuário não encontrado"}, 400