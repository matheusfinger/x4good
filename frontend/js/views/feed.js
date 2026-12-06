import { CONFIG } from "../config.js";
import { caps, listPosts, createPost, listComments, addComment, likePost, friendly } from "../api.js";
import { session, rel, likes } from "../store.js";
import { h, mount, avatar, relTime, fullDate, profileHref, skeleton, emptyState, errorState, busy, toast, toastError, pill } from "../ui.js";

// ------------------------------------------------------------------ card de post (usado também no perfil)
export function postCard(p, me) {
  const comments = { open: false, loaded: false, count: p.commentsCount };
  const liked = { on: likes.has(me, p.id), count: p.likes };

  const likeBtn = h("button", { type: "button", class: "act", "aria-pressed": String(liked.on) });
  const commentBtn = h("button", { type: "button", class: "act", "aria-expanded": "false" });
  const commentsBox = h("div", { class: "comments", hidden: true });

  const paintActions = () => {
    mount(likeBtn, h("span", { "aria-hidden": "true" }, liked.on ? "♥" : "♡"), h("span", null, String(liked.count)));
    likeBtn.classList.toggle("on", liked.on);
    likeBtn.setAttribute("aria-label", `Curtir (${liked.count})`);
    likeBtn.setAttribute("aria-pressed", String(liked.on));
    likeBtn.disabled = !caps.like || liked.on || !p.id;
    likeBtn.title = !caps.like ? "Curtidas estarão disponíveis em breve" : liked.on ? "Você curtiu" : "Curtir";
    mount(commentBtn, h("span", { "aria-hidden": "true" }, "💬"), h("span", null, String(comments.count)));
    commentBtn.setAttribute("aria-label", `Comentários (${comments.count})`);
    const canComment = caps.listComments || caps.addComment;
    commentBtn.disabled = !canComment || !p.id;
    commentBtn.title = canComment ? "Comentários" : "Comentários estarão disponíveis em breve";
  };
  paintActions();

  likeBtn.addEventListener("click", () => busy(likeBtn, async () => {
    try {
      const r = await likePost(p.id, me);
      likes.add(me, p.id);
      liked.on = true;
      const n = r && typeof r === "object" ? Number(r.curtidas ?? r.likes) : NaN;
      liked.count = Number.isFinite(n) ? n : liked.count + 1;
      paintActions();
    } catch (e) { toastError(e); }
  }));

  async function loadComments() {
    const list = h("div", { class: "comment-list" });
    const form = commentForm();
    mount(commentsBox, list, form);
    if (!caps.listComments) {
      if (!caps.addComment) mount(list, h("p", { class: "muted small" }, "Comentários em breve."));
      return;
    }
    mount(list, h("p", { class: "muted small" }, "Carregando…"));
    try {
      const items = await listComments(p.id);
      comments.count = Math.max(comments.count, items.length);
      paintActions();
      mount(list, items.length
        ? items.map((c) => h("div", { class: "comment" },
            avatar(c.author, c.author, "sm"),
            h("div", { class: "comment-body" },
              h("div", null, h("a", { class: "author", href: profileHref(c.author) }, `@${c.author}`), " ", h("time", { class: "muted small", title: fullDate(c.createdAt) }, relTime(c.createdAt))),
              h("p", null, c.content))))
        : h("p", { class: "muted small" }, "Seja a primeira pessoa a comentar."));
    } catch (e) {
      mount(list, h("p", { class: "form-error" }, friendly(e), " ",
        h("button", { type: "button", class: "link", onclick: loadComments }, "Tentar de novo")));
    }
  }

  function commentForm() {
    if (!caps.addComment) return h("span");
    const input = h("input", { type: "text", maxlength: 300, placeholder: "Escreva um comentário…", "aria-label": "Comentário" });
    const btn = h("button", { type: "submit", class: "btn btn-primary btn-sm" }, "Comentar");
    return h("form", {
      class: "comment-form", novalidate: true,
      onsubmit: (e) => {
        e.preventDefault();
        const text = input.value.trim();
        if (!text) return;
        busy(btn, async () => {
          try {
            await addComment(p.id, me, text);
            input.value = "";
            comments.count += 1;
            paintActions();
            await loadComments();
          } catch (er) { toastError(er); }
        });
      },
    }, input, btn);
  }

  commentBtn.addEventListener("click", () => {
    comments.open = !comments.open;
    commentsBox.hidden = !comments.open;
    commentBtn.setAttribute("aria-expanded", String(comments.open));
    if (comments.open && !comments.loaded) { comments.loaded = true; loadComments(); }
  });

  return h("article", { class: "card post" },
    h("header", { class: "post-head" },
      h("a", { href: profileHref(p.author), "aria-label": `Perfil de @${p.author}` }, avatar(p.author, p.author)),
      h("div", { class: "post-meta" },
        h("a", { class: "author", href: profileHref(p.author) }, `@${p.author || "desconhecido"}`),
        h("div", { class: "muted small" },
          h("time", { title: fullDate(p.createdAt) }, relTime(p.createdAt) || "sem data"),
          p.community && [" · ", h("a", { class: "pill pill-link", href: `#/c/${encodeURIComponent(p.community)}` }, p.community)]))),
    h("p", { class: "post-text" }, p.content),
    p.hashtags.length > 0 && h("div", { class: "tags" },
      p.hashtags.map((t) => h("a", { class: "tag", href: `#/tag/${encodeURIComponent(t)}` }, `#${t}`))),
    h("footer", { class: "post-actions" }, likeBtn, commentBtn),
    commentsBox);
}

