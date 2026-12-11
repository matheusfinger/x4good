import uuid
from flask import Blueprint, flash, redirect, render_template, request, session, url_for, make_response
import random
from app.db import db
users_bp = Blueprint("users", __name__)

def extrair_info_user_agent(ua_str):
    ua = (ua_str or "").lower()

    if "android" in ua:
        sistema, tipo = "Android", "mobile"
    elif "iphone" in ua or "ipad" in ua:
        sistema, tipo = "iOS", "mobile"
    elif "windows" in ua:
        sistema, tipo = "Windows", "desktop"
    elif "mac os" in ua or "macintosh" in ua:
        sistema, tipo = "macOS", "desktop"
    elif "linux" in ua:
        sistema, tipo = "Linux", "desktop"
    else:
        sistema, tipo = "Sistema desconhecido", "desktop"

    if "edg/" in ua:
        navegador = "Edge"
    elif "chrome/" in ua and "edg/" not in ua:
        navegador = "Chrome"
    elif "firefox/" in ua:
        navegador = "Firefox"
    elif "safari/" in ua and "chrome/" not in ua:
        navegador = "Safari"
    else:
        navegador = "Navegador"

    return {
        "nome": f"{navegador} no {sistema}",
        "sistema": sistema,
        "navegador": navegador,
        "tipo": tipo,
    }

def verificar_status_dispositivo(username, dias_inatividade=30):
    device_id = (request.cookies.get("device_id") or "").strip() or str(uuid.uuid4())
    info = extrair_info_user_agent(request.headers.get("User-Agent"))

    historico = db.query("""
        MATCH (u:User {username: $username})-[r:USA_DISPOSITIVO]->(d:Device {id: $device_id})
        RETURN r.ultimo_acesso < datetime() - duration({days: $dias}) AS inativo
    """, {"username": username, "device_id": device_id, "dias": dias_inatividade})

    novo_dispositivo = len(historico) == 0
    inativo_ha_tempo = bool(historico and historico[0]["inativo"])

    return {
        "device_id": device_id,
        "nome_dispositivo": info["nome"],
        "novo_dispositivo": novo_dispositivo,
        "inativo_ha_tempo": inativo_ha_tempo,
    }


def gravar_dispositivo_usuario(username, device_id):
    info = extrair_info_user_agent(request.headers.get("User-Agent"))

    db.query("""
        MATCH (u:User {username: $username})
        MERGE (d:Device {id: $device_id})
        ON CREATE SET d.nome = $nome,
                      d.sistema = $sistema,
                      d.navegador = $navegador,
                      d.tipo = $tipo,
                      d.criado_em = datetime()
        ON MATCH SET d.nome = $nome,
                     d.sistema = $sistema,
                     d.navegador = $navegador,
                     d.tipo = $tipo
        MERGE (u)-[r:USA_DISPOSITIVO]->(d)
        ON CREATE SET r.primeiro_acesso = datetime(),
                      r.ultimo_acesso = datetime(),
                      r.total_acessos = 1
        ON MATCH SET r.ultimo_acesso = datetime(),
                     r.total_acessos = r.total_acessos + 1
    """, {
        "username": username,
        "device_id": device_id,
        "nome": info["nome"],
        "sistema": info["sistema"],
        "navegador": info["navegador"],
        "tipo": info["tipo"],
    })
    
@users_bp.route("/", methods=["POST"])
def criar_usuario():
    eh_json = request.is_json
    dados = request.get_json(silent=True) if eh_json else request.form

    nomes_usuario = (dados.get("nome_usuario") or "").strip()
    nome = (dados.get("nome") or "").strip()

    if not nomes_usuario or not nome:
        if eh_json:
            return {"erro": "Nome de usuário e nome são obrigatórios"}, 400
        flash("Nome de usuário e nome são obrigatórios.", "erro")
        return redirect(url_for("pages.cadastro"))

    usuario_existente = db.query(
        "MATCH (usuario:User {username: $nome_usuario}) RETURN usuario.id AS id",
        {"nome_usuario": nomes_usuario},
    )
    if usuario_existente:
        if eh_json:
            return {"erro": "Nome de usuário já existe"}, 400
        flash("Nome de usuário já existe.", "erro")
        return redirect(url_for("pages.cadastro"))

    resultado = db.query(
        """CREATE (usuario:User {id: $id, username: $nome_usuario, name: $nome, created_at: datetime()})
           RETURN usuario.id AS id, usuario.username AS nome_usuario, usuario.name AS nome""",
        {"id": str(uuid.uuid4()), "nome_usuario": nomes_usuario, "nome": nome},
    )

    session["usuario"] = resultado[0]
    info_disp = verificar_status_dispositivo(nomes_usuario)

    gravar_dispositivo_usuario(nomes_usuario, info_disp["device_id"])

    if eh_json:
        resp = make_response(resultado[0], 201)
    else:
        flash("Conta criada com sucesso!", "sucesso")
        resp = make_response(redirect(url_for("pages.dashboard")))

    resp.set_cookie("device_id", info_disp["device_id"], max_age=60 * 60 * 24 * 365, httponly=True, samesite="Lax")
    return resp


