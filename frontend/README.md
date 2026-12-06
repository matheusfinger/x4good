# X4Good – Front-end

Interface em **JS puro** (sem build, sem Node) para o backend Flask/Neo4j.
Fica toda nesta pasta e **não altera nenhum arquivo do backend**.

## Como rodar

```bash
# terminal 1 – backend real (na raiz do projeto)
poetry run python run.py            # http://127.0.0.1:5000

# terminal 2 – front-end
python frontend/serve.py            # http://127.0.0.1:8080
```

Abra **http://127.0.0.1:8080**. O `serve.py` entrega os arquivos estáticos e repassa
`/users`, `/content`, `/recommendations` (e `/api-status` → `GET /`) ao Flask, então não há CORS.
Variáveis opcionais: `BACKEND_URL` (padrão `http://127.0.0.1:5000`) e `FRONTEND_PORT` (padrão `8080`).

### Sem banco? Use o backend falso

```bash
python frontend/tools/mock_backend.py                  # rotas existentes + futuras
python frontend/tools/mock_backend.py --only-existing  # só o que o Flask tem hoje
python frontend/tools/mock_backend.py --break-posts    # GET /content/posts devolve 500
```

Ele guarda tudo em memória (não toca no Neo4j). Usuários de exemplo: `matheus`, `dupla`, `ana`, `bia.dev`, `carlos_g`.

## Telas

| Rota | O que faz |
|---|---|
| `#/entrar` | Entrar com `@usuário` (sem senha) ou criar conta |
| `#/` | Feed, compositor de post, sugestões laterais |
| `#/explorar` | Busca de pessoas, seguir / deixar de seguir |
| `#/u/<usuario>` | Perfil: editar (o próprio), seguir, silenciar, bloquear |
| `#/comunidades`, `#/c/<nome>` | Comunidades e feed filtrado |
| `#/tag/<hashtag>` | Feed filtrado por hashtag |

## Rotas "futuras" (preparadas, ligam sozinhas)

No carregamento, o front faz `OPTIONS` em cada rota abaixo. Se o Flask a expõe com o método esperado,
a funcionalidade é habilitada; senão aparece "Em breve". Para adotar outro contrato, edite só
[`js/config.js`](js/config.js) (rotas) e os normalizadores de [`js/api.js`](js/api.js).

| Funcionalidade | Rota assumida | Corpo |
|---|---|---|
| Criar post | `POST /content/posts` | `{nome_usuario, conteudo, comunidade?, hashtags[]}` |
| Listar comentários | `GET /content/posts/<id>/comments` | resposta: lista de `{id, author, content, created_at}` |
| Comentar | `POST /content/posts/<id>/comments` | `{nome_usuario, texto}` |
| Curtir | `POST /content/posts/<id>/curtir` | `{nome_usuario, reacao}`; pode devolver `{curtidas}` |
| Listar comunidades | `GET /content/communities` | lista de `{id, name}`; sem ela, deriva dos posts |
| Criar comunidade | `POST /content/communities` | `{nome_usuario, nome}` |
| Recomendar comunidades | `GET /recommendations/communities/<user_id>` | lista de `{id, name, membros_em_comum?}` |
| Recomendar conteúdo | `GET /recommendations/content/<user_id>` | lista de posts `{id, content, author}` |

Os posts podem trazer `likes` e `comments_count` para mostrar os contadores.
O front aceita chaves em PT ou EN (`nome_usuario`/`username`, `criado_em`/`created_at`, `autor`/`author`…).

## Limitações do backend atual (e como o front lida)

- **Sem "quem eu sigo"**: o estado de Seguir/Seguindo é guardado no navegador e corrigido pelas respostas.
- **Bloquear/silenciar não têm desfazer** e o backend não filtra o feed: o front oculta no cliente os posts dessas pessoas.
- **`GET /content/posts` provavelmente dá 500** por devolver `p.created_at` (tipo `DateTime` do Neo4j) sem converter.
  Correção no backend: `toString(p.created_at) AS created_at`. Enquanto isso, o feed mostra erro com "Tentar de novo".
- Erros de "não encontrado" vêm como 400 (o front trata como lista vazia / mensagem).
- `.env.example` usa `NEO4J_USER`, mas `db.py` lê `NEO4J_USERNAME`.
- O README principal cita `GET /users/` (não existe) e `CONTRIBUTING.md` (não existe).
