const $ = (id) => document.getElementById(id);
const USUARIO_ATUAL = document.body.dataset.usuario || "";

// ---------- Utilidades ----------

function formatarDataBr(isoStr, comHora = false) {
  if (!isoStr) return "";
  const dt = new Date(isoStr);
  if (Number.isNaN(dt.getTime())) return isoStr;

  const data = dt.toLocaleDateString("pt-BR");
  if (!comHora) return data;

  const hora = dt.toLocaleTimeString("pt-BR", {
    hour: "2-digit",
    minute: "2-digit",
  });
  return `${data} às ${hora}`;
}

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

function mostrarMensagem(texto, ok = true) {
  const aviso = $("aviso");
  if (!aviso) {
    alert(texto);
    return;
  }
  aviso.textContent = texto;
  aviso.className = ok ? "aviso sucesso" : "aviso erro";
  aviso.hidden = false;
}

// ---------- Ações do Dashboard (Posts, Comentários, Comunidades e Eventos) ----------

async function curtirPost(postId) {
  const { ok, dados } = await chamar("POST", `/posts/${postId}/curtir`, {
    nome_usuario: USUARIO_ATUAL,
  });
  if (ok) {
    const span = $(`curtidas-${postId}`);
    if (span) span.textContent = Number(span.textContent) + 1;
  } else {
    mostrarMensagem(dados.erro || "Erro ao curtir.", false);
  }
}

async function compartilharPost(postId) {
  const { ok, dados } = await chamar("POST", `/posts/${postId}/compartilhar`, {
    nome_usuario: USUARIO_ATUAL,
  });
  if (ok) {
    const span = $(`compartilhamentos-${postId}`);
    if (span) span.textContent = Number(span.textContent) + 1;
    mostrarMensagem(dados.mensagem || "Publicação compartilhada!", true);
  } else {
    mostrarMensagem(dados.erro || "Erro ao compartilhar.", false);
  }
}

async function carregarComentarios(postId) {
  const lista = $(`lista-comentarios-${postId}`);
  if (!lista) return;

  const { ok, dados } = await chamar("GET", `/posts/${postId}/comentarios`);
  if (!ok) return;

  lista.innerHTML = dados.length
    ? dados
        .map(
          (c) =>
            `<li><strong>@${c.autor}:</strong> ${c.conteudo} <small>(${formatarDataBr(c.data_criacao, true)})</small></li>`
        )
        .join("")
    : "<li><em>Nenhum comentário ainda.</em></li>";
  lista.hidden = false;
}

async function enviarComentario(event, postId) {
  event.preventDefault();
  const input = $(`input-comentario-${postId}`);
  const conteudo = input.value.trim();
  if (!conteudo) return;

  const { ok, dados } = await chamar("POST", `/posts/${postId}/comentarios`, {
    nome_usuario: USUARIO_ATUAL,
    conteudo,
  });

  if (ok) {
    input.value = "";
    const span = $(`comentarios-count-${postId}`);
    if (span) span.textContent = Number(span.textContent) + 1;
    carregarComentarios(postId);
  } else {
    mostrarMensagem(dados.erro || "Erro ao comentar.", false);
  }
}

async function entrarComunidade(comunidadeId) {
  const { ok, dados } = await chamar("POST", `/comunidades/${comunidadeId}/entrar`, {
    nome_usuario: USUARIO_ATUAL,
  });
  mostrarMensagem(dados.mensagem || dados.erro, ok);
}

async function participarEvento(eventoId) {
  const { ok, dados } = await chamar("POST", `/eventos/${eventoId}/participar`, {
    nome_usuario: USUARIO_ATUAL,
    status: "confirmado",
  });
  mostrarMensagem(dados.mensagem || dados.erro, ok);
}

// ---------- Página: Criar Publicação (criar_post.html) ----------

const checkboxAnuncio = $("eh_anuncio");
const camposAnuncio = $("campos-anuncio");

if (checkboxAnuncio && camposAnuncio) {
  checkboxAnuncio.addEventListener("change", () => {
    camposAnuncio.hidden = !checkboxAnuncio.checked;
  });
}

