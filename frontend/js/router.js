// Roteador por hash. Cada navegação cancela a anterior (AbortController) para que
// respostas atrasadas nunca sobrescrevam a tela atual.
import { session } from "./store.js";

const routes = [];
let current = null; // { ctrl }
let renderSide = null;

export function route(pattern, nav, view, { public: isPublic = false } = {}) {
  const keys = [];
  const re = new RegExp("^" + pattern.replace(/:([a-z]+)/g, (_, k) => { keys.push(k); return "([^/]+)"; }) + "$");
  routes.push({ re, keys, nav, view, isPublic });
}
export const setSideRenderer = (fn) => { renderSide = fn; };

function parseHash() {
  const raw = location.hash.replace(/^#/, "") || "/";
  const [path, query = ""] = raw.split("?");
  const dec = (s) => { try { return decodeURIComponent(s); } catch { return s; } };
  return { path: path.length > 1 ? path.replace(/\/$/, "") : path, query: new URLSearchParams(query), dec };
}

export function go(hash, { replace = false } = {}) {
  if (replace) location.replace(hash);
  else location.hash = hash;
}

export async function render() {
  const { path, query, dec } = parseHash();
  if (current) current.ctrl.abort();
  const ctrl = new AbortController();
  const ctx = { ctrl, signal: ctrl.signal, query, params: {}, alive: () => !ctrl.signal.aborted };
  current = ctx;

  const logged = !!session.get();
  let match = null;
  for (const r of routes) {
    const m = r.re.exec(path);
    if (m) { match = { r, m }; break; }
  }
  const app = document.getElementById("app");
  if (!match) {
    document.title = "Página não encontrada · X4Good";
    app.replaceChildren(notFound());
    updateChrome(null, logged);
    return;
  }
  if (!match.r.isPublic && !logged) return go("#/entrar", { replace: true });
  if (match.r.isPublic && match.r.nav === "login" && logged) return go("#/", { replace: true });

  match.r.keys.forEach((k, i) => { ctx.params[k] = dec(match.m[i + 1]); });
  updateChrome(match.r.nav, logged);
  window.scrollTo(0, 0);
  // a coluna lateral carrega em paralelo com a tela principal
  if (logged && match.r.nav !== "login" && renderSide) renderSide(ctx);
  else document.getElementById("side").replaceChildren();
  try {
    await match.r.view(ctx);
  } catch (e) {
    if (e?.name === "AbortError") return;
    console.error(e);
    if (ctx.alive()) app.replaceChildren(errBox());
  }
  // foco no conteúdo para leitores de tela (sem rolar a página)
  const ae = document.activeElement;
  if (ctx.alive() && (!ae || ae === document.body)) app.focus({ preventScroll: true });
}

function updateChrome(nav, logged) {
  document.body.dataset.auth = logged ? "in" : "out";
  document.querySelectorAll("#nav a").forEach((a) => {
    const on = a.dataset.route === nav;
    a.classList.toggle("active", on);
    on ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current");
  });
}

function notFound() {
  const d = document.createElement("div");
  d.className = "empty";
  d.innerHTML = '<div class="empty-icon" aria-hidden="true">?</div><h3>Página não encontrada</h3><p>O endereço não existe no X4Good.</p><a class="btn btn-primary" href="#/">Voltar ao início</a>';
  return d;
}
function errBox() {
  const d = document.createElement("div");
  d.className = "empty empty-error";
  d.innerHTML = '<div class="empty-icon" aria-hidden="true">!</div><h3>Algo deu errado ao montar a tela</h3><p>Recarregue a página para tentar de novo.</p>';
  const b = document.createElement("button");
  b.className = "btn btn-primary"; b.textContent = "Recarregar";
  b.onclick = () => location.reload();
  d.append(b);
  return d;
}

export function start() {
  window.addEventListener("hashchange", render);
  render();
}