@users_bp.route("/login", methods=["POST"])
def login():
    eh_json = request.is_json
    dados = request.get_json(silent=True) if eh_json else request.form
    username = (dados.get("username") or dados.get("nome_usuario") or "").strip()

    if not username:
        if eh_json:
            return {"erro": "Nome de usuário é obrigatório"}, 400
        flash("Informe o nome de usuário.", "erro")
        return redirect(url_for("pages.login"))

    resultado = db.query(
        "MATCH (usuario:User {username: $username}) RETURN usuario.id AS id, usuario.username AS nome_usuario, usuario.name AS nome",
        {"username": username},
    )

    if not resultado:
        if eh_json:
            return {"erro": "Usuário não encontrado"}, 404
        flash("Usuário não encontrado.", "erro")
        return redirect(url_for("pages.login"))

    info_disp = verificar_status_dispositivo(username)

    # Dispositivo novo ou inativo -> NÃO cria session["usuario"] ainda; exige verificação
    if info_disp["novo_dispositivo"] or info_disp["inativo_ha_tempo"]:
        codigo_simulado = str(random.randint(100000, 999999))
        motivo = (
            "Novo dispositivo detectado"
            if info_disp["novo_dispositivo"]
            else "Dispositivo sem acesso há mais de 30 dias"
        )

        session["verificacao_pendente"] = {
            "usuario": resultado[0],
            "device_id": info_disp["device_id"],
            "nome_dispositivo": info_disp["nome_dispositivo"],
            "motivo": motivo,
            "codigo": codigo_simulado,
        }

        if eh_json:
            return {
                "requer_verificacao": True,
                "motivo": motivo,
                "dispositivo": info_disp["nome_dispositivo"],
                "codigo_simulado": codigo_simulado,
            }, 202

        return redirect(url_for("pages.verificar_dispositivo"))

    # Dispositivo já conhecido e ativo -> libera o acesso direto
    session["usuario"] = resultado[0]
    gravar_dispositivo_usuario(username, info_disp["device_id"])

    if eh_json:
        resp = make_response({"mensagem": "Login realizado", "usuario": resultado[0]})
    else:
        resp = make_response(redirect(url_for("pages.dashboard")))

    resp.set_cookie("device_id", info_disp["device_id"], max_age=60 * 60 * 24 * 365, httponly=True, samesite="Lax")
    return resp


@users_bp.route("/verificar-dispositivo", methods=["POST"])
def verificar_dispositivo():
    pendente = session.get("verificacao_pendente")
    if not pendente:
        flash("Nenhuma verificação pendente. Faça login novamente.", "erro")
        return redirect(url_for("pages.login"))

    codigo_digitado = (request.form.get("codigo") or "").strip()

    if codigo_digitado != pendente["codigo"]:
        flash("Código incorreto. Verifique o e-mail simulado e tente novamente.", "erro")
        return redirect(url_for("pages.verificar_dispositivo"))

    # Código válido: conclui o login, registra o :Device no grafo e grava o cookie
    usuario = pendente["usuario"]
    device_id = pendente["device_id"]

    session.pop("verificacao_pendente", None)
    session["usuario"] = usuario
    gravar_dispositivo_usuario(usuario["nome_usuario"], device_id)

    flash(f"Dispositivo '{pendente['nome_dispositivo']}' verificado com sucesso!", "sucesso")
    resp = make_response(redirect(url_for("pages.dashboard")))
    resp.set_cookie("device_id", device_id, max_age=60 * 60 * 24 * 365, httponly=True, samesite="Lax")
    return resp

@users_bp.route("/sair", methods=["GET", "POST"])
def sair():
    session.clear()
    flash("Você saiu da sua conta.", "sucesso")
    return redirect(url_for("pages.index"))