// ------------------------------------------------------------------ composer
function composer(me, communities, onPosted) {
  if (!caps.createPost) {
    return h("div", { class: "card composer disabled" },
      h("div", { class: "composer-row" }, avatar(me.username, me.name),
        h("textarea", { disabled: true, rows: 2, placeholder: "Publicar estará disponível em breve…", "aria-label": "Nova publicação (indisponível)" })),
      h("div", { class: "composer-foot" }, pill("Em breve", "pill-soft"), h("span", { class: "muted small" }, "O backend ainda não tem a rota de criação de posts.")));
  }
  const ta = h("textarea", { rows: 3, maxlength: CONFIG.maxPostLength, placeholder: "O que está acontecendo? Use #hashtags", "aria-label": "Nova publicação" });
  const counter = h("span", { class: "muted small" }, `0/${CONFIG.maxPostLength}`);
  const select = communities.length
    ? h("select", { "aria-label": "Comunidade" }, h("option", { value: "" }, "Sem comunidade"), communities.map((c) => h("option", { value: c }, c)))
    : null;
  const btn = h("button", { type: "submit", class: "btn btn-primary", disabled: true }, "Publicar");
  ta.addEventListener("input", () => {
    counter.textContent = `${ta.value.length}/${CONFIG.maxPostLength}`;
    btn.disabled = !ta.value.trim();
  });
  return h("form", {
    class: "card composer", novalidate: true,
    onsubmit: (e) => {
      e.preventDefault();
      const text = ta.value.trim();
      if (!text) return;
      const tags = [...new Set([...text.matchAll(/#([\p{L}\p{N}_]+)/gu)].map((m) => m[1].toLowerCase()))];
      busy(btn, async () => {
        try {
          await createPost(me.username, text, select?.value, tags);
          ta.value = ""; counter.textContent = `0/${CONFIG.maxPostLength}`; btn.disabled = true;
          toast("Publicado!", "success");
          await onPosted();
        } catch (er) { toastError(er); }
      });
    },
  },
    h("div", { class: "composer-row" }, avatar(me.username, me.name), ta),
    h("div", { class: "composer-foot" }, select, counter, btn));
}

// ------------------------------------------------------------------ view
export async function feedView(ctx) {
  const app = document.getElementById("app");
  const me = session.get();
  const tag = ctx.params.tag?.replace(/^#/, "").toLowerCase();
  const community = ctx.params.name;
  document.title = (tag ? `#${tag}` : community || "Início") + " · X4Good";

  const list = h("div", { class: "stack" });
  const refreshBtn = h("button", { type: "button", class: "btn btn-ghost btn-sm", onclick: () => load() }, "↻ Atualizar");
  const title = tag ? `#${tag}` : community ? community : "Início";
  const header = h("div", { class: "page-head" },
    h("h1", null, title),
    refreshBtn);
  const filterBar = (tag || community) && h("div", { class: "filter-bar" },
    h("span", null, tag ? `Posts com #${tag}` : `Posts da comunidade ${community}`),
    h("a", { class: "btn btn-ghost btn-sm", href: "#/" }, "✕ Limpar filtro"));

  const composerHost = h("div");
  mount(app, header, filterBar, composerHost, list);

  let all = [];
  let shown = CONFIG.pageSize;

  const visible = () => all.filter((p) => {
    if (rel.hidden(me.username, p.author)) return false;
    if (tag && !p.hashtags.some((t) => t.toLowerCase() === tag)) return false;
    if (community && p.community !== community) return false;
    return true;
  });

  function drawList() {
    const v = visible();
    if (!v.length) {
      const hiddenCount = all.length - v.length;
      return mount(list, tag || community
        ? emptyState("∅", "Nada por aqui", "Nenhuma publicação com esse filtro.", h("a", { class: "btn btn-primary", href: "#/" }, "Ver tudo"))
        : emptyState("✦", "Ainda não há publicações", hiddenCount > 0 ? "Só havia posts de pessoas que você bloqueou ou silenciou." : "Quando alguém publicar, vai aparecer aqui."));
    }
    const notice = all.degraded && h("div", { class: "filter-bar notice", role: "status" },
      h("span", null, "Versão simplificada: o backend não conseguiu listar os posts completos (erro em /content/posts), então datas, hashtags e comunidades ficam de fora."));
    const more = v.length > shown && h("button", { type: "button", class: "btn btn-ghost btn-block", onclick: () => { shown += CONFIG.pageSize; drawList(); } }, `Mostrar mais (${v.length - shown})`);
    mount(list, notice, v.slice(0, shown).map((p) => postCard(p, me.username)), more);
  }

  function drawComposer() {
    const communities = [...new Set(all.map((p) => p.community).filter(Boolean))];
    mount(composerHost, composer(me, communities, load));
  }

  async function load() {
    refreshBtn.disabled = true;
    if (!all.length) mount(list, skeleton(), skeleton(2));
    try {
      const posts = await listPosts(ctx.signal);
      if (!ctx.alive()) return;
      all = posts;
      shown = Math.max(shown, CONFIG.pageSize);
      drawComposer();
      drawList();
    } catch (e) {
      if (e?.name === "AbortError" || !ctx.alive()) return;
      drawComposer();
      mount(list, errorState(e, () => load()));
    } finally {
      refreshBtn.disabled = false;
    }
  }
  await load();
}
