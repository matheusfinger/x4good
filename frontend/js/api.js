// Camada de acesso ao backend: fetch + erros tipados + normalização das respostas.
import { CONFIG, ROUTES, PROBES } from "./config.js";

export class ApiError extends Error {
  /** kind: offline | unavailable | server | client | timeout */
  constructor(kind, message, status = 0) {
    super(message);
    this.kind = kind;
    this.status = status;
  }
}

const listeners = { offline: new Set() };
export const onOffline = (fn) => listeners.offline.add(fn);

async function request(method, path, { body, signal, raw = false } = {}) {
  const ctrl = new AbortController();
  let timedOut = false;
  const timer = setTimeout(() => { timedOut = true; ctrl.abort(); }, CONFIG.requestTimeoutMs);
  const onAbort = () => ctrl.abort();
  if (signal) {
    if (signal.aborted) ctrl.abort();
    else signal.addEventListener("abort", onAbort, { once: true });
  }
  let res;
  try {
    res = await fetch(path, {
      method,
      signal: ctrl.signal,
      headers: body !== undefined ? { "Content-Type": "application/json", Accept: "application/json" } : { Accept: "application/json" },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch (e) {
    if (timedOut) throw new ApiError("timeout", "O servidor demorou demais para responder.");
    if (e.name === "AbortError") throw e; // cancelado pela navegação: quem chamou ignora
    listeners.offline.forEach((fn) => fn());
    throw new ApiError("offline", "Não foi possível falar com o servidor.");
  } finally {
    clearTimeout(timer);
    if (signal) signal.removeEventListener("abort", onAbort);
  }

  if (raw) return res;

  let data = null;
  const text = await res.text().catch(() => "");
  try { data = text ? JSON.parse(text) : null; } catch { data = null; }

  if (res.ok) return data;
  const msg = data && typeof data === "object" ? data.erro || data.error || data.mensagem || data.message : null;
  if (res.status === 502 && msg === "backend_offline") {
    listeners.offline.forEach((fn) => fn());
    throw new ApiError("offline", "O backend está offline.", 502);
  }
  if (res.status === 404 || res.status === 405) throw new ApiError("unavailable", msg || "Recurso indisponível.", res.status);
  if (res.status >= 500) throw new ApiError("server", `O servidor teve um problema (erro ${res.status}).`, res.status);
  throw new ApiError("client", msg || `Requisição inválida (${res.status}).`, res.status);
}

/** Mensagem amigável para qualquer erro. */
export function friendly(e) {
  if (!(e instanceof ApiError)) return "Algo inesperado aconteceu. Tente de novo.";
  switch (e.kind) {
    case "offline": return "Sem conexão com o backend. Confira se o servidor Flask (python run.py) está rodando.";
    case "timeout": return "O servidor demorou demais para responder. Tente de novo.";
    case "unavailable": return "Este recurso ainda não está disponível no backend.";
    default: return e.message;
  }
}

// ------------------------------------------------------------------ normalização
const pick = (o, ...keys) => {
  for (const k of keys) if (o && o[k] !== undefined && o[k] !== null) return o[k];
  return undefined;
};
const str = (v) => (v === undefined || v === null ? "" : String(v));
const asList = (data, ...keys) => {
  if (Array.isArray(data)) return data;
  for (const k of keys) if (data && Array.isArray(data[k])) return data[k];
  return [];
};

export function normUser(r = {}) {
  return {
    id: str(pick(r, "id")),
    username: str(pick(r, "nome_usuario", "username", "usuario", "autor", "author")),
    name: str(pick(r, "nome", "name")),
    createdAt: pick(r, "criado_em", "created_at"),
    mutual: Number(pick(r, "amigos_em_comum", "em_comum", "mutual") ?? 0) || 0,
  };
}

export function normPost(r = {}) {
  const tags = pick(r, "hashtags", "tags");
  const comments = pick(r, "comments", "comentarios");
  return {
    id: str(pick(r, "id")),
    content: str(pick(r, "content", "conteudo", "texto")),
    createdAt: pick(r, "created_at", "criado_em", "data_hora"),
    author: str(pick(r, "author", "autor", "nome_usuario", "username")),
    community: pick(r, "community", "comunidade") ? str(pick(r, "community", "comunidade")) : "",
    hashtags: (Array.isArray(tags) ? tags : []).filter(Boolean).map((t) => str(t).replace(/^#/, "")),
    likes: Number(pick(r, "likes", "curtidas", "likes_count") ?? 0) || 0,
    commentsCount: Number(pick(r, "comments_count", "comentarios_count", "total_comentarios") ?? (Array.isArray(comments) ? comments.length : 0)) || 0,
  };
}

export function normComment(r = {}) {
  return {
    id: str(pick(r, "id")),
    author: str(pick(r, "author", "autor", "nome_usuario", "username")),
    content: str(pick(r, "content", "conteudo", "texto")),
    createdAt: pick(r, "created_at", "criado_em", "data_hora"),
  };
}

export function normCommunity(r = {}) {
  if (typeof r === "string") return { id: r, name: r, posts: 0, members: 0 };
  return {
    id: str(pick(r, "id", "name", "nome")),
    name: str(pick(r, "name", "nome")),
    posts: Number(pick(r, "posts", "total_posts") ?? 0) || 0,
    members: Number(pick(r, "membros", "members", "membros_em_comum") ?? 0) || 0,
  };
}

// ------------------------------------------------------------------ usuários
export async function searchUsers(q, signal) {
  try {
    const data = await request("GET", ROUTES.searchUser(q), { signal });
    return asList(data, "usuarios", "users").map(normUser);
  } catch (e) {
    // o backend responde 400 "Nenhum Usuário encontrado" quando a busca não acha ninguém
    if (e instanceof ApiError && e.kind === "client" && e.status === 400) return [];
    throw e;
  }
}

/** Busca exata (a rota do backend é "contém"). */
export async function findUser(username, signal) {
  const list = await searchUsers(username, signal);
  return list.find((u) => u.username === username) || list.find((u) => u.username.toLowerCase() === username.toLowerCase()) || null;
}

export async function createUser(username, name) {
  const r = await request("POST", ROUTES.createUser(), { body: { nome_usuario: username, nome: name } });
  return normUser(r);
}

export const updateUser = (current, { name, username }) =>
  request("PUT", ROUTES.updateUser(current), { body: { nome_novo: name || undefined, nome_usuario_novo: username || undefined } });

export const follow = (target, me) => request("POST", ROUTES.follow(target), { body: { nome_usuario: me, origem: "perfil" } });
export const unfollow = (target, me) => request("POST", ROUTES.unfollow(target), { body: { nome_usuario: me } });
export const block = (target, me, motivo) => request("POST", ROUTES.block(target), { body: { nome_usuario: me, motivo } });
export const mute = (target, me, motivo) => request("POST", ROUTES.mute(target), { body: { nome_usuario: me, motivo } });

// ------------------------------------------------------------------ conteúdo
export async function listPosts(signal) {
  try {
    const data = await request("GET", ROUTES.posts(), { signal });
    return asList(data, "posts").map(normPost);
  } catch (e) {
    // Backend atual: GET /content/posts dá 500 (DateTime do Neo4j não serializa).
    // Plano B: GET / devolve {posts:[{autor, texto}]} (sem id, data, hashtags, comunidade).
    if (!(e instanceof ApiError) || e.kind !== "server") throw e;
    let data;
    try { data = await request("GET", ROUTES.status, { signal }); } catch { throw e; }
    const list = asList(data, "posts").map(normPost);
    if (!list.length) throw e;
    return Object.assign(list, { degraded: true });
  }
}

export const createPost = (me, content, community, hashtags) =>
  request("POST", ROUTES.createPost(), {
    body: { nome_usuario: me, conteudo: content, comunidade: community || undefined, hashtags },
  });

export async function listComments(postId, signal) {
  return asList(await request("GET", ROUTES.comments(postId), { signal }), "comments", "comentarios").map(normComment);
}
export const addComment = (postId, me, text) => request("POST", ROUTES.comments(postId), { body: { nome_usuario: me, texto: text } });
export const likePost = (postId, me) => request("POST", ROUTES.like(postId), { body: { nome_usuario: me, reacao: "like" } });

export async function listCommunities(signal) {
  return asList(await request("GET", ROUTES.communities(), { signal }), "communities", "comunidades").map(normCommunity);
}
export const createCommunity = (me, name) => request("POST", ROUTES.communities(), { body: { nome_usuario: me, nome: name } });

// ------------------------------------------------------------------ recomendações
export async function recFriends(id, signal) {
  return asList(await request("GET", ROUTES.recFriends(id), { signal }), "recomendacoes", "usuarios").map(normUser);
}
export async function recCommunities(id, signal) {
  return asList(await request("GET", ROUTES.recCommunities(id), { signal }), "comunidades", "communities").map(normCommunity);
}
export async function recContent(id, signal) {
  return asList(await request("GET", ROUTES.recContent(id), { signal }), "posts").map(normPost);
}

// ------------------------------------------------------------------ status e capacidades
export async function pingStatus() {
  try {
    const res = await request("GET", ROUTES.status, { raw: true });
    return res.ok ? "online" : res.status === 502 ? "offline" : "error";
  } catch {
    return "offline";
  }
}

export const caps = {};

/** Descobre (OPTIONS + cabeçalho Allow) quais rotas futuras já existem. */
export async function detectCaps() {
  await Promise.all(PROBES.map(async ({ cap, path, method }) => {
    try {
      const res = await request("OPTIONS", path, { raw: true });
      if (res.status === 502) { caps[cap] = false; return; }
      const allow = (res.headers.get("Allow") || "").toUpperCase();
      caps[cap] = res.ok && allow.split(/\s*,\s*/).includes(method);
    } catch {
      caps[cap] = false;
    }
  }));
  return caps;
}
