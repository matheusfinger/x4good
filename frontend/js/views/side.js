// Coluna lateral: sugestões de amigos, comunidades e conteúdo.
import { caps, recFriends, recCommunities, recContent, friendly } from "../api.js";
import { session, rel } from "../store.js";
import { h, mount, pill } from "../ui.js";
import { followButton, userRow } from "./shared.js";

const section = (title, ...body) => h("section", { class: "card side-card" }, h("h2", null, title), body);
const soon = (text) => h("div", { class: "soon" }, pill("Em breve", "pill-soft"), h("span", { class: "muted small" }, text));

export function renderSide(ctx) {
  const side = document.getElementById("side");
  const s = session.get();
  if (!s) return side.replaceChildren();

  const friendsBody = h("div", { class: "list" }, h("p", { class: "muted small" }, "Carregando…"));
  const comBody = h("div", { class: "list" });
  const contBody = h("div", { class: "list" });
  mount(side,
    section("Quem seguir", friendsBody),
    section("Comunidades para você", comBody),
    section("Conteúdo para você", contBody));

  // ---- amigos (rota existente)
  (async () => {
    try {
      const all = await recFriends(s.id, ctx.signal);
      if (!ctx.alive()) return;
      const list = all.filter((u) => u.username !== s.username && !rel.has(s.username, "following", u.username) && !rel.has(s.username, "blocked", u.username));
      if (!list.length) return mount(friendsBody, h("p", { class: "muted small" }, "Sem sugestões por enquanto. Siga mais pessoas para descobrir conexões em comum."));
      mount(friendsBody, list.map((u) => {
        const row = userRow(u, s.username, {
          detail: u.mutual ? `${u.mutual} em comum` : "",
          action: followButton(u.username, s.username, { size: "sm", onChange: (on) => { if (on) row.classList.add("done"); } }),
        });
        return row;
      }));
    } catch (e) {
      if (e?.name === "AbortError" || !ctx.alive()) return;
      mount(friendsBody, h("p", { class: "muted small" }, friendly(e)));
    }
  })();

  // ---- comunidades (rota futura)
  if (!caps.recCommunities) mount(comBody, soon("Recomendações de comunidades chegam em breve."));
  else (async () => {
    try {
      const list = await recCommunities(s.id, ctx.signal);
      if (!ctx.alive()) return;
      mount(comBody, list.length
        ? list.map((c) => h("a", { class: "user-row-link side-link", href: `#/c/${encodeURIComponent(c.name)}` },
            h("strong", null, c.name), c.members ? h("span", { class: "muted small" }, `${c.members} em comum`) : null))
        : h("p", { class: "muted small" }, "Nenhuma sugestão por enquanto."));
    } catch (e) { if (e?.name !== "AbortError" && ctx.alive()) mount(comBody, h("p", { class: "muted small" }, friendly(e))); }
  })();

  // ---- conteúdo (rota futura)
  if (!caps.recContent) mount(contBody, soon("Posts recomendados chegam em breve."));
  else (async () => {
    try {
      const list = await recContent(s.id, ctx.signal);
      if (!ctx.alive()) return;
      mount(contBody, list.length
        ? list.map((p) => h("a", { class: "user-row-link side-link", href: `#/u/${encodeURIComponent(p.author)}` },
            h("span", { class: "side-snippet" }, p.content), h("span", { class: "muted small" }, `@${p.author}`)))
        : h("p", { class: "muted small" }, "Nenhuma sugestão por enquanto."));
    } catch (e) { if (e?.name !== "AbortError" && ctx.alive()) mount(contBody, h("p", { class: "muted small" }, friendly(e))); }
  })();
}
