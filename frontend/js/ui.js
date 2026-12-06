// Utilitários de interface: criação de DOM (sem innerHTML), toasts, diálogos, datas.
import { friendly, ApiError } from "./api.js";

/** h("div", {class:"x", onclick: fn, "aria-label":"..."}, "texto", node, ...) */
export function h(tag, props, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k === "class") el.className = v;
    else if (k === "dataset") Object.assign(el.dataset, v);
    else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2).toLowerCase(), v);
    else if (k === "value") el.value = v;
    else if (v === true) el.setAttribute(k, "");
    else el.setAttribute(k, v);
  }
  append(el, children);
  return el;
}
function append(el, children) {
  for (const c of children.flat(Infinity)) {
    if (c === undefined || c === null || c === false) continue;
    el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
}
export const clear = (el) => { el.replaceChildren(); return el; };
export const mount = (el, ...nodes) => { el.replaceChildren(); append(el, nodes); return el; };

// ------------------------------------------------------------------ datas
/** Aceita string ISO do Neo4j (até 9 casas decimais), número ou Date. Devolve Date ou null. */
export function parseDate(v) {
  if (v === undefined || v === null || v === "") return null;
  if (v instanceof Date) return isNaN(v) ? null : v;
  if (typeof v === "number") { const d = new Date(v); return isNaN(d) ? null : d; }
  if (typeof v !== "string") return null;
  // trunca frações para 3 dígitos (Safari/Firefox antigos não aceitam nanossegundos)
  let s = v.trim().replace(/(\.\d{3})\d+/, "$1");
  // sem fuso (Neo4j LocalDateTime): assume UTC
  if (/T\d{2}:\d{2}(:\d{2}(\.\d+)?)?$/.test(s)) s += "Z";
  const d = new Date(s);
  return isNaN(d) ? null : d;
}

const rtf = new Intl.RelativeTimeFormat("pt-BR", { numeric: "auto" });
export function relTime(v) {
  const d = parseDate(v);
  if (!d) return "";
  const diff = (d.getTime() - Date.now()) / 1000;
  const abs = Math.abs(diff);
  if (abs < 45) return "agora";
  const units = [["minute", 60], ["hour", 3600], ["day", 86400], ["week", 604800], ["month", 2592000], ["year", 31536000]];
  let best = ["minute", 60];
  for (const u of units) if (abs >= u[1]) best = u;
  return rtf.format(Math.round(diff / best[1]), best[0]);
}
export function fullDate(v) {
  const d = parseDate(v);
  return d ? d.toLocaleString("pt-BR", { dateStyle: "long", timeStyle: "short" }) : "";
}
export function monthYear(v) {
  const d = parseDate(v);
  return d ? d.toLocaleDateString("pt-BR", { month: "long", year: "numeric" }) : "";
}

// ------------------------------------------------------------------ avatar
function hue(s) {
  let n = 0;
  for (const ch of s) n = (n * 31 + ch.codePointAt(0)) % 360;
  return n;
}
export function avatar(username, name, size = "md") {
  const label = (name || username || "?").trim();
  const initials = label.split(/\s+/).slice(0, 2).map((w) => [...w][0] || "").join("").toUpperCase() || "?";
  const hh = hue(username || label);
  return h("span", {
    class: `avatar avatar-${size}`,
    "aria-hidden": "true",
    style: `background:linear-gradient(135deg,hsl(${hh} 70% 52%),hsl(${(hh + 40) % 360} 70% 42%))`,
  }, initials);
}

export const profileHref = (username) => `#/u/${encodeURIComponent(username)}`;

// ------------------------------------------------------------------ toasts
export function toast(message, kind = "info") {
  const box = document.getElementById("toasts");
  const t = h("div", { class: `toast toast-${kind}` }, message);
  box.append(t);
  while (box.children.length > 4) box.firstElementChild.remove();
  setTimeout(() => { t.classList.add("out"); setTimeout(() => t.remove(), 250); }, kind === "error" ? 5000 : 3000);
}
export const toastError = (e) => toast(friendly(e), "error");

// ------------------------------------------------------------------ diálogo
/**
 * openDialog({title, body: Node, actions: [{label, kind, onClick(close)}]})
 * Resolve quando fechar. onClick pode ser async; retorne false para manter aberto.
 */
export function openDialog({ title, body, actions = [], onClose }) {
  const dlg = document.getElementById("dialog");
  if (dlg.open) dlg.close();
  const close = () => { if (dlg.open) dlg.close(); };
  const buttons = actions.map((a) => {
    const b = h("button", { type: "button", class: `btn ${a.kind === "primary" ? "btn-primary" : a.kind === "danger" ? "btn-danger" : "btn-ghost"}` }, a.label);
    b.addEventListener("click", async () => {
      b.disabled = true;
      try {
        const r = await a.onClick?.(close);
        if (r !== false) close();
      } finally { b.disabled = false; }
    });
    return b;
  });
  const primaryIdx = actions.findIndex((a) => a.kind === "primary" || a.kind === "danger");
  mount(dlg, h("form", {
    method: "dialog",
    class: "dialog-card",
    // Enter dentro de um campo aciona o botão principal
    onsubmit: (e) => { e.preventDefault(); if (primaryIdx >= 0 && !buttons[primaryIdx].disabled) buttons[primaryIdx].click(); },
  },
    h("h2", { class: "dialog-title" }, title),
    h("div", { class: "dialog-body" }, body),
    h("div", { class: "dialog-actions" }, buttons)));
  dlg.onclick = (e) => { if (e.target === dlg) close(); }; // clique no fundo
  dlg.onclose = () => { dlg.onclose = null; onClose?.(); };
  dlg.showModal();
  return { close, root: dlg };
}

export function confirmDialog({ title, text, confirmLabel = "Confirmar", danger = false, extra }) {
  return new Promise((resolve) => {
    let answered = false;
    openDialog({
      title,
      body: [h("p", null, text), extra],
      actions: [
        { label: "Cancelar", onClick: () => { answered = true; resolve(false); } },
        { label: confirmLabel, kind: danger ? "danger" : "primary", onClick: () => { answered = true; resolve(true); } },
      ],
      onClose: () => { if (!answered) resolve(false); },
    });
  });
}

// ------------------------------------------------------------------ estados
export const skeleton = (lines = 3) =>
  h("div", { class: "card skeleton", "aria-hidden": "true" },
    h("div", { class: "sk-row" }, h("span", { class: "sk sk-circle" }), h("span", { class: "sk sk-line w40" })),
    Array.from({ length: lines }, (_, i) => h("span", { class: `sk sk-line ${i === lines - 1 ? "w60" : "w100"}` })));

export const emptyState = (icon, title, text, action) =>
  h("div", { class: "empty" }, h("div", { class: "empty-icon", "aria-hidden": "true" }, icon),
    h("h3", null, title), text && h("p", null, text), action);

export function errorState(e, retry) {
  const offline = e instanceof ApiError && e.kind === "offline";
  return h("div", { class: "empty empty-error", role: "alert" },
    h("div", { class: "empty-icon", "aria-hidden": "true" }, offline ? "⚡" : "!"),
    h("h3", null, offline ? "Backend offline" : "Não deu certo"),
    h("p", null, friendly(e)),
    retry && h("button", { type: "button", class: "btn btn-primary", onclick: retry }, "Tentar de novo"));
}

/** Desabilita o botão enquanto a ação roda (evita duplo clique). */
export async function busy(btn, fn) {
  if (btn.disabled) return;
  btn.disabled = true;
  btn.classList.add("is-busy");
  try { return await fn(); }
  finally { btn.disabled = false; btn.classList.remove("is-busy"); }
}

export const pill = (text, cls = "") => h("span", { class: `pill ${cls}` }, text);
