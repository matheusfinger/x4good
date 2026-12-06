// Único lugar para ajustar contratos com o backend.
// Rotas marcadas como "futuras" ainda não existem no Flask: o front descobre sozinho
// (via OPTIONS) se elas existem e só habilita a funcionalidade quando existirem.

export const CONFIG = {
  requestTimeoutMs: 10000,
  statusPollMs: 30000,
  pageSize: 15, // posts por "página" no cliente
  maxPostLength: 500,
  maxNameLength: 60,
  usernameRe: /^[A-Za-z0-9_.-]{3,30}$/,
};

// "_" é um id fictício usado apenas nas sondagens OPTIONS.
export const PROBE_ID = "_";

// Rotas EXISTENTES (backend atual)
export const ROUTES = {
  status: "/api-status",
  createUser: () => "/users/",
  searchUser: (q) => `/users/${encodeURIComponent(q)}`,
  updateUser: (u) => `/users/${encodeURIComponent(u)}`,
  follow: (u) => `/users/${encodeURIComponent(u)}/seguir`,
  unfollow: (u) => `/users/${encodeURIComponent(u)}/deixar-de-seguir`,
  block: (u) => `/users/${encodeURIComponent(u)}/bloquear`,
  mute: (u) => `/users/${encodeURIComponent(u)}/mutar`,
  posts: () => "/content/posts",
  recFriends: (id) => `/recommendations/friends/${encodeURIComponent(id)}`,

  // ----- FUTURAS (TODOs do backend / sugestões) -----
  createPost: () => "/content/posts", //                       POST {nome_usuario, conteudo, comunidade?, hashtags?}
  comments: (postId) => `/content/posts/${encodeURIComponent(postId)}/comments`, // GET lista | POST {nome_usuario, texto}
  like: (postId) => `/content/posts/${encodeURIComponent(postId)}/curtir`, //       POST {nome_usuario, reacao?}
  communities: () => "/content/communities", //                 GET lista | POST {nome_usuario, nome}
  recCommunities: (id) => `/recommendations/communities/${encodeURIComponent(id)}`,
  recContent: (id) => `/recommendations/content/${encodeURIComponent(id)}`,
};

// Sondagens: qual método precisa existir em qual rota para a funcionalidade ligar.
export const PROBES = [
  { cap: "createPost", path: ROUTES.createPost(), method: "POST" },
  { cap: "listComments", path: ROUTES.comments(PROBE_ID), method: "GET" },
  { cap: "addComment", path: ROUTES.comments(PROBE_ID), method: "POST" },
  { cap: "like", path: ROUTES.like(PROBE_ID), method: "POST" },
  { cap: "listCommunities", path: ROUTES.communities(), method: "GET" },
  { cap: "createCommunity", path: ROUTES.communities(), method: "POST" },
  { cap: "recCommunities", path: ROUTES.recCommunities(PROBE_ID), method: "GET" },
  { cap: "recContent", path: ROUTES.recContent(PROBE_ID), method: "GET" },
];
