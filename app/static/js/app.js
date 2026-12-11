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

async function alternarCompartilhamento(postId, botao) {
  const jaCompartilhou = botao.dataset.compartilhado === "true";
  const metodo = jaCompartilhou ? "DELETE" : "POST";

  botao.disabled = true;
  const { ok, dados } = await chamar(metodo, `/posts/${postId}/compartilhar`, {
    nome_usuario: USUARIO_ATUAL,
  });
  botao.disabled = false;

  if (!ok) {
    mostrarMensagem(dados.erro || "Erro ao atualizar compartilhamento.", false);
    return;
  }

  const span = $(`compartilhamentos-${postId}`);
  const atual = span ? Number(span.textContent) : 0;

  if (jaCompartilhou) {
    botao.dataset.compartilhado = "false";
    botao.textContent = "Compartilhar";
    botao.classList.replace("btn-secondary", "btn-outline-secondary");
    if (span) span.textContent = Math.max(0, atual - 1);
  } else {
    botao.dataset.compartilhado = "true";
    botao.textContent = "Compartilhado";
    botao.classList.replace("btn-outline-secondary", "btn-secondary");
    if (span) span.textContent = atual + 1;
  }
}

function renderizarItemComentario(c, postId, postAutor) {
  const podeExcluir = c.autor === USUARIO_ATUAL || postAutor === USUARIO_ATUAL;
  const botaoExcluir = podeExcluir
    ? `<button type="button" class="btn btn-link text-danger btn-sm p-0 text-decoration-none" onclick="excluirComentario('${c.id}', '${postId}')">Excluir</button>`
    : "";

  return `
    <li class="list-group-item px-0 py-2 d-flex justify-content-between align-items-start gap-2" data-comentario-id="${c.id}">
      <div>
        <a href="/perfil/${encodeURIComponent(c.autor)}" class="fw-semibold text-decoration-none">@${c.autor}</a>:
        <span>${c.conteudo}</span>
        <small class="text-muted d-block">${formatarDataBr(c.data_criacao, true)}</small>
      </div>
      ${botaoExcluir}
    </li>`;
}

async function carregarComentarios(postId) {
  const lista = $(`lista-comentarios-${postId}`);
  if (!lista) return;

  const { ok, dados } = await chamar("GET", `/posts/${postId}/comentarios`);
  if (!ok) return;

  const card = document.querySelector(`article[data-post-id="${postId}"]`);
  const linkAutor = card ? card.querySelector("header a") : null;
  const postAutor = linkAutor ? linkAutor.textContent.trim().replace(/^@/, "") : "";

  lista.innerHTML = dados.length
    ? dados.map((c) => renderizarItemComentario(c, postId, postAutor)).join("")
    : `<li class="list-group-item px-0 py-2 text-muted"><em>Nenhum comentário ainda.</em></li>`;
  lista.hidden = false;
}

