// Sessão (sem autenticação) e caches locais. Tudo em localStorage, com fallback em memória.
const mem = {};
const read = (k) => { try { return localStorage.getItem(k); } catch { return mem[k] ?? null; } };
const write = (k, v) => { try { localStorage.setItem(k, v); } catch { mem[k] = v; } };
const drop = (k) => { try { localStorage.removeItem(k); } catch { delete mem[k]; } };
const parse = (s, fallback) => { try { const v = JSON.parse(s); return v ?? fallback; } catch { return fallback; } };

const SESSION_KEY = "x4g.session";
const relKey = (u) => `x4g.rel.${u}`;
const likeKey = (u) => `x4g.likes.${u}`;

export const session = {
  get() {
    const s = parse(read(SESSION_KEY), null);
    return s && s.username ? s : null;
  },
  set(user) { write(SESSION_KEY, JSON.stringify({ id: user.id, username: user.username, name: user.name })); },
  clear() { drop(SESSION_KEY); },
  /** Troca o @usuário da sessão e migra os caches locais. */
  rename(oldName, patch) {
    const s = this.get();
    if (!s) return;
    const next = { ...s, ...patch };
    if (patch.username && patch.username !== oldName) {
      const rel = read(relKey(oldName)), likes = read(likeKey(oldName));
      if (rel) write(relKey(patch.username), rel);
      if (likes) write(likeKey(patch.username), likes);
      drop(relKey(oldName)); drop(likeKey(oldName));
    }
    this.set(next);
  },
};

/** Relações que o backend não permite consultar (seguindo, amigos, bloqueados, silenciados). */
export const rel = {
  _all(me) { return parse(read(relKey(me)), {}); },
  has(me, kind, user) { return (this._all(me)[kind] || []).includes(user); },
  list(me, kind) { return this._all(me)[kind] || []; },
  set(me, kind, user, on) {
    const all = this._all(me);
    const set = new Set(all[kind] || []);
    on ? set.add(user) : set.delete(user);
    all[kind] = [...set];
    write(relKey(me), JSON.stringify(all));
  },
  /** posts de quem eu bloqueei/silenciei ficam ocultos (o backend ainda não filtra). */
  hidden(me, user) { return this.has(me, "blocked", user) || this.has(me, "muted", user); },
};

export const likes = {
  has(me, postId) { return parse(read(likeKey(me)), []).includes(postId); },
  add(me, postId) {
    const l = new Set(parse(read(likeKey(me)), []));
    l.add(postId);
    write(likeKey(me), JSON.stringify([...l]));
  },
};

export const prefs = {
  theme() { return read("x4g.theme"); },
  setTheme(t) { write("x4g.theme", t); },
};
