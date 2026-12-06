from flask import Blueprint, jsonify, request
from app.db import db

content_bp = Blueprint("content", __name__)

# Exemplo funcional: listar posts com autor, comunidade e hashtags
@content_bp.route("/posts", methods=["GET"])
def list_posts():
    posts = db.query("""
        MATCH (u:User)-[:POSTED]->(p:Post)
        OPTIONAL MATCH (p)-[:IN_COMMUNITY]->(c:Community)
        OPTIONAL MATCH (p)-[:TAGGED_WITH]->(h:Hashtag)
        RETURN p.id AS id, p.content AS content, toString(p.created_at) AS created_at,
               u.username AS author, c.name AS community, collect(h.tag) AS hashtags
        ORDER BY created_at DESC
    """)
    return jsonify(posts)

# TODO: Implementar criação de post (POST /content/posts)
# TODO: Implementar comentários em posts (POST /content/posts/<post_id>/comments)
# TODO: Implementar criação/listagem de comunidades (POST /content/communities)