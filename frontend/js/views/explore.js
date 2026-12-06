import { searchUsers } from "../api.js";
import { session } from "../store.js";
import { h, mount, skeleton, emptyState, errorState } from "../ui.js";
import { followButton, userRow } from "./shared.js";

export async function exploreView(ctx) {
  const app = document.getElementById("app");
  const me = session.get().username;
  document.title = "Explorar · X4Good";

  const input = h("input", {
    type: "search", id: "explore-q", maxlength: 60, autocomplete: "off", spellcheck: "false",
    placeholder: "Buscar pessoas pelo @usuário", "aria-label": "Buscar pessoas", value: ctx.query.get("q") || "",
  });
  const results = h("div", { class: "stack" });
  mount(app,
    h("div", { class: "page-head" }, h("h1", null, "Explorar")),
    h("form", { class: "card search-card", onsubmit: (e) => { e.preventDefault(); clearTimeout(timer); run(); } }, input),
    results);

  let timer = 0;
  let seq = 0; // ignora respostas de buscas antigas
  let ctrl = null;

  async function run() {
    const q = input.value.trim();
    history.replaceState(null, "", q ? `#/explorar?q=${encodeURIComponent(q)}` : "#/explorar");
    const mine = ++seq;
    ctrl?.abort();
    if (!q) {
      return mount(results, emptyState("⌕", "Encontre pessoas", "Digite parte do @usuário para buscar."));
    }
    ctrl = new AbortController();
    ctx.signal.addEventListener("abort", () => ctrl.abort(), { once: true });
    mount(results, skeleton(1), skeleton(1));
    try {
      const users = await searchUsers(q, ctrl.signal);
      if (mine !== seq || !ctx.alive()) return;
      if (!users.length) return mount(results, emptyState("∅", "Ninguém encontrado", `Nenhum usuário com “${q}”.`));
      mount(results, h("div", { class: "card list" },
        h("p", { class: "muted small list-title" }, `${users.length} ${users.length === 1 ? "pessoa" : "pessoas"}`),
        users.map((u) => userRow(u, me, { action: followButton(u.username, me, { size: "sm" }) }))));
    } catch (e) {
      if (e?.name === "AbortError" || mine !== seq || !ctx.alive()) return;
      mount(results, errorState(e, run));
    }
  }

  input.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(run, 300); });
  ctx.signal.addEventListener("abort", () => clearTimeout(timer), { once: true });
  input.focus();
  await run();
}
