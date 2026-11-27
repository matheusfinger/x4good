import os
from flask import Flask
from dotenv import load_dotenv

load_dotenv()

def create_app():
    app = Flask(__name__)
    app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-key")

    from app.routes.main import main_bp
    from app.routes.content import content_bp
    from app.routes.users import users_bp
    from app.routes.recommendations import rec_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(content_bp, url_prefix="/content")
    app.register_blueprint(users_bp, url_prefix="/users")
    app.register_blueprint(rec_bp, url_prefix="/recommendations")

    return app