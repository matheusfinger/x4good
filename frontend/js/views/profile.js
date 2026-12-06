import { CONFIG } from "../config.js";
import { findUser, listPosts, updateUser, block, mute, friendly, ApiError } from "../api.js";
import { session, rel } from "../store.js";
import { h, mount, avatar, monthYear, skeleton, emptyState, errorState, openDialog, confirmDialog, toast, toastError, busy, pill } from "../ui.js";
import { go } from "../router.js";
import { refreshChrome } from "../chrome.js";
import { followButton } from "./shared.js";
import { postCard } from "./feed.js";

export async function profileView(ctx) {
  const app = document.getElementById("app");
  const meSession = session.get();
  const me = meSession.username;
  const username = ctx.params.name || me;
  const isMe = username === me;
  document.title = `@${username} · X4Good`;

  mount(app, skeleton(2), skeleton(3));
  let user;
  try {
    user = await findUser(username, ctx.signal);
  } catch (e) {
    if (e?.name === "AbortError" || !ctx.alive()) return;
    return mount(app, errorState(e, () => profileView(ctx)));
  }
  if (!ctx.alive()) return;
  if (!user) {
    return mount(app, emptyState("?", "Usuário não encontrado", `Não existe @${username} no X4Good.`,
      h("a", { class: "btn btn-primary", href: "#/explorar" }, "Buscar pessoas")));
  }

  const postsHost = h("div", { class: "stack" });
  const head = h("div", { class: "card profile" });
  mount(app, head, h("h2", { class: "section-title" }, isMe ? "Suas publicações" : "Publicações"), postsHost);

  function drawHead() {
    const blocked = rel.has(me, "blocked", username);
    const muted = rel.has(me, "muted", username);
    const friend = rel.has(me, "friends", username);
    const actions = [];
    if (isMe) {
      actions.push(
        h("button", { type: "button", class: "btn btn-ghost", onclick: editProfile }, "Editar perfil"),
        h("button", { type: "button", class: "btn btn-ghost", onclick: logout }, "Sair"));
    } else if (!blocked) {
      actions.push(
        followButton(username, me, { onChange: (on) => { if (!on) rel.set(me, "friends", username, false); drawHead(); } }),
        h("button", { type: "button", class: "btn btn-ghost", onclick: () => restrict("mutar") }, muted ? "Silenciado" : "Silenciar"),
        h("button", { type: "button", class: "btn btn-ghost btn-danger-text", onclick: () => restrict("bloquear") }, "Bloquear"));
    }
    mount(head,
      h("div", { class: "profile-top" },
        avatar(user.username, user.name, "xl"),
        h("div", { class: "profile-id" },
          h("h1", null, user.name || user.username),
          h("p", { class: "muted" }, `@${user.username}`),
          h("div", { class: "badges" },
            isMe && pill("Você", "pill-soft"),
            friend && pill("Amigos", "pill-ok"),
            muted && pill("Silenciado", "pill-warn"),
            blocked && pill("Bloqueado", "pill-danger")))),
      user.createdAt && monthYear(user.createdAt) && h("p", { class: "muted small" }, `Membro desde ${monthYear(user.createdAt)}`),
      h("div", { class: "profile-actions" }, actions),
      blocked && h("p", { class: "muted small" }, "Você bloqueou esta pessoa. As publicações dela ficam ocultas para você."));
  }
  drawHead();

  // -------------------------------------------------- ações
  async function restrict(kind) {
    const isBlock = kind === "bloquear";
    const motivo = h("input", { type: "text", maxlength: 120, placeholder: "Motivo (opcional)", "aria-label": "Motivo" });
    const ok = await confirmDialog({
      title: isBlock ? `Bloquear @${username}?` : `Silenciar @${username}?`,
      text: isBlock
        ? "As publicações dessa pessoa serão ocultadas para você. Por enquanto não é possível desfazer pelo app."
        : "As publicações dessa pessoa serão ocultadas do seu feed. Por enquanto não é possível desfazer pelo app.",
      confirmLabel: isBlock ? "Bloquear" : "Silenciar",
      danger: isBlock,
      extra: h("div", { class: "form" }, motivo),
    });
    if (!ok) return;
    try {
      await (isBlock ? block : mute)(username, me, motivo.value.trim() || undefined);
      rel.set(me, isBlock ? "blocked" : "muted", username, true);
      toast(isBlock ? `@${username} foi bloqueado` : `@${username} foi silenciado`, "success");
      drawHead();
      drawPosts();
    } catch (e) { toastError(e); }
  }

  function logout() {
    session.clear();
    refreshChrome();
    toast("Você saiu.");
    go("#/entrar");
  }

  function editProfile() {
    const name = h("input", { id: "e-name", type: "text", maxlength: CONFIG.maxNameLength, value: user.name });
    const uname = h("input", { id: "e-user", type: "text", maxlength: 30, value: user.username, autocapitalize: "none", spellcheck: "false" });
    const err = h("p", { class: "form-error", role: "alert", hidden: true });
    const body = h("div", { class: "form" },
      h("label", { for: "e-name" }, "Nome"), name,
      h("label", { for: "e-user" }, "Usuário"), h("div", { class: "input-prefix" }, h("span", { "aria-hidden": "true" }, "@"), uname), err);
    openDialog({
      title: "Editar perfil",
      body,
      actions: [
        { label: "Cancelar" },
        {
          label: "Salvar", kind: "primary",
          onClick: async () => {
            err.hidden = true;
            const newName = name.value.trim();
            const newUser = uname.value.trim().replace(/^@/, "");
            if (!newName) { err.textContent = "O nome não pode ficar vazio."; err.hidden = false; return false; }
            if (newUser !== user.username && !CONFIG.usernameRe.test(newUser)) {
              err.textContent = "Usuário: 3 a 30 caracteres, apenas letras, números, ponto, hífen e _.";
              err.hidden = false; return false;
            }
            const patch = {};
            if (newName !== user.name) patch.name = newName;
            if (newUser !== user.username) patch.username = newUser;
            if (!Object.keys(patch).length) return true;
            try {
              await updateUser(user.username, patch);
            } catch (e) {
              err.textContent = e instanceof ApiError && e.kind === "client" ? e.message : friendly(e);
              err.hidden = false; return false;
            }
            const old = user.username;
            session.rename(old, { ...(patch.name && { name: patch.name }), ...(patch.username && { username: patch.username }) });
            refreshChrome();
            toast("Perfil atualizado!", "success");
            if (patch.username) go(`#/u/${encodeURIComponent(patch.username)}`, { replace: true });
            else { user = { ...user, name: patch.name || user.name }; drawHead(); }
            return true;
          },
        },
      ],
    });
  }

  // -------------------------------------------------- publicações do usuário
  let posts = [];
  function drawPosts() {
    if (rel.has(me, "blocked", username)) return mount(postsHost, emptyState("⛔", "Pessoa bloqueada", "As publicações estão ocultas."));
    const mine = posts.filter((p) => p.author === username);
    if (!mine.length) return mount(postsHost, emptyState("✦", "Sem publicações", isMe ? "Quando você publicar, vai aparecer aqui." : "Essa pessoa ainda não publicou nada."));
    mount(postsHost, mine.map((p) => postCard(p, me)));
  }
  async function loadPosts() {
    mount(postsHost, skeleton(2));
    try {
      posts = await listPosts(ctx.signal);
      if (!ctx.alive()) return;
      drawPosts();
    } catch (e) {
      if (e?.name === "AbortError" || !ctx.alive()) return;
      mount(postsHost, errorState(e, loadPosts));
    }
  }
  await loadPosts();
}
