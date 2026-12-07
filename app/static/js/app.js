// Front-end simples do X4Good: usa só as rotas de app/routes/users.py
//   POST /users/                         criar usuário
//   GET  /users/<busca>                  buscar usuários
//   PUT  /users/<usuario>                editar perfil
//   POST /users/<alvo>/seguir            seguir (cria FOLLOWS e, se for mútuo, AMIGO_DE)
//   POST /users/<alvo>/deixar-de-seguir  deixar de seguir
//   POST /users/<alvo>/bloquear          bloquear (BLOQUEOU)
//   POST /users/<alvo>/mutar             silenciar (SILENCIOU)
// e as de app/routes/content.py (ver a seção PUBLICAÇÕES, mais abaixo)

const $ = (id) => document.getElementById(id);

// O "usuário logado" fica guardado no navegador (não há senha nem login real).
let eu = localStorage.getItem("usuario");

// ---------- utilitários ----------

// Chama o backend e devolve { ok, dados }. Nunca lança erro.
async function chamar(metodo, caminho, corpo) {
  try {
    const resposta = await fetch(caminho, {
      method: metodo,
      headers: { "Content-Type": "application/json" },
      body: corpo ? JSON.stringify(corpo) : undefined,
    });
    const dados = await resposta.json().catch(() => ({}));
    if (resposta.status === 502) {
      return { ok: false, dados: { erro: "Backend desligado. Rode: python run.py" } };
    }
    return { ok: resposta.ok, dados, status: resposta.status };
  } catch {
    return { ok: false, dados: { erro: "Não foi possível falar com o servidor." } };
  }
}

// Mostra a mensagem do servidor ("mensagem" = sucesso, "erro" = falha).
function avisar(dados, ok) {
  const aviso = $("aviso");
  aviso.textContent = dados.mensagem || dados.erro || (ok ? "Pronto!" : "Algo deu errado.");
  aviso.className = ok ? "ok" : "erro";
  aviso.hidden = false;
}

// Troca entre a tela de entrada e a tela do usuário logado.
function desenharTela() {
  const logado = Boolean(eu);
  $("tela-entrada").hidden = logado;
  $("tela-usuario").hidden = !logado;
  $("topo-usuario").hidden = !logado;
  $("nome-eu").textContent = eu ? "@" + eu : "";
}

function entrar(usuario) {
  eu = usuario;
  localStorage.setItem("usuario", usuario);
  $("aviso").hidden = true;
  desenharTela();
  carregarPublicacoes();
}

// ---------- entrar e criar conta ----------

$("form-entrar").onsubmit = async (e) => {
  e.preventDefault();
  const nome = $("entrar-usuario").value.trim().replace(/^@/, "");
  // A busca do backend é "contém"; aqui exigimos o nome exato.
  const { ok, dados } = await chamar("GET", "/users/" + encodeURIComponent(nome));
  const achou = ok && dados.usuarios.some((u) => u.nome_usuario === nome);
  if (achou) return entrar(nome);
  avisar({ erro: ok ? "Usuário não encontrado." : dados.erro }, false);
};

$("form-criar").onsubmit = async (e) => {
  e.preventDefault();
  const nomeUsuario = $("criar-usuario").value.trim().replace(/^@/, "");
  const { ok, dados } = await chamar("POST", "/users/", {
    nome_usuario: nomeUsuario,
    nome: $("criar-nome").value.trim(),
  });
  if (ok) return entrar(nomeUsuario);
  avisar(dados, false);
};

$("btn-sair").onclick = () => {
  localStorage.removeItem("usuario");
  eu = null;
  $("resultados").replaceChildren();
  $("publicacoes").replaceChildren();
  desenharTela();
};

// ---------- buscar e relacionar ----------

$("form-buscar").onsubmit = async (e) => {
  e.preventDefault();
  const { ok, dados } = await chamar("GET", "/users/" + encodeURIComponent($("busca").value.trim()));
  $("aviso").hidden = true;
  const lista = $("resultados");
  lista.replaceChildren();
  if (!ok) return avisar(dados, false);
  dados.usuarios.forEach((u) => lista.append(linhaUsuario(u)));
};

