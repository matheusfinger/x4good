# X4Good

> **Status do Projeto:** Em construção (MVP em desenvolvimento). Funcionalidades, rotas e modelagem do grafo estão em evolução ativa.

Plataforma de rede social baseada em grafos desenvolvida com **Flask** e **Neo4j**, focada na conexão entre usuários, comunidades e recomendações orientadas a relacionamentos.

---

## Tecnologias Utilizadas

* **Backend:** Python 3.11+, Flask
* **Banco de Dados:** Neo4j (AuraDB / Cypher)
* **Gerenciamento de Dependências:** Poetry

---

## Pré-requisitos

* **Python 3.11+** ([python.org](https://www.python.org/downloads/))
* **Poetry** ([python-poetry.org](https://python-poetry.org/docs/#installation)):
  ```bash
  pip install poetry
  ```
* Uma instância ativa do **Neo4j** (local via Neo4j Desktop/Docker ou na nuvem via Neo4j AuraDB).

---

## Instalação e Execução

1. **Clone o repositório:**
   ```bash
   git clone <URL_DO_REPOSITORIO>
   cd x4good
   ```

2. **Instale as dependências:**
   ```bash
   poetry install
   ```

3. **Configure as variáveis de ambiente:**
   Crie um arquivo `.env` na raiz do projeto a partir do `.env.example` e preencha com as credenciais do seu banco Neo4j:
   ```env
   NEO4J_URI=neo4j+s://...
   NEO4J_USERNAME=neo4j
   NEO4J_PASSWORD=sua_senha
   NEO4J_DATABASE=neo4j
   FLASK_SECRET_KEY=sua_chave_secreta
   ```

4. **Inicialize o esquema e os dados de exemplo no banco:**
   ```bash
   poetry run python -m database.init_db
   ```

5. **Execute a aplicação:**
   ```bash
   poetry run python run.py
   ```
   A aplicação (página + API) estará disponível em `http://127.0.0.1:5000`. Abra esse endereço no navegador para usar a interface.

---

## Estrutura do Projeto

```text
x4good/
├── app/
│   ├── __init__.py              # Factory da aplicação Flask
│   ├── db.py                    # Driver e gerenciamento de sessões Neo4j
│   ├── routes/                  # Blueprints e endpoints da aplicação
│   │   ├── main.py
│   │   ├── content.py
│   │   ├── users.py
│   │   └── recommendations.py
│   ├── templates/
│   │   └── index.html           # Página do X4Good
│   └── static/
│       ├── css/style.css        # Estilo
│       └── js/app.js            # Lógica da página (chama as rotas da API)
├── database/
│   ├── 01_constraints.cypher    # Constraints de unicidade e índices do grafo
│   ├── 02_seed.cypher           # Carga inicial idempotente (MERGE)
│   └── init_db.py               # Executor dos scripts Cypher
├── .env.example
├── pyproject.toml
└── run.py
```

---

## Endpoints Disponíveis (Preview)

* `GET /` — Página do X4Good (interface)
* `GET /status` — Status da aplicação e feed inicial (JSON)
* `POST /users/` — Criar usuário
* `GET /users/<busca>` — Buscar usuários pelo nome de usuário
* `PUT /users/<usuario>` — Editar perfil
* `POST /users/<alvo>/seguir`, `/deixar-de-seguir`, `/bloquear`, `/mutar` — Relacionamentos entre usuários
* `GET /content/posts` — Listagem de publicações com autor, comunidade e hashtags
* `GET /recommendations/friends/<user_id>` — Sugestão de conexões baseada em amigos em comum

*(Para detalhes sobre fluxo de contribuição e sincronização do banco entre os desenvolvedores, consulte o arquivo `CONTRIBUTING.md`.)*