async function excluirComentario(comentarioId, postId) {
  if (!confirm("Excluir este comentário?")) return;

  const { ok, dados } = await chamar("DELETE", `/posts/comentarios/${encodeURIComponent(comentarioId)}`, {
    nome_usuario: USUARIO_ATUAL,
  });

  if (!ok) {
    mostrarMensagem(dados.erro || "Erro ao excluir comentário.", false);
    return;
  }

  const item = document.querySelector(`li[data-comentario-id="${comentarioId}"]`);
  if (item) item.remove();

  const contador = $(`comentarios-count-${postId}`);
  if (contador) {
    const atual = parseInt(contador.textContent, 10) || 0;
    contador.textContent = Math.max(0, atual - 1);
  }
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

    // Impede que cliques repetidos criem a mesma publicação várias vezes
    const botao = formCriarPost.querySelector('button[type="submit"]');
    if (botao.disabled) return;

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
      topico: $("topico").value.trim() || null,
      comunidade_id: $("comunidade_id").value || null,
      localizacao: lerLocalizacaoFormulario("post"),
      hashtags,
      marcados,
      midias,
      eh_anuncio: checkboxAnuncio ? checkboxAnuncio.checked : false,
      titulo: $("anuncio_titulo").value.trim(),
      url_destino: $("anuncio_url").value.trim(),
      topico_alvo: $("anuncio_topico").value.trim(),
      expira_em: $("anuncio_expira").value || null,
    };

    botao.disabled = true;
    botao.textContent = "Publicando...";

    const { ok, dados } = await chamar("POST", "/posts/", payload);
    if (ok) {
      window.location.href = "/dashboard";
    } else {
      botao.disabled = false;
      botao.textContent = "Publicar";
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
      const usuarioDestino = dados.usuario?.nome_usuario || usuarioNovo || USUARIO_ATUAL;
      window.location.href = `/perfil/${encodeURIComponent(usuarioDestino)}`;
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
      localizacao: lerLocalizacaoFormulario("com"),
      privada: $("com-privada").checked,
    };

    const { ok, dados } = await chamar("POST", "/comunidades/", payload);
    if (ok) {
      window.location.href = "/comunidades";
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
      localizacao: lerLocalizacaoFormulario("evt"),
      comunidade_id: $("evt-comunidade").value || null,
    };

    const { ok, dados } = await chamar("POST", "/eventos/", payload);
    if (ok) {
      window.location.href = "/eventos";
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

// ---------- Localização (Sugestões por GPS + Neo4j) ----------

function lerLocalizacaoFormulario(prefixo) {
  const nome = $(`${prefixo}-local-nome`)?.value.trim();
  if (!nome) return null;

  const cidadeCompleta = $(`${prefixo}-local-cidade`)?.value.trim() || "";
  const [cidade, estado = ""] = cidadeCompleta.split("-").map((s) => s.trim());
  const lat = $(`${prefixo}-local-lat`)?.value;
  const lon = $(`${prefixo}-local-lon`)?.value;

  return {
    nome,
    cidade,
    estado,
    latitude: lat !== "" ? Number(lat) : null,
    longitude: lon !== "" ? Number(lon) : null,
  };
}

function selecionarSugestaoLocal(prefixo, nome, cidade, lat, lon) {
  $(`${prefixo}-local-nome`).value = nome;
  $(`${prefixo}-local-cidade`).value = cidade;
  $(`${prefixo}-local-lat`).value = lat ?? "";
  $(`${prefixo}-local-lon`).value = lon ?? "";
  $(`${prefixo}-local-sugestoes`).innerHTML = "";
}

async function sugerirLocalAtual(prefixo) {
  const box = $(`${prefixo}-local-sugestoes`);
  if (!navigator.geolocation) {
    mostrarMensagem("Seu navegador não suporta geolocalização.", false);
    return;
  }

  box.innerHTML = "<small>Buscando locais próximos...</small>";

  navigator.geolocation.getCurrentPosition(
    async (pos) => {
      const lat = pos.coords.latitude;
      const lon = pos.coords.longitude;
      const sugestoes = [];

      // 1. Locais já cadastrados no Neo4j próximos ao usuário
      const { ok, dados } = await chamar("GET", `/locais/sugerir?lat=${lat}&lon=${lon}`);
      if (ok && Array.isArray(dados)) {
        dados.forEach((loc) => {
          const cidadeFmt = loc.estado ? `${loc.cidade} - ${loc.estado}` : loc.cidade || "";
          sugestoes.push({
            origem: `X4Good (${loc.distancia_m}m)`,
            nome: loc.nome,
            cidade: cidadeFmt,
            lat: loc.latitude,
            lon: loc.longitude,
          });
        });
      }

      // 2. Endereço/ponto atual via OpenStreetMap (gratuito, sem API key)
      try {
        const resp = await fetch(
          `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${lat}&lon=${lon}`
        );
        if (resp.ok) {
          const geo = await resp.json();
          const addr = geo.address || {};
          const nomeLugar =
            geo.name || addr.suburb || addr.neighbourhood || addr.road || "Localização atual";
          const cidade = addr.city || addr.town || addr.village || "";
          const uf = addr.state || "";
          const cidadeFmt = cidade && uf ? `${cidade} - ${uf}` : cidade;

          sugestoes.push({
            origem: "GPS atual",
            nome: nomeLugar,
            cidade: cidadeFmt,
            lat,
            lon,
          });
        }
      } catch {
        // Segue apenas com as sugestões do Neo4j se offline
      }

      if (!sugestoes.length) {
        box.innerHTML = "<small>Nenhuma sugestão encontrada. Digite o nome do local acima.</small>";
        return;
      }

      box.innerHTML = sugestoes
        .map(
          (s) => `
            <button type="button" class="secundario"
              onclick="selecionarSugestaoLocal('${prefixo}', '${s.nome.replace(/'/g, "\\'")}', '${s.cidade.replace(/'/g, "\\'")}', ${s.lat}, ${s.lon})">
              📍 ${s.nome} ${s.cidade ? `(${s.cidade})` : ""} — <small>${s.origem}</small>
            </button>`
        )
        .join(" ");
    },
    () => {
      box.innerHTML = "";
      mostrarMensagem("Permissão de localização negada ou indisponível.", false);
    }
  );
}

// ---------- Localização (Autocomplete ao digitar: Neo4j + OpenStreetMap) ----------

let gpsUsuario = null;
if (navigator.geolocation) {
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      gpsUsuario = { lat: pos.coords.latitude, lon: pos.coords.longitude };
    },
    () => {} // Se o usuário recusar o GPS, a busca por texto continua funcionando normalmente
  );
}

