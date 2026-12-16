// The sign-in of the hosted version (server/service/auth.py). Without it (the local app, the static demo) nothing here shows.
import { h } from "./util.js";

const RETURN = "bdapp-return"; // the page the person was on, kept over the visit to Hugging Face (the address after # is not sent to the server)

export function loginUrl(app) { return `${app.me.login}?next=${encodeURIComponent("/web/index.html")}`; }

// Shown inside another page (the Hugging Face page of a Space) the browser keeps no cookie for the app (a cookie of another site, as seen from the outer page), so the
// sign-in attempt that the app remembers in a cookie is lost on the way back (found on the Space, 2026-12-16: "the sign-in attempt is not known any more"). There the
// sign-in is done in the app's own tab, which opens ready to go to Hugging Face (the address carries signin=1; it is removed again at once).
const inFrame = () => window.self !== window.top;
export function ownTabUrl() { const u = new URL(location.href); u.searchParams.set("signin", "1"); return u.href; }
const ownTabLink = (text, cls = "") => h("a", { href: ownTabUrl(), target: "_blank", rel: "noopener", class: `${cls} sign-in-own-tab`.trim() }, text);

function goLogin(app) { try { sessionStorage.setItem(RETURN, location.hash); } catch (e) { /* storage blocked: the person comes back to the first page */ } location.href = loginUrl(app); }

export function signInCard(app, why) {
  return h("div", { class: "card notice-card", id: "sign-in-card" },
    h("p", {}, why, " The sign-in uses your Hugging Face account; the app gets your user name, your name and your e-mail address, and writes them into the records of the jobs you start and the design files you download. Only people on the list of the person who runs the app are let in."),
    inFrame()
      ? h("p", {}, ownTabLink("Open the app in its own tab to sign in with Hugging Face", "button primary"), " ", h("span", { class: "muted" }, "Here the app is shown inside the Hugging Face website, and your browser does not let the sign-in finish in that frame."))
      : h("p", {}, h("button", { type: "button", class: "button primary", onclick: () => goLogin(app) }, "Sign in with Hugging Face")),
    h("p", { class: "muted" }, "Learn, Tutorial, Examples and Help can be read without signing in."));
}

export function renderAccount(app, el) {
  if (!el || !app.me.sign_in_required) return;
  const me = app.me;
  if (inFrame()) { // shown inside another page (the Hugging Face page of the Space): the sign-in cookie is not kept there
    el.replaceChildren(ownTabLink("Open the app in its own tab to sign in"));
    return;
  }
  if (!me.signed_in && new URL(location.href).searchParams.get("signin") === "1") { // opened by the link above: go to Hugging Face at once, once
    const u = new URL(location.href); u.searchParams.delete("signin"); history.replaceState(null, "", u.href);
    goLogin(app);
    return;
  }
  if (me.signed_in) {
    el.replaceChildren(h("span", { id: "who" }, `Signed in as ${me.user.username}`), h("a", { href: me.logout, id: "sign-out" }, "Sign out"));
    try { const back = sessionStorage.getItem(RETURN); if (back) { sessionStorage.removeItem(RETURN); if (location.hash !== back) location.hash = back; } } catch (e) { /* ignore */ }
  } else {
    el.replaceChildren(h("button", { type: "button", class: "button", id: "sign-in", onclick: () => goLogin(app) }, "Sign in with Hugging Face"));
  }
}
