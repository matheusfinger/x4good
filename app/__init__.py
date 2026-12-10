import os
from flask import Flask
from dotenv import load_dotenv

load_dotenv()

def create_app():
    app = Flask(__name__)
    app.secret_key = os.getenv("SECRET_KEY", "chave-padrao-desenvolvimento")

    from app.routes.main import main_bp
    from app.routes.posts import posts_bp
    from app.routes.users import users_bp
    from app.routes.recommendations import rec_bp
    from app.routes.interacoes import interacoes_bp
    from app.routes.comunidades import comunidades_bp
    from app.routes.pages import pages_bp
    from app.routes.eventos import eventos_bp
    from app.routes.locais import locais_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(pages_bp)
    app.register_blueprint(rec_bp, url_prefix="/recommendations")
    app.register_blueprint(users_bp, url_prefix="/users")
    app.register_blueprint(posts_bp, url_prefix="/posts")
    app.register_blueprint(interacoes_bp, url_prefix="/posts")
    app.register_blueprint(comunidades_bp, url_prefix="/comunidades")
    app.register_blueprint(eventos_bp, url_prefix="/eventos")
    app.register_blueprint(locais_bp, url_prefix="/locais")

    return app