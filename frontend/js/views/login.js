import { CONFIG } from "../config.js";
import { findUser, createUser, friendly, ApiError } from "../api.js";
import { session } from "../store.js";
import { h, mount, busy, toast } from "../ui.js";
import { go } from "../router.js";
import { refreshChrome } from "../chrome.js";

export async function loginView(ctx) {
  const app = document.getElementById("app");
  document.title = "Entrar · X4Good";
  let tab = ctx.query.get("aba") === "criar" ? "criar" : "entrar";

  const draw = () => {
    const err = h("p", { class: "form-error", role: "alert", hidden: true });
    const showErr = (m) => { err.textContent = m; err.hidden = !m; };

    const form = tab === "entrar" ? enterForm(showErr) : signupForm(showErr);
    mount(app, h("section", { class: "auth" },
      h("div", { class: "auth-hero" },
        h("div", { class: "brand-mark big", "aria-hidden": "true" }, "X"),
        h("h1", null, "Bem-vindo ao X4Good"),
        h("p", { class: "muted" }, "Conecte-se com pessoas, comunidades e ideias, tudo em um grafo.")),
      h("div", { class: "card auth-card" },
        h("div", { class: "tabs", role: "tablist" },
          tabBtn("entrar", "Entrar"), tabBtn("criar", "Criar conta")),
        form, err)));
    form.querySelector("input")?.focus();
  };
  const tabBtn = (id, label) =>
    h("button", {
      type: "button", role: "tab", class: `tab${tab === id ? " active" : ""}`, "aria-selected": String(tab === id),
      onclick: () => { tab = id; draw(); },
    }, label);

  function enterForm(showErr) {
    const input = h("input", { id: "f-user", name: "username", autocomplete: "username", maxlength: 60, required: true, placeholder: "seu_usuario", autocapitalize: "none", spellcheck: "false" });
    const btn = h("button", { type: "submit", class: "btn btn-primary btn-block" }, "Entrar");
    return h("form", {
      class: "form", novalidate: true,
      onsubmit: async (e) => {
        e.preventDefault();
        showErr("");
        const username = input.value.trim().replace(/^@/, "");
        if (!username) return showErr("Digite seu @usuário.");
        await busy(btn, async () => {
          try {
            const user = await findUser(username, ctx.signal);
            if (!user) return showErr(`Não encontramos @${username}. Confira o nome ou crie uma conta.`);
            session.set(user);
            refreshChrome();
            toast(`Que bom te ver, ${user.name || user.username}!`, "success");
            go("#/");
          } catch (er) {
            if (er?.name === "AbortError") return;
            showErr(friendly(er));
          }
        });
      },
    },
      h("label", { for: "f-user" }, "Usuário"),
      h("div", { class: "input-prefix" }, h("span", { "aria-hidden": "true" }, "@"), input),
      btn,
      h("p", { class: "muted small center" }, "Não há senha: basta informar seu @usuário."));
  }

  function signupForm(showErr) {
    const user = h("input", { id: "f-new-user", maxlength: 30, required: true, placeholder: "seu_usuario", autocapitalize: "none", spellcheck: "false", autocomplete: "username" });
    const name = h("input", { id: "f-new-name", maxlength: CONFIG.maxNameLength, required: true, placeholder: "Seu nome", autocomplete: "name" });
    const btn = h("button", { type: "submit", class: "btn btn-primary btn-block" }, "Criar conta");
    return h("form", {
      class: "form", novalidate: true,
      onsubmit: async (e) => {
        e.preventDefault();
        showErr("");
        const username = user.value.trim().replace(/^@/, "");
        const nome = name.value.trim();
        if (!CONFIG.usernameRe.test(username)) return showErr("Usuário: 3 a 30 caracteres, apenas letras, números, ponto, hífen e _.");
        if (!nome) return showErr("Informe seu nome.");
        await busy(btn, async () => {
          try {
            const created = await createUser(username, nome);
            session.set({ id: created.id, username: created.username || username, name: created.name || nome });
            refreshChrome();
            toast("Conta criada! Bem-vindo ao X4Good.", "success");
            go("#/");
          } catch (er) {
            if (er?.name === "AbortError") return;
            showErr(er instanceof ApiError && er.kind === "client" ? er.message : friendly(er));
          }
        });
      },
    },
      h("label", { for: "f-new-user" }, "Usuário"),
      h("div", { class: "input-prefix" }, h("span", { "aria-hidden": "true" }, "@"), user),
      h("label", { for: "f-new-name" }, "Nome"),
      name,
      btn);
  }

  draw();
}
