"""Sign in with Hugging Face, for the hosted version (a Hugging Face Space). Standard library only.

What it does, and nothing more:
  * /oauth/huggingface/login   sends the browser to Hugging Face (authorization-code flow with PKCE and a random state)
  * /oauth/huggingface/callback  gets the code back, trades it for the user's profile (name, user name, e-mail) over a direct connection to Hugging Face,
                               checks the person against the list of people allowed to use the app, and sets a signed cookie
  * /oauth/huggingface/logout  removes the cookie
  * /api/me                    says who is signed in (open to everybody)
  * the gate: with the sign-in switched on, the API of the service and the data folder of the jobs answer only to a person who is signed in and on the list.
    The page itself (Learn, Tutorial, Help, Examples, the demo data, the status of the service and the dictionary of the metrics) stays open.

Switched on by the environment variable APP_AUTH=hf. The settings come from the environment, never from the repository:
  OAUTH_CLIENT_ID, OAUTH_CLIENT_SECRET, OAUTH_SCOPES, OPENID_PROVIDER_URL   set by Hugging Face for a Space that has `hf_oauth: true`
  APP_ALLOWED_EMAILS     e-mail addresses allowed, separated by commas (a Space secret). An address counts only if Hugging Face says it is verified.
  APP_ALLOWED_USERS      Hugging Face user names allowed, separated by commas (a Space secret or variable). Needs no e-mail.
  APP_SESSION_SECRET     key that signs the cookie (a Space secret). Without it SPACE_SIGNING_SECRET is used (a stable secret that Hugging Face gives every Space, so that
                         sign-ins survive a restart), and without that a key derived from OAUTH_CLIENT_SECRET.
  APP_PUBLIC_URL, SPACE_HOST   where the app is reached from outside (the address Hugging Face sends the browser back to)
  APP_SESSION_HOURS      how long a sign-in lasts (default 8)
  APP_API_TOKEN          optional, a Space secret: a long random text (at least 32 characters) with which a script of the operator can use the API without the browser sign-in.
                         The script sends it as the header `Authorization: Bearer <token>` (never in the address, which would end up in logs). It opens the same routes as a sign-in
                         does (everything under /api/ and /data/), and a request that carries it needs no Origin check, because a browser never adds this header by itself.
                         Jobs started with it are marked as made by "API client" and only the token can stop them. Whoever has the token can do everything the operator can,
                         so it is kept like a password. Without APP_API_TOKEN there is no such way in. To make one: python3 -c "import secrets; print(secrets.token_urlsafe(32))"
The paths of the three routes are those that huggingface_hub uses for a Space, so the redirect address is the kind that Hugging Face already accepts for Spaces.

The cookie is signed, not encrypted: it holds the user name, the name and the e-mail address of the person, which the person can read in their own browser.
Not tested against the real Hugging Face (tests use a stand-in provider, tests/live_server.py); see docs/logbook/2026-12-11_sign-in.md.
"""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request

LOGIN, CALLBACK, LOGOUT = "/oauth/huggingface/login", "/oauth/huggingface/callback", "/oauth/huggingface/logout"
SESSION, PENDING = "bdapp_session", "bdapp_signin"
OPEN_API = ("/api/status", "/api/me", "/data/metrics.json")   # the page asks these before anybody is signed in (the last is the dictionary of the metrics, the same for everybody)
GATED = ("/api/", "/data/")             # everything under these paths needs a sign-in, except OPEN_API
SAFE_METHODS = ("GET", "HEAD", "OPTIONS")
API_USER = dict(name="API client", email="")   # who the jobs of the API token are made by. A signed-in person's name always carries the user name in brackets (or is the user name, which has no spaces), so this cannot be taken for a person.
API_TOKEN_MIN = 32


class AuthError(Exception):
    """A problem with the sign-in that the person can be told about in a sentence."""


