import atexit
from app import create_app
from app.db import db

app = create_app()

# Garante que a conexão com o Neo4j feche ao encerrar o servidor
atexit.register(db.close)

if __name__ == "__main__":
    app.run(debug=True)