const formCriarPost = $("form-criar-post");
if (formCriarPost) {
  formCriarPost.addEventListener("submit", async (e) => {
    e.preventDefault();

    const hashtags = $("hashtags").value
      .split(",")
      .map((t) => t.trim().replace(/^#/, ""))
      .filter(Boolean);

    const marcados = $("marcados").value
      .split(",")
      .map((u) => u.trim().replace(/^@/, ""))
      .filter(Boolean);

    const midiaUrl = $("midia_url").value.trim();
    const midias = midiaUrl ? [{ url: midiaUrl, tipo: $("midia_tipo").value }] : [];

    const payload = {
      nome_usuario: USUARIO_ATUAL,
      conteudo: $("conteudo").value.trim(),
      visibilidade: $("visibilidade").value,
      idioma: $("idioma").value,
      topico: $("topico").value.trim() || null,
      comunidade_id: $("comunidade_id").value || null,
      hashtags,
      marcados,
      midias,
      eh_anuncio: checkboxAnuncio ? checkboxAnuncio.checked : false,
      titulo: $("anuncio_titulo").value.trim(),
      url_destino: $("anuncio_url").value.trim(),
      topico_alvo: $("anuncio_topico").value.trim(),
      expira_em: $("anuncio_expira").value || null,
    };

    const { ok, dados } = await chamar("POST", "/posts/", payload);
    if (ok) {
      window.location.href = "/dashboard";
    } else {
      mostrarMensagem(dados.erro || "Erro ao criar publicação.", false);
    }
  });
}

// ---------- Página: Perfil e Busca de Usuários (perfil.html) ----------

async function acaoUsuario(alvo, acao) {
  const motivoInput = $("motivo-acao");
  const corpo = { nome_usuario: USUARIO_ATUAL };

  if (acao === "seguir") corpo.origem = "perfil";
  if ((acao === "mutar" || acao === "bloquear") && motivoInput && motivoInput.value.trim()) {
    corpo.motivo = motivoInput.value.trim();
  }

  const { ok, dados } = await chamar("POST", `/users/${encodeURIComponent(alvo)}/${acao}`, corpo);
  if (ok) {
    window.location.reload();
  } else {
    mostrarMensagem(dados.erro || "Erro ao executar ação.", false);
  }
}

const formEditarPerfil = $("form-editar-perfil");
if (formEditarPerfil) {
  formEditarPerfil.addEventListener("submit", async (e) => {
    e.preventDefault();
    const nomeNovo = $("editar-nome").value.trim();
    const usuarioNovo = $("editar-usuario").value.trim().replace(/^@/, "");

    const { ok, dados } = await chamar("PUT", `/users/${encodeURIComponent(USUARIO_ATUAL)}`, {
      nome_novo: nomeNovo,
      nome_usuario_novo: usuarioNovo,
    });

    if (ok) {
      const destino = usuarioNovo || USUARIO_ATUAL;
      window.location.href = `/perfil/${encodeURIComponent(destino)}`;
    } else {
      mostrarMensagem(dados.erro || "Erro ao atualizar perfil.", false);
    }
  });
}

const formBuscarUsuarios = $("form-buscar-usuarios");
if (formBuscarUsuarios) {
  formBuscarUsuarios.addEventListener("submit", async (e) => {
    e.preventDefault();
    const termo = $("busca-usuario").value.trim();
    const lista = $("lista-usuarios-encontrados");
    lista.innerHTML = "";

    const { ok, dados } = await chamar("GET", `/users/${encodeURIComponent(termo)}`);
    if (!ok) {
      mostrarMensagem(dados.erro || "Nenhum usuário encontrado.", false);
      return;
    }

    dados.usuarios.forEach((u) => {
      const li = document.createElement("li");
      li.innerHTML = `<a href="/perfil/${encodeURIComponent(u.nome_usuario)}"><strong>${u.nome}</strong> (@${u.nome_usuario})</a>`;
      lista.appendChild(li);
    });
  });
}

// ---------- Página: Comunidades (comunidades.html) ----------

const formCriarComunidade = $("form-criar-comunidade");
if (formCriarComunidade) {
  formCriarComunidade.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      nome_usuario: USUARIO_ATUAL,
      nome: $("com-nome").value.trim(),
      descricao: $("com-descricao").value.trim(),
      icone_url: $("com-icone").value.trim(),
      privada: $("com-privada").checked,
    };

    const { ok, dados } = await chamar("POST", "/comunidades/", payload);
    if (ok) {
      window.location.reload();
    } else {
      mostrarMensagem(dados.erro || "Erro ao criar comunidade.", false);
    }
  });
}

