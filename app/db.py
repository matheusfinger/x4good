import os
import certifi
from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()

# Garante que o Python no Windows encontre os certificados raiz válidos
os.environ["SSL_CERT_FILE"] = certifi.where()

class Neo4jConnection:
    def __init__(self):
        uri = os.getenv("NEO4J_URI")
        user = os.getenv("NEO4J_USERNAME")
        password = os.getenv("NEO4J_PASSWORD")
        self.database = os.getenv("NEO4J_DATABASE", "neo4j")
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        if self.driver:
            self.driver.close()

    def query(self, cypher, parameters=None):
        with self.driver.session(database=self.database) as session:
            result = session.run(cypher, parameters or {})
            return [record.data() for record in result]

db = Neo4jConnection()