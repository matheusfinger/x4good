from pathlib import Path
from app.db import db

def run_cypher_file(filepath: str):
    path = Path(filepath)
    content = path.read_text(encoding="utf-8")
    # Quebra os comandos pelo ';' e ignora linhas vazias ou comentários
    statements = [
        stmt.strip()
        for stmt in content.split(";")
        if stmt.strip() and not stmt.strip().startswith("//")
    ]
    for stmt in statements:
        db.query(stmt)
    print(f"Executado com sucesso: {path.name} ({len(statements)} comandos)")

if __name__ == "__main__":
    run_cypher_file("database/01_constraints.cypher")
    run_cypher_file("database/02_seed.cypher")
    db.close()