def _b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _unb64(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _list(text):
    return tuple(x.strip().lower() for x in (text or "").replace(";", ",").split(",") if x.strip())


def _http(method, url, data=None, headers=None, timeout=15):
    """One request to the provider. Returns (status, parsed JSON). Never raises for an HTTP error status."""
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
            return r.status, json.loads(body or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {}
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
        raise AuthError(f"could not reach Hugging Face to sign you in ({type(e).__name__})") from e


class HfAuth:
    def __init__(self, client_id, client_secret, provider_url="https://huggingface.co", allowed_emails=(), allowed_users=(), session_secret=None,
                 public_url=None, scopes="openid profile email", session_hours=8.0, now=time.time, http=_http, log=print, api_token=None):
        if not client_id or not client_secret:
            raise ValueError("sign-in needs OAUTH_CLIENT_ID and OAUTH_CLIENT_SECRET (for a Space: add `hf_oauth: true` to the README header)")
        self.client_id, self.client_secret = client_id, client_secret
        self.provider = provider_url.rstrip("/")
        self.allowed_emails, self.allowed_users = tuple(e.lower() for e in allowed_emails), tuple(u.lower() for u in allowed_users)
        if not (self.allowed_emails or self.allowed_users):
            raise ValueError("sign-in is on but nobody is on the list: set APP_ALLOWED_EMAILS or APP_ALLOWED_USERS")
        self.key = hashlib.sha256((session_secret or (client_secret + "-bdapp-session-v1")).encode()).digest()
        self.public_url = public_url.rstrip("/") if public_url else None
        self.scopes, self.ttl, self.now, self.http, self.log = scopes, session_hours * 3600, now, http, log
        self._meta = None
        api_token = (api_token or "").strip()
        if api_token and len(api_token) < API_TOKEN_MIN:
            raise ValueError(f"APP_API_TOKEN is too short ({len(api_token)} characters; at least {API_TOKEN_MIN}). Make one with: python3 -c \"import secrets; print(secrets.token_urlsafe(32))\"")
        self._api_digest = hashlib.sha256(api_token.encode()).digest() if api_token else None   # only a hash is kept in memory

    # ---------------------------------------------------------------- settings from the environment
    @classmethod
    def from_env(cls, env=None, **kw):
        """None when APP_AUTH is not "hf" (the local app: nobody signs in)."""
        env = os.environ if env is None else env
        mode = (env.get("APP_AUTH") or "").strip().lower()
        if not mode:
            return None
        if mode != "hf":
            raise ValueError(f"APP_AUTH must be empty or 'hf' (got '{mode}')")
        host = env.get("SPACE_HOST")
        return cls(env.get("OAUTH_CLIENT_ID"), env.get("OAUTH_CLIENT_SECRET"), env.get("OPENID_PROVIDER_URL") or "https://huggingface.co",
                   allowed_emails=_list(env.get("APP_ALLOWED_EMAILS")), allowed_users=_list(env.get("APP_ALLOWED_USERS")), session_secret=env.get("APP_SESSION_SECRET") or env.get("SPACE_SIGNING_SECRET"),
                   public_url=env.get("APP_PUBLIC_URL") or (f"https://{host}" if host else None), scopes=env.get("OAUTH_SCOPES") or "openid profile email",
                   session_hours=float(env.get("APP_SESSION_HOURS") or 8), api_token=env.get("APP_API_TOKEN"), **kw)

    # ---------------------------------------------------------------- signed values
    def sign(self, payload):
        body = _b64(json.dumps(payload, separators=(",", ":")).encode())
        return body + "." + _b64(hmac.new(self.key, body.encode(), hashlib.sha256).digest())

    def unsign(self, token):
        """The payload, or None when the value is missing, forged, damaged or out of date."""
        try:
            body, mac = (token or "").split(".")
            if not hmac.compare_digest(_unb64(mac), hmac.new(self.key, body.encode(), hashlib.sha256).digest()):
                return None
            p = json.loads(_unb64(body))
            return p if isinstance(p, dict) and p.get("exp", 0) > self.now() else None
        except (ValueError, TypeError):
            return None

    # ---------------------------------------------------------------- who is signed in
    def user_of(self, request):
        """{"username", "name", "email"} of the person signed in, or None."""
        p = self.unsign(request.cookies.get(SESSION))
        return None if not p or p.get("k") != "session" else dict(username=p["u"], name=p.get("n") or "", email=p.get("e") or "")

    def bearer(self, request):
        """True: the request carries the right API token. False: it carries a Bearer token that is not right. None: no token is used (none is set up, or there is no Bearer header),
        and the cookie decides. Both digests have the same length and are compared in constant time."""
        if self._api_digest is None:
            return None
        scheme, _, given = request.headers.get("authorization", "").partition(" ")
        if scheme.lower() != "bearer":
            return None
        return hmac.compare_digest(hashlib.sha256(given.strip().encode("utf-8", "replace")).digest(), self._api_digest)

    def origin(self, request):
        return self.public_url or str(request.base_url).rstrip("/")

    def same_origin(self, request):
        """True when a request that changes something comes from this app's own pages (the Origin header, which a browser always sends on a cross-site POST)."""
        origin = request.headers.get("origin")
        if not origin or origin == "null":
            return origin is None   # no header: not a browser form from another site; "null" is a sandboxed or opaque origin and is refused
        host = urllib.parse.urlsplit(origin).netloc
        ours = {request.headers.get("host"), request.headers.get("x-forwarded-host"), urllib.parse.urlsplit(self.public_url or "").netloc}
        return host in ours

    # ---------------------------------------------------------------- the flow
    def metadata(self):
        if self._meta is None:
            status, meta = self.http("GET", self.provider + "/.well-known/openid-configuration")
            if status != 200 or not all(k in meta for k in ("authorization_endpoint", "token_endpoint", "userinfo_endpoint")):
                raise AuthError("Hugging Face did not give the addresses needed to sign you in")
            self._meta = meta
        return self._meta

    def start(self, request, next_path="/web/index.html"):
        """(address to send the browser to, value of the cookie that remembers this attempt)."""
        verifier, state = secrets.token_urlsafe(48), secrets.token_urlsafe(24)
        nxt = next_path if next_path.startswith("/") and not next_path.startswith("//") and "\\" not in next_path else "/web/index.html"
        challenge = _b64(hashlib.sha256(verifier.encode()).digest())
        q = dict(response_type="code", client_id=self.client_id, redirect_uri=self.origin(request) + CALLBACK, scope=self.scopes, state=state,
                 code_challenge=challenge, code_challenge_method="S256")
        url = self.metadata()["authorization_endpoint"] + "?" + urllib.parse.urlencode(q)
        return url, self.sign(dict(k="pending", s=state, v=verifier, next=nxt, exp=self.now() + 600))

    def allowed(self, info):
        """(True, "") or (False, reason in a sentence)."""
        username, email = (info.get("preferred_username") or "").lower(), (info.get("email") or "").lower()
        if username and username in self.allowed_users:
            return True, ""
        if email and email in self.allowed_emails:
            if info.get("email_verified") is True:
                return True, ""
            return False, "Hugging Face does not say that the e-mail address of this account is verified, so it cannot be used to let you in."
        return False, "This Hugging Face account is not on the list of people allowed to use this app."

    def finish(self, request, code, state):
        """The person's profile after the code was traded, and the address to go to next. Raises AuthError with a sentence for the person."""
        pending = self.unsign(request.cookies.get(PENDING))
        if not pending or pending.get("k") != "pending":
            raise AuthError("The sign-in attempt is not known any more (it expires after ten minutes, and it needs cookies). If the app was shown inside the Hugging Face website (the page of the Space shows it in a frame), your browser does not keep the cookie there: open the app in its own tab and sign in from that tab. Start again.")
        if not code or not state or not hmac.compare_digest(state, pending["s"]):
            raise AuthError("The answer of Hugging Face does not belong to this sign-in attempt. Start again.")
        meta = self.metadata()
        basic = base64.b64encode(f"{self.client_id}:{self.client_secret}".encode()).decode()
        status, tok = self.http("POST", meta["token_endpoint"], data=urllib.parse.urlencode(dict(
            grant_type="authorization_code", code=code, redirect_uri=self.origin(request) + CALLBACK, code_verifier=pending["v"])).encode(),
            headers={"Content-Type": "application/x-www-form-urlencoded", "Authorization": "Basic " + basic, "Accept": "application/json"})
        if status != 200 or not tok.get("access_token"):
            raise AuthError("Hugging Face did not accept the sign-in code. Start again.")
        status, info = self.http("GET", meta["userinfo_endpoint"], headers={"Authorization": "Bearer " + tok["access_token"], "Accept": "application/json"})
        if status != 200 or not info.get("preferred_username"):
            raise AuthError("Hugging Face did not give your profile.")
        ok, why = self.allowed(info)
        self.log(f"sign-in: {info.get('preferred_username')}: {'allowed' if ok else 'refused'}")
        if not ok:
            raise AuthError(why)
        return info, pending["next"]

    def session_cookie(self, info):
        now = self.now()
        return self.sign(dict(k="session", u=info["preferred_username"], n=(info.get("name") or "")[:120], e=(info.get("email") or "")[:200], iat=now, exp=now + self.ttl))
