// Peças reutilizadas por várias telas: botão de seguir e linha de usuário.
import { follow, unfollow, ApiError } from "../api.js";
import { rel } from "../store.js";
import { h, avatar, profileHref, busy, toast, toastError, pill } from "../ui.js";

/** Botão Seguir/Seguindo. O backend não informa quem já seguimos, então o estado é local + sincronizado pelas respostas. */
export function followButton(target, me, { size = "md", onChange } = {}) {
  let following = rel.has(me, "following", target);
  const btn = h("button", { type: "button", class: `btn btn-sm-${size}` });
  const paint = () => {
    btn.textContent = following ? "Seguindo" : "Seguir";
    btn.className = `btn ${following ? "btn-ghost is-following" : "btn-primary"}${size === "sm" ? " btn-sm" : ""}`;
    btn.title = following ? `Deixar de seguir @${target}` : `Seguir @${target}`;
    btn.setAttribute("aria-label", btn.title);
    btn.setAttribute("aria-pressed", String(following));
  };
  paint();
  btn.addEventListener("click", () => busy(btn, async () => {
    try {
      if (following) {
        await unfollow(target, me);
        following = false;
        rel.set(me, "following", target, false);
        rel.set(me, "friends", target, false);
        toast(`Você deixou de seguir @${target}`);
      } else {
        const r = await follow(target, me);
        following = true;
        rel.set(me, "following", target, true);
        const msg = (r && r.mensagem) || "";
        if (/amig/i.test(msg)) {
          rel.set(me, "friends", target, true);
          toast(`Você e @${target} agora são amigos!`, "success");
        } else toast(`Você começou a seguir @${target}`, "success");
      }
      paint();
      onChange?.(following);
    } catch (e) {
      // "Você não segue esse usuário": o estado local estava desatualizado
      if (following && e instanceof ApiError && e.kind === "client" && /não segue/i.test(e.message)) {
        following = false;
        rel.set(me, "following", target, false);
        paint();
        onChange?.(false);
        return toast("Você já não seguia essa pessoa.");
      }
      toastError(e);
    }
  }));
  return btn;
}

/** Linha de usuário: avatar, nome, @usuário, detalhe e ação. */
export function userRow(user, me, { detail, action } = {}) {
  const isMe = user.username === me;
  return h("div", { class: "user-row" },
    h("a", { href: profileHref(user.username), class: "user-row-link" },
      avatar(user.username, user.name),
      h("div", { class: "user-row-text" },
        h("strong", null, user.name || user.username),
        h("span", { class: "muted small" }, `@${user.username}`, detail ? ` · ${detail}` : ""))),
    isMe ? pill("Você", "pill-soft")
      : rel.has(me, "blocked", user.username) ? pill("Bloqueado", "pill-danger")
      : action);
}
