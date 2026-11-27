from flask import Blueprint, jsonify, request
from app.db import db

users_bp = Blueprint("users", __name__)

# Exemplo funcional: listar todos os usuários
@users_bp.route("/", methods=["GET"])
def list_users():
    users = db.query("MATCH (u:User) RETURN u.id AS id, u.username AS username, u.name AS name")
    return jsonify(users)

# TODO: Implementar criação de usuário (POST /users)
# TODO: Implementar seguir/deixar de seguir (POST /users/<id>/follow)
# TODO: Implementar bloquear/mutar usuário (POST /users/<id>/block)