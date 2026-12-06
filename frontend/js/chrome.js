// Barra superior, tema, indicador de conexão e banner de erro.
import { CONFIG } from "./config.js";
import { pingStatus, onOffline, detectCaps } from "./api.js";
import { session, prefs } from "./store.js";
import { h, mount, avatar, profileHref } from "./ui.js";
import { go, render } from "./router.js";

export function refreshChrome() {
  const s = session.get();
  const chip = document.getElementById("me-chip");
  chip.hidden = !s;
  if (s) {
    chip.href = profileHref(s.username);
    chip.title = `Seu perfil (@${s.username})`;
    mount(chip, avatar(s.username, s.name, "sm"), h("span", { class: "me-name" }, s.name || s.username));
  }
  document.body.dataset.auth = s ? "in" : "out";
}

function initTheme() {
  const btn = document.getElementById("theme-btn");
  btn.addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    prefs.setTheme(next);
  });
}

function initSearch() {
  const form = document.getElementById("topsearch");
  const input = document.getElementById("topsearch-input");
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const q = input.value.trim();
    if (!q || !session.get()) return;
    go(`#/explorar?q=${encodeURIComponent(q)}`);
    input.blur();
  });
}

let state = "unknown";
function setStatus(next) {
  const el = document.getElementById("status");
  const banner = document.getElementById("banner");
  const label = { online: "Online", offline: "Offline", error: "Com erro", unknown: "…" }[next];
  el.className = `status ${next}`;
  el.lastElementChild.textContent = label;
  if (next === "offline") {
    banner.hidden = false;
    banner.textContent = "Sem conexão com o backend. Inicie o servidor Flask (python run.py); a página volta sozinha quando ele responder.";
  } else banner.hidden = true;
  const recovered = state !== "online" && next === "online";
  const first = state === "unknown";
  state = next;
  // voltou do offline: redescobre rotas e redesenha a tela atual
  if (recovered && !first) detectCaps().then(() => render());
}

export async function checkStatus() {
  setStatus(await pingStatus());
}

export function initChrome() {
  initTheme();
  initSearch();
  refreshChrome();
  onOffline(() => { if (state !== "offline") setStatus("offline"); });
  setInterval(() => { if (!document.hidden) checkStatus(); }, CONFIG.statusPollMs);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) checkStatus(); });
}
