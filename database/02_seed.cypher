MERGE (u1:User {id: "u1"})
ON CREATE SET u1.username = "matheus", u1.name = "Matheus", u1.created_at = datetime()

MERGE (u2:User {id: "u2"})
ON CREATE SET u2.username = "dupla", u2.name = "Parceiro", u2.created_at = datetime()

MERGE (u3:User {id: "u3"})
ON CREATE SET u3.username = "ana", u3.name = "Ana", u3.created_at = datetime()

MERGE (c1:Community {id: "c1"})
ON CREATE SET c1.name = "Ciência de Dados UFC"

MERGE (h1:Hashtag {tag: "neo4j"})

MERGE (u1)-[f1:FOLLOWS]->(u2)
ON CREATE SET f1.since = datetime()

MERGE (u2)-[f2:FOLLOWS]->(u3)
ON CREATE SET f2.since = datetime()

MERGE (u1)-[m1:MEMBER_OF]->(c1)
ON CREATE SET m1.role = "admin"

MERGE (p1:Post {id: "p1"})
ON CREATE SET p1.content = "Primeiro post do X4Good no Neo4j!", p1.created_at = datetime()

MERGE (u1)-[:POSTED]->(p1)
MERGE (p1)-[:TAGGED_WITH]->(h1)
MERGE (p1)-[:IN_COMMUNITY]->(c1);