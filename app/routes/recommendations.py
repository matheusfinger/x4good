from flask import Blueprint
from app.db import db

rec_bp = Blueprint("recommendations", __name__)


#Realizar Sugestoes de amigos
@rec_bp.route("/amigos/<nome_usuario>", methods=["GET"])
def recomendar_amigos(nome_usuario):
    #busca quem os meus seguidos seguem, ignorando eu mesmo, quem já sigo e bloqueios
    #e grava cada sugestão no grafo como relacionamento RECOMENDADO
    resultado = db.query("""
        MATCH (usuario:User {username: $nome_usuario})-[:SEGUE]->(amigo:User)-[:SEGUE]->(sugestao:User)
        WHERE sugestao <> usuario
          AND NOT (usuario)-[:SEGUE]->(sugestao)
          AND NOT (usuario)-[:BLOQUEOU]-(sugestao)
        WITH usuario, sugestao, count(DISTINCT amigo) AS em_comum
        ORDER BY em_comum DESC, sugestao.username
        LIMIT 5

        MERGE (usuario)-[recomendado:RECOMENDADO]->(sugestao)
        SET recomendado.data_hora = datetime(),
            recomendado.motivo = "amigos_em_comum",
            recomendado.em_comum = em_comum
        RETURN sugestao.id AS id, sugestao.username AS nome_usuario, sugestao.name AS nome,
               em_comum
        ORDER BY em_comum DESC, sugestao.username
    """, {"nome_usuario": nome_usuario})
    return {"recomendacoes": resultado}


#Realizar Sugestoes de comunidades
@rec_bp.route("/comunidades/<nome_usuario>", methods=["GET"])
def recomendar_comunidades(nome_usuario):
    #Faz a busca das comunidades que meu amigo segue aplicando alguns filtros
    #Apos buscas, verifica quem tem mais amigos em comum, indica e grava como RECOMENDADO.
    resultado = db.query("""
        MATCH (usuario:User {username: $nome_usuario})-[:SEGUE]->(amigo:User)-[:MEMBRO_DE]->(comunidade:Community)
        WHERE NOT (usuario)-[:MEMBRO_DE]->(comunidade)
          AND coalesce(comunidade.privada, false) = false
        WITH usuario, comunidade, count(DISTINCT amigo) AS seguidos_membros
        ORDER BY seguidos_membros DESC, comunidade.nome
        LIMIT 5

        MERGE (usuario)-[recomendado:RECOMENDADO]->(comunidade)
        SET recomendado.data_hora = datetime(),
            recomendado.motivo = "amigos_membros",
            recomendado.em_comum = seguidos_membros
        RETURN comunidade.id AS id, comunidade.nome AS nome, comunidade.descricao AS descricao,
               seguidos_membros
        ORDER BY seguidos_membros DESC, comunidade.nome
    """, {"nome_usuario": nome_usuario})
    return {"recomendacoes": resultado}


#Realizar Sugestoes de conteudo
@rec_bp.route("/conteudo/<nome_usuario>", methods=["GET"])
def recomendar_conteudo(nome_usuario):
    #Faz a busca de post que os amigos do usuario curtiram aplicando alguns filtros
    #Apos buscas, verifica quem tem mais amigos em comum, indica e grava como RECOMENDADO.
    resultado = db.query("""
        MATCH (usuario:User {username: $nome_usuario})-[:SEGUE]->(amigo:User)-[:CURTIU]->(post:Post)<-[:PUBLICOU]-(autor:User)
        WHERE NOT (usuario)-[:CURTIU]->(post)
          AND autor <> usuario
          AND NOT (usuario)-[:BLOQUEOU|SILENCIOU]->(autor)
          AND coalesce(post.visibilidade, "publico") = "publico"
        WITH usuario, post, autor, count(DISTINCT amigo) AS curtidas_de_seguidos
        ORDER BY curtidas_de_seguidos DESC, post.data_criacao DESC
        LIMIT 5

        MERGE (usuario)-[recomendado:RECOMENDADO]->(post)
        SET recomendado.data_hora = datetime(),
            recomendado.motivo = "amigos_curtiram",
            recomendado.em_comum = curtidas_de_seguidos
        RETURN post.id AS id, post.conteudo AS conteudo,
               toString(post.data_criacao) AS data_criacao,
               autor.username AS autor,
               curtidas_de_seguidos
        ORDER BY curtidas_de_seguidos DESC, post.data_criacao DESC
    """, {"nome_usuario": nome_usuario})
    return {"recomendacoes": resultado}

#verificar similaridade
@rec_bp.route("/similares/<nome_usuario>", methods=["GET"])
def calcular_similares(nome_usuario):
    #conta quantos seguidos, comunidades e posts curtidos tenho em comum com cada pessoa
    resultado = db.query("""
        MATCH (usuario:User {username: $nome_usuario})-[:SEGUE|MEMBRO_DE|CURTIU]->(interesse)
              <-[:SEGUE|MEMBRO_DE|CURTIU]-(parecido:User)
        WHERE parecido <> usuario
          AND NOT (usuario)-[:BLOQUEOU]-(parecido)
        WITH usuario, parecido, count(DISTINCT interesse) AS pontuacao
        ORDER BY pontuacao DESC, parecido.username
        LIMIT 5
        
        MERGE (usuario)-[similar:SIMILAR_A]-(parecido)
        SET similar.pontuacao = pontuacao,
            similar.data_hora = datetime(),
            similar.criterio = "interesses_em_comum"
        RETURN parecido.id AS id, parecido.username AS nome_usuario,
               parecido.name AS nome, pontuacao
        ORDER BY pontuacao DESC, parecido.username
    """, {"nome_usuario": nome_usuario})
    return {"similares": resultado}

@rec_bp.route("/eventos/<nome_usuario>", methods=["GET"])
def recomendar_eventos(nome_usuario):
    resultado = db.query("""
        MATCH (usuario:User {username: $nome_usuario})
        MATCH (evento:Event)
        WHERE evento.data_evento >= datetime()
          AND NOT (usuario)-[:PARTICIPA_DE]->(evento)
        OPTIONAL MATCH (usuario)-[:SEGUE]->(amigo:User)-[p:PARTICIPA_DE]->(evento)
        WHERE p.status IN ["confirmado", "interessado"]
        OPTIONAL MATCH (usuario)-[:MEMBRO_DE]->(c:Community)<-[:NA_COMUNIDADE]-(evento)
        WITH usuario, evento,
             count(DISTINCT amigo) AS amigos_interessados,
             count(DISTINCT c) AS da_minha_comunidade
        WHERE amigos_interessados > 0 OR da_minha_comunidade > 0
        ORDER BY amigos_interessados DESC, da_minha_comunidade DESC, evento.data_evento ASC
        LIMIT 5

        MERGE (usuario)-[recomendado:RECOMENDADO]->(evento)
        SET recomendado.data_hora = datetime(),
            recomendado.motivo = CASE
                WHEN amigos_interessados > 0 THEN "amigos_participam"
                ELSE "comunidade_membro"
            END,
            recomendado.em_comum = amigos_interessados
        RETURN evento.id AS id,
               evento.nome AS nome,
               evento.descricao AS descricao,
               toString(evento.data_evento) AS data_evento,
               amigos_interessados,
               da_minha_comunidade
        ORDER BY amigos_interessados DESC, da_minha_comunidade DESC, evento.data_evento ASC
    """, {"nome_usuario": nome_usuario})
    return {"recomendacoes": resultado}