@users_bp.route("/<nome_usuario>", methods=["GET"])
def pesquisar_usuario(nome_usuario):
    #buscar o usuário no banco de dados
    resultado = db.query("""
        MATCH (usuario:User)
        WHERE toLower(usuario.username) CONTAINS toLower($nome_usuario)
        RETURN usuario.id AS id, usuario.username AS nome_usuario, usuario.name AS nome,
               toString(usuario.created_at) AS criado_em
        ORDER BY usuario.username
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
            "MATCH (usuario:User {username: $nome_usuario_novo}) RETURN usuario.id AS id",
            {"nome_usuario_novo": nome_usuario_novo})
        if usuario_existente:
            return {"erro": "Nome de usuário já existe"}, 400

    #atualizar o perfil no banco de dados
    resultado = db.query("""
        MATCH (usuario:User {username: $nome_usuario_atual})
        SET usuario.name = coalesce($nome_novo, usuario.name),
            usuario.username = coalesce($nome_usuario_novo, usuario.username)
        RETURN usuario.id AS id, usuario.username AS nome_usuario, usuario.name AS nome
    """, {
        "nome_usuario_atual": nome_usuario_atual,
        "nome_novo": nome_novo,
        "nome_usuario_novo": nome_usuario_novo,
    })
    if resultado:
        if "usuario" in session and session["usuario"]["nome_usuario"] == nome_usuario_atual:
            session["usuario"] = resultado[0]
        return {"mensagem": "Atualizado com sucesso"}
    else:
        return {"erro": "Usuário não encontrado"}, 400

@users_bp.route("/<nome_usuario_alvo>/deixar-de-seguir", methods=["POST"])
def deixar_de_seguir_usuario(nome_usuario_alvo):
    dados = request.get_json(silent=True) or {}
    nome_usuario = dados.get("nome_usuario")

    #busca o relacionamento SEGUE e o relacionamento AMIGO_DE e deleta ambos
    resultado = db.query("""
        MATCH (usuario:User {username: $nome_usuario})-[segue:SEGUE]->(alvo:User {username: $nome_usuario_alvo})
        OPTIONAL MATCH (usuario)-[amizade:AMIGO_DE]-(alvo)
        DELETE segue, amizade
        RETURN count(segue) AS removidos""",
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
        MATCH (usuario:User {username: $nome_usuario}), (alvo:User {username: $nome_usuario_alvo})
        MERGE (usuario)-[segue:SEGUE]->(alvo)
        ON CREATE SET segue.data_hora = datetime(), segue.origem = $origem
        RETURN alvo.username AS nome_usuario_alvo
    """, parametros)
    if not resultado:
        return {"erro": "Usuário não encontrado"}, 400

    #se os dois se seguem, cria a amizade (AMIGO_DE)
    amizade = db.query("""
        MATCH (alvo:User {username: $nome_usuario_alvo})-[:SEGUE]->(usuario:User {username: $nome_usuario})
        MERGE (usuario)-[amizade:AMIGO_DE]-(alvo)
        ON CREATE SET amizade.data_hora = datetime(), amizade.origem = "seguimento_mutuo"
        RETURN amizade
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
        MATCH (usuario:User {username: $nome_usuario}), (alvo:User {username: $nome_usuario_alvo})
        MERGE (usuario)-[bloqueio:BLOQUEOU]->(alvo)
        ON CREATE SET bloqueio.data_hora = datetime(), bloqueio.motivo = $motivo
        RETURN alvo.username AS nome_usuario_alvo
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
        MATCH (usuario:User {username: $nome_usuario}), (alvo:User {username: $nome_usuario_alvo})
        MERGE (usuario)-[silenciamento:SILENCIOU]->(alvo)
        ON CREATE SET silenciamento.data_hora = datetime(), silenciamento.motivo = $motivo
        RETURN alvo.username AS nome_usuario_alvo
    """, {"nome_usuario": nome_usuario, "nome_usuario_alvo": nome_usuario_alvo, "motivo": motivo})
    if resultado:
        return {"mensagem": "Você mutou o usuário"}
    else:
        return {"erro": "Usuário não encontrado"}, 400

@users_bp.route("/<nome_usuario>/dispositivos/<device_id>", methods=["DELETE"])
def remover_dispositivo(nome_usuario, device_id):
    resultado = db.query("""
        MATCH (u:User {username: $nome_usuario})-[r:USA_DISPOSITIVO]->(d:Device {id: $device_id})
        DELETE r
        WITH d
        OPTIONAL MATCH (outro:User)-[:USA_DISPOSITIVO]->(d)
        WITH d, count(outro) AS restantes
        WHERE restantes = 0
        DELETE d
        RETURN 1 AS ok
    """, {"nome_usuario": nome_usuario, "device_id": device_id})

    if resultado:
        return {"mensagem": "Dispositivo desconectado com sucesso"}
    return {"erro": "Dispositivo não encontrado para este usuário"}, 404