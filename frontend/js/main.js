import { detectCaps } from "./api.js";
import { route, setSideRenderer, start, go } from "./router.js";
import { initChrome, checkStatus } from "./chrome.js";
import { session } from "./store.js";
import { loginView } from "./views/login.js";
import { feedView } from "./views/feed.js";
import { exploreView } from "./views/explore.js";
import { profileView } from "./views/profile.js";
import { communitiesView } from "./views/communities.js";
import { renderSide } from "./views/side.js";

route("/entrar", "login", loginView, { public: true });
route("/", "feed", feedView);
route("/tag/:tag", "feed", feedView);
route("/c/:name", "communities", feedView);
route("/explorar", "explore", exploreView);
route("/comunidades", "communities", communitiesView);
route("/u/:name", "profile", profileView);
route("/perfil", "profile", () => go(`#/u/${encodeURIComponent(session.get().username)}`, { replace: true }));
setSideRenderer(renderSide);

async function boot() {
  initChrome();
  // descobre quais rotas futuras já existem antes de desenhar a primeira tela
  await Promise.allSettled([detectCaps(), checkStatus()]);
  start();
}
boot();
