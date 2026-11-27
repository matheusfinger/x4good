from flask import Blueprint, jsonify
from app.db import db

rec_bp = Blueprint("recommendations", __name__)

# Exemplo funcional: recomendar amigos de amigos que o usuário ainda não segue
@rec_bp.route("/friends/<user_id>", methods=["GET"])
def recommend_friends(user_id):
    query = """
    MATCH (u:User {id: $user_id})-[:FOLLOWS]->(:User)-[:FOLLOWS]->(rec:User)
    WHERE rec.id <> $user_id AND NOT (u)-[:FOLLOWS]->(rec)
    RETURN DISTINCT rec.id AS id, rec.username AS username, count(*) AS amigos_em_comum
    ORDER BY amigos_em_comum DESC
    LIMIT 5
    """
    results = db.query(query, {"user_id": user_id})
    return jsonify(results)

# TODO: Implementar recomendação de comunidades (GET /recommendations/communities/<user_id>)
# TODO: Implementar recomendação de conteúdo/posts (GET /recommendations/content/<user_id>)