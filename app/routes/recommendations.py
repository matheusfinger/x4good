from flask import Blueprint
from app.db import db

rec_bp = Blueprint("recommendations", __name__)


#Realizar Sugestoes de amigos
@rec_bp.route("/amigos/<nome_usuario>", methods=["GET"])
def recomendar_amigos(nome_usuario):
    #Faz a busca das pessoas que meu amigo segue aplicando alguns filtros
    #Apos buscas, verifica quem tem mais amigos em comum e indica.
    resultado = db.query("""
        MATCH (usuario:User {username: $nome_usuario})-[:SEGUE]->(amigo:User)-[:SEGUE]->(sugestao:User)
        WHERE sugestao <> usuario
          AND NOT (usuario)-[:SEGUE]->(sugestao)
          AND NOT (usuario)-[:BLOQUEOU]-(sugestao)
        RETURN sugestao.id AS id, sugestao.username AS nome_usuario, sugestao.name AS nome,
               count(DISTINCT amigo) AS em_comum
        ORDER BY em_comum DESC, sugestao.username
        LIMIT 5
    """, {"nome_usuario": nome_usuario})
    return {"recomendacoes": resultado}


#Realizar Sugestoes de comunidades
@rec_bp.route("/comunidades/<nome_usuario>", methods=["GET"])
def recomendar_comunidades(nome_usuario):
    #Faz a busca das comunidades que meu amigo segue aplicando alguns filtros
    #Apos buscas, verifica quem tem mais amigos em comum e indica.
    resultado = db.query("""
        MATCH (usuario:User {username: $nome_usuario})-[:SEGUE]->(amigo:User)-[:MEMBRO_DE]->(comunidade:Community)
        WHERE NOT (usuario)-[:MEMBRO_DE]->(comunidade)
          AND coalesce(comunidade.privada, false) = false
        RETURN comunidade.id AS id, comunidade.nome AS nome, comunidade.descricao AS descricao,
               count(DISTINCT amigo) AS seguidos_membros
        ORDER BY seguidos_membros DESC, comunidade.nome
        LIMIT 5
    """, {"nome_usuario": nome_usuario})
    return {"recomendacoes": resultado}


#Realizar Sugestoes de conteudo
@rec_bp.route("/conteudo/<nome_usuario>", methods=["GET"])
def recomendar_conteudo(nome_usuario):
    #Faz a busca de post que os amigos do usuario curtiram aplicando alguns filtros
    #Apos buscas, verifica quem tem mais amigos em comum e indica.
    resultado = db.query("""
        MATCH (usuario:User {username: $nome_usuario})-[:SEGUE]->(amigo:User)-[:CURTIU]->(post:Post)<-[:PUBLICOU]-(autor:User)
        WHERE NOT (usuario)-[:CURTIU]->(post)
          AND autor <> usuario
          AND NOT (usuario)-[:BLOQUEOU|SILENCIOU]->(autor)
          AND coalesce(post.visibilidade, "publico") = "publico"
        RETURN post.id AS id, post.conteudo AS conteudo,
               toString(post.data_criacao) AS data_criacao,
               autor.username AS autor,
               count(DISTINCT amigo) AS curtidas_de_seguidos
        ORDER BY curtidas_de_seguidos DESC, data_criacao DESC
        LIMIT 10
    """, {"nome_usuario": nome_usuario})
    return {"recomendacoes": resultado}