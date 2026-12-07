from flask import Blueprint, jsonify, render_template
from app.db import db

main_bp = Blueprint("main", __name__)

# Página do X4Good (HTML em app/templates, JS e CSS em app/static)
@main_bp.route("/")
def index():
    return render_template("index.html")

# Status da aplicação e feed inicial (antes ficava em GET /)
@main_bp.route("/status")
def status():
    posts = db.query("""
        MATCH (u:User)-[:POSTED]->(p:Post)
        RETURN u.username AS autor, p.content AS texto
        LIMIT 20
    """)
    return jsonify({"status": "online", "posts": posts})