// Cria um <li> com o nome da pessoa e os botões de ação.
function linhaUsuario(u) {
  const li = document.createElement("li");
  const texto = document.createElement("span");
  texto.textContent = `${u.nome} (@${u.nome_usuario})`;
  li.append(texto);

  if (u.nome_usuario === eu) return li; // não mostra ações para si mesmo

  const acoes = [
    ["Seguir", "seguir", () => ({ origem: "busca" })],
    ["Deixar de seguir", "deixar-de-seguir", () => ({})],
    ["Silenciar", "mutar", () => ({ motivo: $("motivo").value })],
    ["Bloquear", "bloquear", () => ({ motivo: $("motivo").value })],
  ];
  acoes.forEach(([rotulo, rota, extra]) => {
    const botao = document.createElement("button");
    botao.textContent = rotulo;
    botao.className = rota === "bloquear" ? "perigo" : "secundario";
    botao.onclick = async () => {
      const corpo = { nome_usuario: eu, ...extra() };
      const { ok, dados } = await chamar("POST", `/users/${encodeURIComponent(u.nome_usuario)}/${rota}`, corpo);
      avisar(dados, ok);
    };
    li.append(botao);
  });
  return li;
}

// ---------- editar perfil ----------

$("form-editar").onsubmit = async (e) => {
  e.preventDefault();
  const nomeNovo = $("editar-nome").value.trim();
  const usuarioNovo = $("editar-usuario").value.trim().replace(/^@/, "");
  const { ok, dados } = await chamar("PUT", "/users/" + encodeURIComponent(eu), {
    nome_novo: nomeNovo,
    nome_usuario_novo: usuarioNovo,
  });
  if (ok && usuarioNovo) entrar(usuarioNovo); // o nome de usuário mudou: atualiza o logado
  avisar(dados, ok);
  if (ok) e.target.reset();
};

// ---------- PUBLICAÇÕES ----------
// Listar já existe no backend. Criar ainda é TODO em content.py: quando ele for implementado,
// só é preciso conferir o que está nesta seção (rotas, corpo enviado e nomes dos campos lidos).

const ROTA_PUBLICACOES = "/content/posts"; // GET lista, POST cria

// Corpo enviado ao criar uma publicação. AJUSTAR aqui se o backend usar outros nomes.
function montarCorpoPublicacao(conteudo, hashtags) {
  return { nome_usuario: eu, conteudo, hashtags };
}

// Converte uma publicação do backend para os nomes usados na tela.
// O GET atual devolve: id, content, created_at, author, community, hashtags.
function lerPublicacao(p) {
  return {
    autor: p.author || p.autor,
    conteudo: p.content || p.conteudo,
    data: p.created_at || p.criado_em,
    comunidade: p.community || p.comunidade,
    hashtags: p.hashtags || [],
  };
}

async function carregarPublicacoes() {
  const { ok, dados } = await chamar("GET", ROTA_PUBLICACOES);
  const lista = $("publicacoes");
  lista.replaceChildren();
  if (!ok) return avisar({ erro: "Não foi possível carregar as publicações. " + (dados.erro || "") }, false);
  const posts = Array.isArray(dados) ? dados : dados.posts || [];
  if (!posts.length) {
    const vazio = document.createElement("li");
    vazio.textContent = "Nenhuma publicação ainda.";
    lista.append(vazio);
  }
  posts.map(lerPublicacao).forEach((p) => lista.append(linhaPublicacao(p)));
}

// Cria um <li> com autor, data, texto e hashtags.
function linhaPublicacao(p) {
  const li = document.createElement("li");
  li.className = "publicacao";
  const cabecalho = document.createElement("div");
  const autor = document.createElement("span");
  autor.className = "autor";
  autor.textContent = "@" + p.autor;
  const data = document.createElement("span");
  data.className = "data";
  data.textContent = p.data ? "  ·  " + new Date(p.data).toLocaleString("pt-BR") : "";
  cabecalho.append(autor, data);
  const texto = document.createElement("p");
  texto.textContent = p.conteudo;
  li.append(cabecalho, texto);
  const marcas = p.hashtags.map((t) => "#" + t);
  if (p.comunidade) marcas.unshift("em " + p.comunidade);
  if (marcas.length) {
    const tags = document.createElement("div");
    tags.className = "tags";
    tags.textContent = marcas.join("  ");
    li.append(tags);
  }
  return li;
}

$("form-publicar").onsubmit = async (e) => {
  e.preventDefault();
  const hashtags = $("pub-hashtags").value
    .split(",")
    .map((t) => t.trim().replace(/^#/, ""))
    .filter(Boolean);
  const { ok, dados, status } = await chamar(
    "POST", ROTA_PUBLICACOES, montarCorpoPublicacao($("pub-conteudo").value.trim(), hashtags));
  if (status === 404 || status === 405) {
    return avisar({ erro: "Criar publicação ainda não foi implementado no backend (content.py)." }, false);
  }
  avisar(dados, ok);
  if (ok) {
    e.target.reset();
    carregarPublicacoes();
  }
};

$("btn-atualizar").onclick = carregarPublicacoes;

// ---------- início ----------
desenharTela();
if (eu) carregarPublicacoes();