const formFiltrarComunidades = $("form-filtrar-comunidades");
if (formFiltrarComunidades) {
  formFiltrarComunidades.addEventListener("submit", (e) => {
    e.preventDefault();
    const termo = $("filtro-comunidade").value.trim();
    window.location.href = termo
      ? `/comunidades/painel?busca=${encodeURIComponent(termo)}`
      : "/comunidades/painel";
  });
}

async function entrarComunidadeEAtualizar(comunidadeId) {
  const { ok, dados } = await chamar("POST", `/comunidades/${comunidadeId}/entrar`, {
    nome_usuario: USUARIO_ATUAL,
  });
  if (ok) {
    window.location.reload();
  } else {
    mostrarMensagem(dados.erro || "Erro ao entrar na comunidade.", false);
  }
}

async function sairComunidade(comunidadeId) {
  const { ok, dados } = await chamar("DELETE", `/comunidades/${comunidadeId}/sair`, {
    nome_usuario: USUARIO_ATUAL,
  });
  if (ok) {
    window.location.reload();
  } else {
    mostrarMensagem(dados.erro || "Erro ao sair da comunidade.", false);
  }
}

async function verPostsComunidade(comunidadeId, nomeComunidade) {
  const secao = $("secao-posts-comunidade");
  const titulo = $("titulo-posts-comunidade");
  const lista = $("lista-posts-comunidade");

  const { ok, dados } = await chamar("GET", `/comunidades/${comunidadeId}/posts`);
  if (!ok) {
    mostrarMensagem("Não foi possível carregar as publicações da comunidade.", false);
    return;
  }

  titulo.textContent = `Publicações em ${nomeComunidade}`;
  lista.innerHTML = dados.length
    ? dados
        .map(
          (p) => `
            <li>
              <article>
                <header>
                  <a href="/perfil/${encodeURIComponent(p.autor)}"><strong>@${p.autor}</strong></a>
                  ${p.topico ? `<span>• Tópico: <strong>${p.topico}</strong></span>` : ""}
                  <small>(${p.data_criacao})</small>
                </header>
                <p>${p.conteudo}</p>
                <footer>
                  <small>Curtidas: ${p.total_curtidas} | Comentários: ${p.total_comentarios}</small>
                </footer>
              </article>
            </li>`
        )
        .join("")
    : "<li><em>Nenhuma publicação nesta comunidade ainda.</em></li>";

  secao.hidden = false;
  secao.scrollIntoView({ behavior: "smooth" });
}

// ---------- Página: Eventos (eventos.html) ----------

const formCriarEvento = $("form-criar-evento");
if (formCriarEvento) {
  formCriarEvento.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      nome_usuario: USUARIO_ATUAL,
      nome: $("evt-nome").value.trim(),
      data_evento: $("evt-data").value,
      imagem_url: $("evt-imagem").value.trim(),
      link_transmissao: $("evt-transmissao").value.trim(),
      link_calendario: $("evt-calendario").value.trim(),
      comunidade_id: $("evt-comunidade").value || null,
    };

    const { ok, dados } = await chamar("POST", "/eventos/", payload);
    if (ok) {
      window.location.reload();
    } else {
      mostrarMensagem(dados.erro || "Erro ao criar evento.", false);
    }
  });
}

async function participarEventoEAtualizar(eventoId, status = "confirmado") {
  const { ok, dados } = await chamar("POST", `/eventos/${eventoId}/participar`, {
    nome_usuario: USUARIO_ATUAL,
    status,
  });
  if (ok) {
    window.location.reload();
  } else {
    mostrarMensagem(dados.erro || "Erro ao confirmar participação.", false);
  }
}

async function cancelarParticipacaoEvento(eventoId) {
  const { ok, dados } = await chamar("DELETE", `/eventos/${eventoId}/participar`, {
    nome_usuario: USUARIO_ATUAL,
  });
  if (ok) {
    window.location.reload();
  } else {
    mostrarMensagem(dados.erro || "Erro ao cancelar participação.", false);
  }
}

function alternarSecao(id) {
  const el = $(id);
  if (el) {
    el.hidden = !el.hidden;
  }
}