function lerLocalizacaoFormulario(prefixo) {
  const nome = $(`${prefixo}-local-nome`)?.value.trim();
  if (!nome) return null;

  const cidadeCompleta = $(`${prefixo}-local-cidade`)?.value.trim() || "";
  const [cidade, estado = ""] = cidadeCompleta.split("-").map((s) => s.trim());
  const lat = $(`${prefixo}-local-lat`)?.value;
  const lon = $(`${prefixo}-local-lon`)?.value;

  return {
    nome,
    cidade,
    estado,
    latitude: lat !== "" ? Number(lat) : null,
    longitude: lon !== "" ? Number(lon) : null,
  };
}

function selecionarSugestaoLocal(prefixo, nome, cidade, lat, lon) {
  $(`${prefixo}-local-nome`).value = nome;
  $(`${prefixo}-local-cidade`).value = cidade;
  $(`${prefixo}-local-lat`).value = lat ?? "";
  $(`${prefixo}-local-lon`).value = lon ?? "";
  $(`${prefixo}-local-sugestoes`).innerHTML =
    lat != null && lon != null
      ? `<small>✓ Coordenadas vinculadas (${Number(lat).toFixed(4)}, ${Number(lon).toFixed(4)})</small>`
      : "";
}

async function buscarSugestoesLocal(prefixo, termo) {
  const box = $(`${prefixo}-local-sugestoes`);
  if (!box) return;

  if (termo.length < 3) {
    box.innerHTML = "";
    return;
  }

  box.innerHTML = "<small>Buscando...</small>";
  const sugestoes = [];

  // 1. Locais já cadastrados no X4Good (Neo4j)
  const { ok, dados } = await chamar("GET", `/locais/sugerir?q=${encodeURIComponent(termo)}`);
  if (ok && Array.isArray(dados)) {
    dados.forEach((loc) => {
      const cidadeFmt = loc.estado ? `${loc.cidade} - ${loc.estado}` : loc.cidade || "";
      sugestoes.push({
        origem: "X4Good",
        nome: loc.nome,
        cidade: cidadeFmt,
        lat: loc.latitude,
        lon: loc.longitude,
      });
    });
  }

  // 2. Busca no OpenStreetMap (priorizando o Brasil e a região do usuário, se houver GPS)
  try {
    let url = `https://nominatim.openstreetmap.org/search?format=jsonv2&addressdetails=1&countrycodes=br&limit=5&q=${encodeURIComponent(termo)}`;
    if (gpsUsuario) {
      const d = 0.5; // ~50 km ao redor do usuário como preferência
      url += `&viewbox=${gpsUsuario.lon - d},${gpsUsuario.lat + d},${gpsUsuario.lon + d},${gpsUsuario.lat - d}`;
    }

    const resp = await fetch(url);
    if (resp.ok) {
      const lugares = await resp.json();
      lugares.forEach((item) => {
        const addr = item.address || {};
        const nomeLugar = item.name || item.display_name.split(",")[0].trim();
        const cidade = addr.city || addr.town || addr.village || addr.municipality || "";
        const uf = addr.state || "";
        const cidadeFmt = cidade && uf ? `${cidade} - ${uf}` : cidade;

        sugestoes.push({
          origem: "Mapa",
          nome: nomeLugar,
          cidade: cidadeFmt,
          lat: Number(item.lat),
          lon: Number(item.lon),
        });
      });
    }
  } catch {
    // Mantém apenas as sugestões do Neo4j se estiver sem internet externa
  }

  if (!sugestoes.length) {
    box.innerHTML = "<small>Nenhuma sugestão encontrada.</small>";
    return;
  }

  box.innerHTML = sugestoes
    .map(
      (s) => `
        <div>
          <button type="button" class="secundario"
            onclick="selecionarSugestaoLocal('${prefixo}', '${s.nome.replace(/'/g, "\\'")}', '${s.cidade.replace(/'/g, "\\'")}', ${s.lat}, ${s.lon})">
            📍 <strong>${s.nome}</strong> ${s.cidade ? `(${s.cidade})` : ""} — <small>${s.origem}</small>
          </button>
        </div>`
    )
    .join("");
}

