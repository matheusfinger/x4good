from flask import Blueprint, jsonify
from app.db import db

main_bp = Blueprint("main", __name__)

@main_bp.route("/")
def index():
    posts = db.query("""
        MATCH (u:User)-[:POSTED]->(p:Post)
        RETURN u.username AS autor, p.content AS texto
        LIMIT 20
    """)
    return jsonify({"status": "online", "posts": posts})