import { caps, listCommunities, listPosts, createCommunity, friendly, ApiError } from "../api.js";
import { session } from "../store.js";
import { h, mount, skeleton, emptyState, errorState, busy, toast, pill } from "../ui.js";

export async function communitiesView(ctx) {
  const app = document.getElementById("app");
  const me = session.get().username;
  document.title = "Comunidades · X4Good";

  const grid = h("div", { class: "grid" });
  const createHost = h("div");
  mount(app, h("div", { class: "page-head" }, h("h1", null, "Comunidades")), createHost, grid);

  function drawCreate() {
    if (!caps.createCommunity) {
      return mount(createHost, h("div", { class: "card composer disabled" },
        h("div", { class: "composer-foot" }, pill("Em breve", "pill-soft"),
          h("span", { class: "muted small" }, "Criar comunidades estará disponível quando o backend liberar a rota."))));
    }
    const input = h("input", { type: "text", maxlength: 60, placeholder: "Nome da nova comunidade", "aria-label": "Nome da comunidade" });
    const err = h("p", { class: "form-error", role: "alert", hidden: true });
    const btn = h("button", { type: "submit", class: "btn btn-primary" }, "Criar");
    mount(createHost, h("form", {
      class: "card search-card", novalidate: true,
      onsubmit: (e) => {
        e.preventDefault();
        err.hidden = true;
        const name = input.value.trim();
        if (!name) { err.textContent = "Informe um nome."; err.hidden = false; return; }
        busy(btn, async () => {
          try {
            await createCommunity(me, name);
            toast("Comunidade criada!", "success");
            input.value = "";
            await load();
          } catch (er) {
            err.textContent = er instanceof ApiError && er.kind === "client" ? er.message : friendly(er);
            err.hidden = false;
          }
        });
      },
    }, h("div", { class: "inline-form" }, input, btn), err));
  }

  async function load() {
    if (!grid.children.length) mount(grid, skeleton(2), skeleton(2));
    try {
      let items;
      const posts = await listPosts(ctx.signal).catch((e) => { if (e?.name === "AbortError") throw e; return null; });
      const counts = new Map();
      (posts || []).forEach((p) => { if (p.community) counts.set(p.community, (counts.get(p.community) || 0) + 1); });
      if (caps.listCommunities) {
        items = (await listCommunities(ctx.signal)).map((c) => ({ ...c, posts: counts.get(c.name) || c.posts }));
      } else if (posts) {
        // não há rota de listagem: descobre comunidades pelos posts
        items = [...counts].map(([name, n]) => ({ id: name, name, posts: n }));
      } else {
        throw new ApiError("server", "Não foi possível carregar as comunidades.");
      }
      if (!ctx.alive()) return;
      if (!items.length) return mount(grid, emptyState("◍", "Nenhuma comunidade ainda", "Elas aparecem aqui quando houver publicações em comunidades."));
      mount(grid, items.map((c) =>
        h("a", { class: "card community", href: `#/c/${encodeURIComponent(c.name)}` },
          h("div", { class: "community-icon", "aria-hidden": "true" }, [...c.name][0]?.toUpperCase() || "#"),
          h("strong", null, c.name),
          h("span", { class: "muted small" }, `${c.posts} ${c.posts === 1 ? "publicação" : "publicações"}`))));
    } catch (e) {
      if (e?.name === "AbortError" || !ctx.alive()) return;
      mount(grid, errorState(e, load));
    }
  }

  drawCreate();
  await load();
}