["post", "com", "evt"].forEach((prefixo) => {
  const inputNome = $(`${prefixo}-local-nome`);
  if (!inputNome) return;

  let timer = null;
  inputNome.addEventListener("input", () => {
    // Limpa coordenadas antigas caso o usuário edite o texto manualmente depois de selecionar
    $(`${prefixo}-local-lat`).value = "";
    $(`${prefixo}-local-lon`).value = "";

    clearTimeout(timer);
    const termo = inputNome.value.trim();
    timer = setTimeout(() => buscarSugestoesLocal(prefixo, termo), 400);
  });
});

async function removerDispositivo(deviceId) {
  const { ok, dados } = await chamar(
    "DELETE",
    `/users/${encodeURIComponent(USUARIO_ATUAL)}/dispositivos/${encodeURIComponent(deviceId)}`
  );
  if (ok) {
    window.location.reload();
  } else {
    mostrarMensagem(dados.erro || "Erro ao desconectar dispositivo.", false);
  }
}

// ---------- Paginação do Feed (Carregar 5 por vez com anúncios intercalados) ----------

function renderizarItemFeed(post) {
  const anuncioTag = post.eh_anuncio
    ? ` <span class="badge bg-warning text-dark ms-1">Patrocinado</span>`
    : "";
  const comunidadeTag = post.comunidade
    ? `<div class="small text-muted">em ${post.comunidade}</div>`
    : "";

  const classeComp = post.eu_compartilhei ? "btn-secondary" : "btn-outline-secondary";
  const textoComp = post.eu_compartilhei ? "Compartilhado" : "Compartilhar";
  const flagComp = post.eu_compartilhei ? "true" : "false";

  const botoesAutorHtml =
  post.autor === USUARIO_ATUAL
    ? `<a href="/posts/${encodeURIComponent(post.id)}/editar" class="btn btn-outline-secondary">Editar</a>
        <button type="button" class="btn btn-outline-danger" onclick="excluirPost('${post.id}')">Excluir</button>`
    : "";

  let localHtml = "";
  if (post.local_nome) {
    const cidadeTxt = post.local_cidade ? ` (${post.local_cidade})` : "";
    if (post.local_lat != null && post.local_lon != null) {
      localHtml = `<div>📍 <a href="https://www.google.com/maps/search/?api=1&query=${post.local_lat},${post.local_lon}" target="_blank" class="text-decoration-none">${post.local_nome}${cidadeTxt}</a></div>`;
    } else {
      localHtml = `<div>📍 ${post.local_nome}${cidadeTxt}</div>`;
    }
  }

  const topicoPrefixo = post.topico ? `<strong>${post.topico}</strong> - ` : "";
  const tituloAnuncio = post.titulo_anuncio ? `<h3 class="h5 fw-bold">${post.titulo_anuncio}</h3>` : "";
  const linkDestino = post.url_destino
    ? `<p><a href="${post.url_destino}" target="_blank" class="btn btn-sm btn-outline-primary">Saiba mais</a></p>`
    : "";

  const midiasHtml =
    post.midias && post.midias.length
      ? `<div class="mb-3 d-flex flex-wrap gap-2">${post.midias
          .map((m) =>
            m.tipo === "mp4"
              ? `<video src="${m.url}" controls class="rounded border" style="max-width: 100%; max-height: 360px;"></video>`
              : `<img src="${m.url}" alt="Mídia da publicação" class="img-fluid rounded border" style="max-height: 360px;">`
          )
          .join("")}</div>`
      : "";

  const hashtagsHtml =
    post.hashtags && post.hashtags.length
      ? `<div class="mb-2">${post.hashtags
          .map((t) => `<span class="badge bg-light text-primary border me-1">#${t}</span>`)
          .join("")}</div>`
      : "";

  const marcadosHtml =
    post.marcados && post.marcados.length
      ? `<p class="small text-muted mb-2">Marcados: ${post.marcados
          .map((m) => `<span class="fw-semibold">@${m}</span>`)
          .join(" ")}</p>`
      : "";

  const compartilhadoHtml = post.compartilhado_por
    ? `<div class="small text-muted border-bottom pb-2 mb-2">
         🔁 Compartilhado por <a href="/perfil/${encodeURIComponent(post.compartilhado_por)}" class="fw-semibold text-decoration-none">@${post.compartilhado_por}</a>
       </div>`
    : "";
      
  return `
    <li class="mb-3">
      <article class="card shadow-sm ${post.eh_anuncio ? "border-warning" : ""}" data-post-id="${post.id}">
        <div class="card-body">
          ${compartilhadoHtml}
          <header class="d-flex justify-content-between align-items-start gap-3 bg-transparent border-0 p-0 mb-3">
            <div>
              <a href="/perfil/${encodeURIComponent(post.autor)}" class="fw-bold text-decoration-none">@${post.autor}</a>
              ${anuncioTag}
              ${comunidadeTag}
            </div>
            <div class="text-end small text-muted">
              ${localHtml}
              <div>${topicoPrefixo}<span>${formatarDataBr(post.data_criacao, true)}</span></div>
            </div>
          </header>

          ${tituloAnuncio}
          <p class="card-text">${post.conteudo}</p>
          ${linkDestino}
          ${midiasHtml}
          ${hashtagsHtml}
          ${marcadosHtml}

          <footer class="border-top pt-2 mt-3">
            <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
              <small class="text-muted">
                Curtidas: <strong id="curtidas-${post.id}">${post.total_curtidas}</strong> •
                Comentários: <strong id="comentarios-count-${post.id}">${post.total_comentarios}</strong> •
                Compartilhamentos: <strong id="compartilhamentos-${post.id}">${post.total_compartilhamentos}</strong>
              </small>

              <div class="btn-group btn-group-sm" role="group">
                <button type="button" class="btn btn-outline-primary" onclick="curtirPost('${post.id}')">Curtir</button>
                <button type="button" class="btn ${classeComp}" data-compartilhado="${flagComp}" onclick="alternarCompartilhamento('${post.id}', this)">${textoComp}</button>
                <button type="button" class="btn btn-outline-secondary" onclick="carregarComentarios('${post.id}')">Ver comentários</button>
                ${botoesAutorHtml}
              </div>
            </div>

            <form class="input-group input-group-sm" onsubmit="enviarComentario(event, '${post.id}')">
              <input id="input-comentario-${post.id}" class="form-control" placeholder="Escreva um comentário..." required>
              <button type="submit" class="btn btn-primary">Comentar</button>
            </form>

            <ul id="lista-comentarios-${post.id}" class="list-group list-group-flush mt-2 small" hidden></ul>
          </footer>
        </div>
      </article>
    </li>`;
}

async function carregarMaisPosts() {
  const btn = $("btn-carregar-mais");
  const lista = $("lista-posts");
  if (!btn || !lista) return;

  const offset = Number(btn.dataset.offset || 0);
  btn.disabled = true;
  btn.textContent = "Carregando...";

  const { ok, dados } = await chamar("GET", `/dashboard/mais-posts?offset=${offset}`);
  if (!ok) {
    btn.disabled = false;
    btn.textContent = "Carregar mais publicações";
    mostrarMensagem(dados.erro || "Erro ao carregar mais publicações.", false);
    return;
  }

  lista.insertAdjacentHTML("beforeend", dados.posts.map(renderizarItemFeed).join(""));

  if (dados.tem_mais) {
    btn.dataset.offset = dados.proximo_offset;
    btn.disabled = false;
    btn.textContent = "Carregar mais publicações";
  } else {
    btn.remove();
  }
}

async function seguirSugestao(alvoUsername, botao) {
  botao.disabled = true;
  const { ok, dados } = await chamar(
    "POST",
    `/users/${encodeURIComponent(alvoUsername)}/seguir`,
    { nome_usuario: USUARIO_ATUAL, origem: "sugestao" }
  );
  if (ok) {
    botao.textContent = "Seguindo";
  } else {
    botao.disabled = false;
    mostrarMensagem(dados.erro || "Não foi possível seguir o usuário.", false);
  }
}

// ---------- Paginação de Comunidades (Minhas + Recomendadas) ----------

function renderizarCardComunidade(com, ehRecomendada) {
  const privadaTag = com.privada
    ? ` <span class="badge bg-secondary-subtle text-secondary-emphasis ms-1">Privada</span>`
    : "";
  const adminTag =
    com.meu_papel === "admin"
      ? ` <span class="badge bg-primary-subtle text-primary-emphasis ms-1">Administrador</span>`
      : "";
  const descHtml = com.descricao
    ? `<p class="small text-muted mb-0 mt-1">${com.descricao}</p>`
    : "";
  const localTxt = com.local_nome
    ? ` • 📍 ${com.local_nome}${com.local_cidade ? ` (${com.local_cidade})` : ""}`
    : "";

  const infoSeguidos = ehRecomendada
    ? `${com.seguidos_membros} seguido(s) participa(m) • `
    : "";

  return `
    <li class="list-group-item px-0 py-3">
      <div class="d-flex flex-wrap justify-content-between align-items-start gap-2">
        <div>
          <a href="/comunidades/${encodeURIComponent(com.id)}/painel" class="fw-bold text-decoration-none">
            ${com.nome}
          </a>
          ${privadaTag}
          ${adminTag}
        </div>
        <small class="text-muted">${infoSeguidos}${com.total_membros} membro(s)${localTxt}</small>
      </div>
      ${descHtml}
    </li>`;
}

async function carregarMaisMinhasComunidades() {
  const btn = $("btn-mais-minhas");
  const lista = $("lista-minhas-comunidades");
  if (!btn || !lista) return;

  const offset = Number(btn.dataset.offset || 0);
  const textoOriginal = btn.textContent;
  btn.disabled = true;
  btn.textContent = "Carregando...";

  const { ok, dados } = await chamar("GET", `/comunidades/mais-minhas?offset=${offset}`);
  if (!ok) {
    btn.disabled = false;
    btn.textContent = textoOriginal;
    mostrarMensagem(dados.erro || "Erro ao carregar mais comunidades.", false);
    return;
  }

  lista.insertAdjacentHTML(
    "beforeend",
    dados.comunidades.map((c) => renderizarCardComunidade(c, false)).join("")
  );

  if (dados.tem_mais) {
    btn.dataset.offset = dados.proximo_offset;
    btn.disabled = false;
    btn.textContent = textoOriginal;
  } else {
    btn.remove();
  }
}

async function carregarMaisRecomendadasComunidades() {
  const btn = $("btn-mais-recomendadas");
  const lista = $("lista-recomendadas-comunidades");
  if (!btn || !lista) return;

  const offset = Number(btn.dataset.offset || 0);
  const textoOriginal = btn.textContent;
  btn.disabled = true;
  btn.textContent = "Carregando...";

  const { ok, dados } = await chamar("GET", `/comunidades/mais-recomendadas?offset=${offset}`);
  if (!ok) {
    btn.disabled = false;
    btn.textContent = textoOriginal;
    mostrarMensagem(dados.erro || "Erro ao carregar mais recomendações.", false);
    return;
  }

  lista.insertAdjacentHTML(
    "beforeend",
    dados.comunidades.map((c) => renderizarCardComunidade(c, true)).join("")
  );

  if (dados.tem_mais) {
    btn.dataset.offset = dados.proximo_offset;
    btn.disabled = false;
    btn.textContent = textoOriginal;
  } else {
    btn.remove();
  }
}

// ---------- Paginação de Eventos (Meus + Recomendados) ----------

function renderizarCardEvento(evt, ehRecomendado) {
  let papelTag = "";
  if (!ehRecomendado) {
    if (evt.sou_organizador) {
      papelTag = ` <span class="badge bg-primary-subtle text-primary-emphasis ms-1">Organizador</span>`;
    } else if (evt.meu_status) {
      const statusCap = evt.meu_status.charAt(0).toUpperCase() + evt.meu_status.slice(1);
      papelTag = ` <span class="badge bg-success-subtle text-success-emphasis ms-1">${statusCap}</span>`;
    }
  }

  const descHtml = evt.descricao
    ? `<p class="small text-muted mb-1 mt-1">${evt.descricao}</p>`
    : "";

  let motivoHtml = "";
  if (ehRecomendado) {
    if (evt.amigos_interessados > 0) {
      motivoHtml = `${evt.amigos_interessados} seguido(s) vai(vão) participar • `;
    } else if (evt.da_minha_comunidade > 0 && evt.comunidade_nome) {
      motivoHtml = `Da comunidade ${evt.comunidade_nome} • `;
    }
  } else if (evt.comunidade_nome) {
    motivoHtml = ` • Comunidade: ${evt.comunidade_nome}`;
  }

  let localHtml = "";
  if (evt.local_nome) {
    localHtml = ` • 📍 ${evt.local_nome}${evt.local_cidade ? ` (${evt.local_cidade})` : ""}`;
  } else if (evt.link_transmissao) {
    localHtml = ` • 🌐 Evento online`;
  }

  const infoRodape = ehRecomendado
    ? `${motivoHtml}${evt.total_confirmados} confirmado(s)${localHtml}`
    : `${evt.total_confirmados} confirmado(s)${motivoHtml}${localHtml}`;

  return `
    <li class="list-group-item px-0 py-3">
      <div class="d-flex flex-wrap justify-content-between align-items-start gap-2">
        <div>
          <a href="/eventos/${encodeURIComponent(evt.id)}/painel" class="fw-bold text-decoration-none">
            ${evt.nome}
          </a>
          ${papelTag}
        </div>
        <small class="text-muted fw-semibold">${formatarDataBr(evt.data_evento, true)}</small>
      </div>
      ${descHtml}
      <small class="text-muted d-block mt-1">${infoRodape}</small>
    </li>`;
}

async function carregarMaisMeusEventos() {
  const btn = $("btn-mais-meus-eventos");
  const lista = $("lista-meus-eventos");
  if (!btn || !lista) return;

  const offset = Number(btn.dataset.offset || 0);
  const textoOriginal = btn.textContent;
  btn.disabled = true;
  btn.textContent = "Carregando...";

  const { ok, dados } = await chamar("GET", `/eventos/mais-meus?offset=${offset}`);
  if (!ok) {
    btn.disabled = false;
    btn.textContent = textoOriginal;
    mostrarMensagem(dados.erro || "Erro ao carregar mais eventos.", false);
    return;
  }

  lista.insertAdjacentHTML(
    "beforeend",
    dados.eventos.map((e) => renderizarCardEvento(e, false)).join("")
  );

  if (dados.tem_mais) {
    btn.dataset.offset = dados.proximo_offset;
    btn.disabled = false;
    btn.textContent = textoOriginal;
  } else {
    btn.remove();
  }
}

async function carregarMaisRecomendadosEventos() {
  const btn = $("btn-mais-recomendados-eventos");
  const lista = $("lista-recomendados-eventos");
  if (!btn || !lista) return;

  const offset = Number(btn.dataset.offset || 0);
  const textoOriginal = btn.textContent;
  btn.disabled = true;
  btn.textContent = "Carregando...";

  const { ok, dados } = await chamar("GET", `/eventos/mais-recomendados?offset=${offset}`);
  if (!ok) {
    btn.disabled = false;
    btn.textContent = textoOriginal;
    mostrarMensagem(dados.erro || "Erro ao carregar mais recomendações.", false);
    return;
  }

  lista.insertAdjacentHTML(
    "beforeend",
    dados.eventos.map((e) => renderizarCardEvento(e, true)).join("")
  );

  if (dados.tem_mais) {
    btn.dataset.offset = dados.proximo_offset;
    btn.disabled = false;
    btn.textContent = textoOriginal;
  } else {
    btn.remove();
  }
}

// ---------- Editar e Excluir Publicação ----------

const formEditarPost = $("form-editar-post");
if (formEditarPost) {
  formEditarPost.addEventListener("submit", async (e) => {
    e.preventDefault();
    const postId = formEditarPost.dataset.postId;
    const hashtags = $("edit-hashtags")
      .value.split(",")
      .map((t) => t.trim())
      .filter(Boolean);

    const payload = {
      nome_usuario: USUARIO_ATUAL,
      conteudo: $("edit-conteudo").value.trim(),
      topico: $("edit-topico").value.trim(),
      hashtags,
      visibilidade: $("edit-visibilidade").value,
    };

    const { ok, dados } = await chamar("PUT", `/posts/${encodeURIComponent(postId)}`, payload);
    if (ok) {
      window.location.href = "/dashboard";
    } else {
      mostrarMensagem(dados.erro || "Erro ao atualizar publicação.", false);
    }
  });
}

async function excluirPost(postId) {
  if (!confirm("Tem certeza que deseja excluir esta publicação?")) return;

  const { ok, dados } = await chamar("DELETE", `/posts/${encodeURIComponent(postId)}`, {
    nome_usuario: USUARIO_ATUAL,
  });

  if (!ok) {
    mostrarMensagem(dados.erro || "Erro ao excluir publicação.", false);
    return;
  }

  const card = document.querySelector(`article[data-post-id="${postId}"]`);
  const itemLista = card ? card.closest("li") : null;
  if (itemLista) {
    itemLista.remove();
  }
  mostrarMensagem("Publicação excluída com sucesso.", true);
}

// ---------- Editar e Excluir Comunidade ----------

const formEditarComunidade = $("form-editar-comunidade");
if (formEditarComunidade) {
  formEditarComunidade.addEventListener("submit", async (e) => {
    e.preventDefault();
    const comunidadeId = formEditarComunidade.dataset.comunidadeId;
    const payload = {
      nome_usuario: USUARIO_ATUAL,
      nome: $("com-nome").value.trim(),
      descricao: $("com-descricao").value.trim(),
      icone_url: $("com-icone").value.trim(),
      localizacao: lerLocalizacaoFormulario("com"),
      privada: $("com-privada").checked,
    };

    const { ok, dados } = await chamar("PUT", `/comunidades/${encodeURIComponent(comunidadeId)}`, payload);
    if (ok) {
      window.location.href = `/comunidades/${encodeURIComponent(comunidadeId)}/painel`;
    } else {
      mostrarMensagem(dados.erro || "Erro ao atualizar comunidade.", false);
    }
  });
}

async function excluirComunidade(comunidadeId) {
  if (!confirm("Tem certeza que deseja excluir esta comunidade e todas as publicações internas dela?")) return;

  const { ok, dados } = await chamar("DELETE", `/comunidades/${encodeURIComponent(comunidadeId)}`, {
    nome_usuario: USUARIO_ATUAL,
  });

  if (ok) {
    window.location.href = "/comunidades";
  } else {
    mostrarMensagem(dados.erro || "Erro ao excluir comunidade.", false);
  }
}

// ---------- Editar e Excluir Evento ----------

const formEditarEvento = $("form-editar-evento");
if (formEditarEvento) {
  formEditarEvento.addEventListener("submit", async (e) => {
    e.preventDefault();
    const eventoId = formEditarEvento.dataset.eventoId;
    const campoDesc = $("evt-descricao");
    const payload = {
      nome_usuario: USUARIO_ATUAL,
      nome: $("evt-nome").value.trim(),
      descricao: campoDesc ? campoDesc.value.trim() : "",
      data_evento: $("evt-data").value,
      comunidade_id: $("evt-comunidade").value,
      localizacao: lerLocalizacaoFormulario("evt"),
      link_transmissao: $("evt-transmissao").value.trim(),
      link_calendario: $("evt-calendario").value.trim(),
      imagem_url: $("evt-imagem").value.trim(),
    };

    const { ok, dados } = await chamar("PUT", `/eventos/${encodeURIComponent(eventoId)}`, payload);
    if (ok) {
      window.location.href = `/eventos/${encodeURIComponent(eventoId)}/painel`;
    } else {
      mostrarMensagem(dados.erro || "Erro ao atualizar evento.", false);
    }
  });
}

async function excluirEvento(eventoId) {
  if (!confirm("Tem certeza que deseja excluir este evento?")) return;

  const { ok, dados } = await chamar("DELETE", `/eventos/${encodeURIComponent(eventoId)}`, {
    nome_usuario: USUARIO_ATUAL,
  });

  if (ok) {
    window.location.href = "/eventos";
  } else {
    mostrarMensagem(dados.erro || "Erro ao excluir evento.", false);
  }
}

async function descompartilharPost(postId) {
  const { ok, dados } = await chamar("DELETE", `/posts/${postId}/compartilhar`, {
    nome_usuario: USUARIO_ATUAL,
  });
  if (ok) {
    const span = $(`compartilhamentos-${postId}`);
    if (span) span.textContent = Math.max(0, Number(span.textContent) - 1);
    mostrarMensagem(dados.mensagem || "Compartilhamento desfeito.", true);
  } else {
    mostrarMensagem(dados.erro || "Erro ao desfazer compartilhamento.", false);
  }
}