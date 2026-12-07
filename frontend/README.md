# X4Good – Front-end simples

Página única em HTML + CSS + JS puro (sem build, sem Node). Usa só as rotas de `app/routes/users.py`.

## Como rodar

```bash
# terminal 1 – backend (na raiz do projeto)
poetry run python run.py            # http://127.0.0.1:5000

# terminal 2 – front-end
python frontend/serve.py            # http://127.0.0.1:8080
```

Abra **http://127.0.0.1:8080**. O `serve.py` entrega os arquivos e repassa `/users` ao Flask (assim não há problema de CORS).

Sem banco? `python frontend/tools/mock_backend.py --only-existing` sobe um backend falso na porta 5000.

## Arquivos

| Arquivo | O que tem |
|---|---|
| `index.html` | A página: tela de entrada e tela do usuário |
| `css/styles.css` | Estilo |
| `js/app.js` | Toda a lógica (cerca de 140 linhas, comentada) |

## O que cada botão faz

| Tela | Rota do `users.py` |
|---|---|
| Criar conta | `POST /users/` |
| Entrar | `GET /users/<nome>` (confere se o usuário existe; não há senha) |
| Buscar pessoas | `GET /users/<busca>` |
| Seguir | `POST /users/<alvo>/seguir` → `FOLLOWS` (e `AMIGO_DE` se os dois se seguem) |
| Deixar de seguir | `POST /users/<alvo>/deixar-de-seguir` |
| Silenciar | `POST /users/<alvo>/mutar` → `SILENCIOU` (com `motivo` opcional) |
| Bloquear | `POST /users/<alvo>/bloquear` → `BLOQUEOU` (com `motivo` opcional) |
| Editar meu perfil | `PUT /users/<meu_usuario>` |
| Ver publicações | `GET /content/posts` (já existe no backend) |
| Publicar | `POST /content/posts` (ainda é TODO no `content.py`; o front avisa que não está implementado) |

A mensagem devolvida pelo servidor (sucesso ou erro) aparece no aviso no topo da página.

## Publicações: o que mudar quando o backend estiver pronto

Tudo está na seção `PUBLICAÇÕES` do `js/app.js`:

- `ROTA_PUBLICACOES`: a rota (hoje `/content/posts`).
- `montarCorpoPublicacao()`: o JSON enviado ao publicar (hoje `{nome_usuario, conteudo, hashtags[]}`).
- `lerPublicacao()`: de quais campos da resposta a tela lê autor, texto, data, comunidade e hashtags (hoje `author`, `content`, `created_at`, `community`, `hashtags`).
