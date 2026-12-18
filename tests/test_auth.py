#!/usr/bin/env python3
"""The sign-in of the hosted version (server/service/auth.py and its use in app.py), against a stand-in for Hugging Face: no network.

Run:  /home/brandani/anaconda3/envs/esm-env/bin/python -I tests/test_auth.py
"""
import json
import os
import sys
import tempfile
import time
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "server" / "service"))
try:
    from fastapi.testclient import TestClient
    import app as service
    import auth as authmod
    HAVE = True
except ImportError:
    HAVE = False
from test_jobs import make_cif  # noqa: E402
from test_worker import STUB, wait_for  # noqa: E402

PROVIDER = "https://hf.example"
META = dict(authorization_endpoint=PROVIDER + "/oauth/authorize", token_endpoint=PROVIDER + "/oauth/token", userinfo_endpoint=PROVIDER + "/oauth/userinfo")
PROFILES = {  # what the stand-in gives for an access token
    "tok-prof": dict(sub="1", preferred_username="prof", name="Prof X", email="prof@example.org", email_verified=True),
    "tok-unverified": dict(sub="2", preferred_username="newbie", name="New B", email="prof@example.org", email_verified=False),
    "tok-stranger": dict(sub="3", preferred_username="stranger", name="S", email="stranger@example.org", email_verified=True),
    "tok-byname": dict(sub="4", preferred_username="Teacher", name="T", email="t@example.org", email_verified=False),
}


class FakeHF:
    """The three addresses of the provider that auth.py uses; remembers what it was sent."""
    def __init__(self):
        self.calls, self.next_token, self.codes = [], "tok-prof", {}

    def __call__(self, method, url, data=None, headers=None, timeout=15):
        self.calls.append((method, url, data, headers or {}))
        if url.endswith("/.well-known/openid-configuration"):
            return 200, META
        if url == META["token_endpoint"]:
            form = dict(urllib.parse.parse_qsl(data.decode()))
            if form.get("code") != "good-code" or not form.get("code_verifier") or form.get("grant_type") != "authorization_code":
                return 400, {"error": "invalid_grant"}
            return 200, {"access_token": self.next_token, "token_type": "bearer"}
        if url == META["userinfo_endpoint"]:
            tok = (headers or {}).get("Authorization", "").replace("Bearer ", "")
            return (200, PROFILES[tok]) if tok in PROFILES else (401, {})
        raise AssertionError("unexpected call " + url)


def make_auth(fake, **kw):
    args = dict(client_id="cid", client_secret="csecret", provider_url=PROVIDER, allowed_emails=["Prof@Example.org"], allowed_users=["teacher"], public_url="https://app.example",
                http=fake, log=lambda *a: None)
    args.update(kw)
    return authmod.HfAuth(**args)


@unittest.skipUnless(HAVE, "FastAPI is not installed in this Python")
class SignIn(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = Path(self.tmp.name)
        self.env = mock.patch.dict(os.environ, {service.config.KEY_VAR: "test-value-not-a-key"})
        self.env.start()
        self.fake = FakeHF()
        self.now = [1000.0]
        self.auth = make_auth(self.fake, now=lambda: self.now[0])
        app = service.create_app(self.data, command=lambda jid: [sys.executable, "-c", STUB, str(self.data), jid, "ok"], grace_s=2.0, auth=self.auth, deployment="hosted")
        self.client = TestClient(app, base_url="https://app.example", follow_redirects=False)
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.env.stop()
        self.tmp.cleanup()

    def sign_in(self, token="tok-prof", code="good-code"):
        self.fake.next_token = token
        r = self.client.get(authmod.LOGIN + "?next=/web/index.html")
        self.assertEqual(r.status_code, 302, r.text)
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r.headers["location"]).query))
        return self.client.get(authmod.CALLBACK, params=dict(code=code, state=q["state"])), q

    # ---- the gate
    def test_without_sign_in_the_api_and_the_job_data_are_closed_and_the_page_is_open(self):
        for path in ("/api/jobs", "/api/hotspot-rules", "/data/index.json", "/data/jobs/x/job.json"):
            r = self.client.get(path)
            self.assertEqual(r.status_code, 401, path)
            self.assertIn("Sign in", r.json()["detail"])
        for method, path in (("POST", "/api/jobs"), ("POST", "/api/inspect"), ("POST", "/api/design-file"), ("POST", "/api/jobs/x/rerun")):
            self.assertEqual(self.client.request(method, path).status_code, 401, path)
        for path in ("/api/status", "/api/me", "/web/index.html", "/web/learn/learn.json", "/demo/index.json", "/web/config.json"):
            self.assertEqual(self.client.get(path).status_code, 200, path)
        self.assertEqual(self.client.get("/web/config.json").json()["deployment"], "hosted")

    def test_me_before_and_after(self):
        self.assertEqual(self.client.get("/api/me").json(), dict(sign_in_required=True, signed_in=False, user=None, login=authmod.LOGIN, logout=authmod.LOGOUT))
        r, _ = self.sign_in()
        self.assertEqual((r.status_code, r.headers["location"]), (302, "/web/index.html"))
        me = self.client.get("/api/me").json()
        self.assertEqual((me["signed_in"], me["user"]), (True, dict(username="prof", name="Prof X", email="prof@example.org")))
        self.assertEqual(self.client.get("/api/jobs").status_code, 200)

    # ---- who is let in
    def test_the_list_decides(self):
        r, _ = self.sign_in("tok-stranger")
        self.assertEqual(r.status_code, 403)
        self.assertIn("not on the list", r.text)
        self.assertEqual(self.client.get("/api/jobs").status_code, 401)
        r, _ = self.sign_in("tok-unverified")      # the e-mail is on the list but Hugging Face does not say it is verified
        self.assertEqual(r.status_code, 403)
        self.assertIn("verified", r.text)
        self.assertEqual(self.client.get("/api/me").json()["signed_in"], False)
        r, _ = self.sign_in("tok-byname")          # a user name on the list needs no e-mail, and case does not matter
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get("/api/me").json()["user"]["username"], "Teacher")

    def test_a_sign_in_that_was_not_started_here_or_was_tampered_with_is_refused(self):
        r = self.client.get(authmod.CALLBACK, params=dict(code="good-code", state="whatever"))
        self.assertEqual(r.status_code, 403)
        self.assertIn("not known any more", r.text)
        r = self.client.get(authmod.LOGIN)
        state = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r.headers["location"]).query))["state"]
        r = self.client.get(authmod.CALLBACK, params=dict(code="good-code", state=state + "x"))
        self.assertEqual(r.status_code, 403)
        self.assertIn("does not belong", r.text)
        r = self.client.get(authmod.LOGIN)
        self.client.cookies.set(authmod.PENDING, self.client.cookies[authmod.PENDING][:-3] + "AAA")   # damaged cookie
        self.assertEqual(self.client.get(authmod.CALLBACK, params=dict(code="good-code", state=state)).status_code, 403)
        self.client.cookies.clear()
        r, _ = self.sign_in(code="bad-code")
        self.assertEqual(r.status_code, 403)
        self.assertIn("did not accept", r.text)
        r = self.client.get(authmod.CALLBACK, params=dict(error="access_denied"))
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.client.get("/api/me").json()["signed_in"], False)

    def test_a_forged_or_expired_cookie_is_not_a_sign_in(self):
        self.sign_in()
        good = self.client.cookies[authmod.SESSION]
        self.client.cookies.clear()
        self.client.cookies.set(authmod.SESSION, good[:-2] + "AA")
        self.assertEqual(self.client.get("/api/jobs").status_code, 401)
        other = make_auth(self.fake, session_secret="another key").sign(dict(k="session", u="prof", n="", e="", exp=9e9))
        self.client.cookies.set(authmod.SESSION, other)
        self.assertEqual(self.client.get("/api/jobs").status_code, 401)
        self.client.cookies.set(authmod.SESSION, good)
        self.assertEqual(self.client.get("/api/jobs").status_code, 200)
        self.now[0] += 8 * 3600 + 1                 # the sign-in lasts eight hours
        self.assertEqual(self.client.get("/api/jobs").status_code, 401)
        self.client.cookies.set(authmod.SESSION, self.auth.sign(dict(k="pending", s="x", v="y", next="/", exp=9e9)))   # the cookie of an attempt is not a session
        self.assertEqual(self.client.get("/api/jobs").status_code, 401)

    def test_logout(self):
        self.sign_in()
        r = self.client.get(authmod.LOGOUT)
        self.assertEqual(r.status_code, 302)
        self.client.cookies.clear()
        self.assertEqual(self.client.get("/api/jobs").status_code, 401)

    # ---- the request that goes to Hugging Face
    def test_the_address_for_hugging_face_has_pkce_state_and_the_return_address(self):
        r = self.client.get(authmod.LOGIN + "?next=//evil.example/x")
        u = urllib.parse.urlsplit(r.headers["location"])
        q = dict(urllib.parse.parse_qsl(u.query))
        self.assertEqual(u.geturl().split("?")[0], META["authorization_endpoint"])
        self.assertEqual((q["response_type"], q["client_id"], q["redirect_uri"], q["code_challenge_method"]), ("code", "cid", "https://app.example" + authmod.CALLBACK, "S256"))
        self.assertIn("email", q["scope"].split())
        self.assertNotIn("csecret", r.headers["location"])
        cookie = r.headers["set-cookie"]
        self.assertTrue("HttpOnly" in cookie and "Secure" in cookie and "SameSite=lax" in cookie.replace("Lax", "lax"), cookie)
        pending = self.auth.unsign(self.client.cookies[authmod.PENDING])
        self.assertEqual(pending["next"], "/web/index.html")      # an address that leaves this site is not followed
        import hashlib
        self.assertEqual(q["code_challenge"], authmod._b64(hashlib.sha256(pending["v"].encode()).digest()))
        # and the secret goes only to the token address, in the Basic header
        r, _ = self.sign_in()
        token_calls = [c for c in self.fake.calls if c[1] == META["token_endpoint"]]
        self.assertEqual(len(token_calls), 1)
        self.assertTrue(token_calls[0][3]["Authorization"].startswith("Basic "))
        self.assertNotIn(b"csecret", token_calls[0][2])

    # ---- what a signed-in request does
    def test_a_request_from_another_site_is_refused_and_the_user_goes_into_the_job(self):
        self.sign_in()
        files = {"file": ("t.cif", make_cif().encode())}
        form = dict(target=["A:10-13"], binder_length="50-60", seed=["101"])
        r = self.client.post("/api/jobs", data=form, files=files, headers={"Origin": "https://evil.example"})
        self.assertEqual(r.status_code, 403)
        r = self.client.post("/api/jobs", data=form, files=files, headers={"Origin": "null"})
        self.assertEqual(r.status_code, 403)
        r = self.client.post("/api/jobs", data=form, files=files, headers={"Origin": "https://app.example"})
        self.assertEqual(r.status_code, 201, r.text)
        jid = r.json()["id"]
        wait_for(lambda: self.client.get(f"/api/jobs/{jid}").json()["status"] in ("done", "failed"))
        j = json.loads((self.data / "jobs" / jid / "job.json").read_text())
        self.assertEqual(j["user"], dict(name="Prof X (prof)", email="prof@example.org"))
        self.assertEqual(self.client.get(f"/data/jobs/{jid}/job.json").status_code, 200)
        self.assertIn("private", self.client.get(f"/data/jobs/{jid}/job.json").headers["cache-control"])


    def test_only_the_person_who_started_a_job_can_stop_it(self):
        self.sign_in()
        files = {"file": ("t.cif", make_cif().encode())}
        r = self.client.post("/api/jobs", data=dict(target=["A:10-13"], binder_length="50-60", seed=["101"]), files=files, headers={"Origin": "https://app.example"})
        jid = r.json()["id"]
        wait_for(lambda: self.client.get(f"/api/jobs/{jid}").json()["status"] in ("done", "failed"))
        jf = self.data / "jobs" / jid / "job.json"
        j = json.loads(jf.read_text())
        j["user"] = dict(name="Someone Else", email="other@example.org")
        jf.write_text(json.dumps(j))
        r = self.client.post(f"/api/jobs/{jid}/stop", headers={"Origin": "https://app.example"})
        self.assertEqual(r.status_code, 403, r.text)
        self.assertIn("only the person who started", r.json()["detail"])
        j["user"] = dict(name="Prof X (prof)", email="prof@example.org")
        jf.write_text(json.dumps(j))
        r = self.client.post(f"/api/jobs/{jid}/stop", headers={"Origin": "https://app.example"})
        self.assertEqual(r.status_code, 409)                                       # the owner may ask; the job is finished, so there is nothing to stop


TOKEN = "t" * 20 + "-A-made-up-test-token-" + "9" * 12      # made up for the tests; never a real secret


@unittest.skipUnless(HAVE, "FastAPI is not installed in this Python")
class ApiToken(unittest.TestCase):
    """The API token of the operator's scripts (APP_API_TOKEN): the same routes as a sign-in, a header instead of the cookie, no Origin check, jobs marked as the API client's."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = Path(self.tmp.name)
        self.env = mock.patch.dict(os.environ, {service.config.KEY_VAR: "test-value-not-a-key"})
        self.env.start()
        self.fake = FakeHF()
        self.auth = make_auth(self.fake, api_token=TOKEN)
        app = service.create_app(self.data, command=lambda jid: [sys.executable, "-c", STUB, str(self.data), jid, "ok"], grace_s=2.0, auth=self.auth, deployment="hosted")
        self.client = TestClient(app, base_url="https://app.example", follow_redirects=False)
        self.client.__enter__()
        self.ok = {"Authorization": "Bearer " + TOKEN}

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.env.stop()
        self.tmp.cleanup()

    def start_job(self, headers):
        r = self.client.post("/api/jobs", data=dict(target=["A:10-13"], binder_length="50-60", seed=["101"]), files={"file": ("t.cif", make_cif().encode())}, headers=headers)
        self.assertEqual(r.status_code, 201, r.text)
        jid = r.json()["id"]
        wait_for(lambda: self.client.get(f"/api/jobs/{jid}", headers=self.ok).json()["status"] in ("done", "failed"))
        return jid

    def test_the_token_opens_the_same_routes_as_a_sign_in_and_nothing_else_does(self):
        for path in ("/api/jobs", "/api/hotspot-rules", "/data/index.json"):
            self.assertEqual(self.client.get(path).status_code, 401, path)                     # nothing sent: closed
            self.assertEqual(self.client.get(path, headers=self.ok).status_code, 200, path)
        me = self.client.get("/api/me", headers=self.ok).json()
        self.assertEqual((me["signed_in"], me["via_api_token"], me["user"]["name"]), (True, True, "API client"))
        self.assertEqual(self.client.get("/api/me").json()["signed_in"], False)                # the token is not remembered: no cookie is set
        self.assertNotIn("set-cookie", self.client.get("/api/jobs", headers=self.ok).headers)

    def test_a_wrong_token_is_refused_with_its_own_sentence_even_with_a_good_cookie(self):
        self.assertIs(self.auth.bearer(mock.Mock(headers={"authorization": "Bearer ünïcödé-" + TOKEN})), False)   # not ASCII: refused, no error
        for bad in ("Bearer " + TOKEN[:-1], "Bearer " + TOKEN + "x", "Bearer ", "Bearer", "bearer wrong"):
            r = self.client.get("/api/jobs", headers={"Authorization": bad})
            self.assertEqual(r.status_code, 401, bad)
            self.assertIn("API token", r.json()["detail"], bad)
        self.assertEqual(self.client.get("/api/jobs", headers={"Authorization": "bearer " + TOKEN}).status_code, 200)   # the word Bearer in any case
        self.assertEqual(self.client.get("/api/jobs", headers={"Authorization": "Basic " + TOKEN}).status_code, 401)   # another scheme is not a token (and the sentence is the sign-in one)
        self.assertIn("Sign in", self.client.get("/api/jobs", headers={"Authorization": "Basic " + TOKEN}).json()["detail"])
        self.assertEqual(self.client.get("/api/jobs?token=" + TOKEN).status_code, 401)           # the address is never read for a token
        r, _ = SignIn.sign_in(self)                                                             # a person signs in with the cookie
        self.assertEqual(self.client.get("/api/jobs").status_code, 200)
        self.assertEqual(self.client.get("/api/jobs", headers={"Authorization": "Bearer wrong"}).status_code, 401)

    def test_the_token_needs_no_origin_and_the_job_is_the_api_clients(self):
        jid = self.start_job(self.ok)                                                          # no Origin header, as a script sends it
        j = json.loads((self.data / "jobs" / jid / "job.json").read_text())
        self.assertEqual(j["user"], dict(name="API client", email=""))
        self.assertEqual(self.client.get(f"/data/jobs/{jid}/job.json", headers=self.ok).status_code, 200)
        self.assertEqual(self.client.get(f"/api/jobs/{jid}/full-log", headers=self.ok).status_code, 200)
        self.assertEqual(self.client.get(f"/api/jobs/{jid}/download", headers=self.ok).status_code, 200)     # the zip of the whole job, behind the same gate
        self.assertEqual(self.client.get(f"/api/jobs/{jid}/download").status_code, 401)                    # no sign-in, no token: refused
        r = self.client.post("/api/jobs", data=dict(target=["A:10-13"], binder_length="50-60", seed=["101"]), files={"file": ("t.cif", make_cif().encode())},
                             headers=dict(self.ok, Origin="https://evil.example"))             # a header of another site does not matter to the token; the cookie still needs the Origin
        self.assertEqual(r.status_code, 201, r.text)

    def test_a_job_of_the_token_can_be_stopped_only_by_the_token_and_the_token_may_stop_any(self):
        jid = self.start_job(self.ok)
        r = self.client.post(f"/api/jobs/{jid}/stop", headers={"Origin": "https://app.example"})
        self.assertEqual(r.status_code, 401)                                                   # nobody signed in
        SignIn.sign_in(self)
        r = self.client.post(f"/api/jobs/{jid}/stop", headers={"Origin": "https://app.example"})
        self.assertEqual(r.status_code, 403, r.text)                                           # a signed-in person
        self.assertIn("API client", r.json()["detail"])
        self.client.cookies.clear()
        self.assertEqual(self.client.post(f"/api/jobs/{jid}/stop", headers=self.ok).status_code, 409)   # the token may ask; the job is finished
        # the other way round: the token stops a job of a person
        SignIn.sign_in(self)
        pid = self.start_job({"Origin": "https://app.example"})
        pf = self.data / "jobs" / pid / "job.json"
        p = json.loads(pf.read_text())
        self.assertEqual(p["user"]["email"], "prof@example.org")
        self.client.cookies.clear()
        self.assertEqual(self.client.post(f"/api/jobs/{pid}/stop", headers=self.ok).status_code, 409)   # not 403: the token is the operator's

    def test_a_signed_in_person_rerunning_a_job_of_the_token_owns_the_new_job(self):
        jid = self.start_job(self.ok)
        SignIn.sign_in(self)
        r = self.client.post(f"/api/jobs/{jid}/rerun", headers={"Origin": "https://app.example"})
        self.assertEqual(r.status_code, 201, r.text)
        new = r.json()["id"]
        wait_for(lambda: self.client.get(f"/api/jobs/{new}").json()["status"] in ("done", "failed"))
        self.assertEqual(json.loads((self.data / "jobs" / new / "job.json").read_text())["user"]["email"], "prof@example.org")

    def test_without_a_token_set_up_the_header_does_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            auth = make_auth(FakeHF())
            app = service.create_app(Path(tmp), command=lambda jid: [sys.executable, "-c", STUB, tmp, jid, "ok"], grace_s=2.0, auth=auth, deployment="hosted")
            with TestClient(app, base_url="https://app.example") as c:
                r = c.get("/api/jobs", headers={"Authorization": "Bearer " + TOKEN})
                self.assertEqual(r.status_code, 401)
                self.assertIn("Sign in", r.json()["detail"])
                self.assertIsNone(auth.bearer(mock.Mock(headers={"authorization": "Bearer " + TOKEN})))

    def test_the_token_is_not_kept_or_shown(self):
        self.assertNotIn(TOKEN, repr(vars(self.auth)))
        text = self.client.get("/api/status").text + self.client.get("/api/me", headers=self.ok).text + self.client.get("/api/jobs", headers=self.ok).text
        self.assertNotIn(TOKEN, text)


@unittest.skipUnless(HAVE, "FastAPI is not installed in this Python")
class NoGpu(unittest.TestCase):
    """The hosted version on a machine without a GPU (the free CPU Space) shows its pages and refuses jobs in a sentence; the local app does not ask."""
    def run_app(self, deployment, gpu):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {service.config.KEY_VAR: "test-value-not-a-key"}):
            app = service.create_app(Path(tmp), command=lambda jid: [sys.executable, "-c", STUB, tmp, jid, "ok"], grace_s=2.0, deployment=deployment, gpu_check=lambda: gpu)
            with TestClient(app) as c:
                status = c.get("/api/status").json()
                r = c.post("/api/jobs", data=dict(target=["A:10-13"], binder_length="50-60", seed=["101"]), files={"file": ("t.cif", make_cif().encode())})
                return status["gpu_visible"], r.status_code, r.json()
    def test_hosted_without_gpu(self):
        visible, code, body = self.run_app("hosted", False)
        self.assertEqual((visible, code), (False, 503))
        self.assertIn("no GPU", body["detail"])

    def test_hosted_with_gpu_and_local_without_asking(self):
        self.assertEqual(self.run_app("hosted", True)[:2], (True, 201))
        self.assertEqual(self.run_app("local", False)[:2], (None, 201))


class Settings(unittest.TestCase):
    @unittest.skipUnless(HAVE, "FastAPI is not installed")
    def test_from_env(self):
        self.assertIsNone(authmod.HfAuth.from_env({}))
        self.assertIsNone(authmod.HfAuth.from_env({"APP_AUTH": ""}))
        with self.assertRaisesRegex(ValueError, "APP_AUTH must be"):
            authmod.HfAuth.from_env({"APP_AUTH": "yes"})
        with self.assertRaisesRegex(ValueError, "OAUTH_CLIENT_ID"):
            authmod.HfAuth.from_env({"APP_AUTH": "hf", "APP_ALLOWED_USERS": "a"})
        with self.assertRaisesRegex(ValueError, "nobody is on the list"):
            authmod.HfAuth.from_env({"APP_AUTH": "hf", "OAUTH_CLIENT_ID": "i", "OAUTH_CLIENT_SECRET": "s"})
        a = authmod.HfAuth.from_env({"APP_AUTH": "hf", "OAUTH_CLIENT_ID": "i", "OAUTH_CLIENT_SECRET": "s", "APP_ALLOWED_EMAILS": " A@x.org; b@x.org ,", "APP_ALLOWED_USERS": "Me",
                                     "SPACE_HOST": "o-s.hf.space", "OAUTH_SCOPES": "openid profile email", "APP_SESSION_HOURS": "2"})
        self.assertEqual((a.allowed_emails, a.allowed_users, a.public_url, a.ttl), (("a@x.org", "b@x.org"), ("me",), "https://o-s.hf.space", 7200.0))
        base = {"APP_AUTH": "hf", "OAUTH_CLIENT_ID": "i", "OAUTH_CLIENT_SECRET": "s", "APP_ALLOWED_USERS": "me"}
        k = lambda **e: authmod.HfAuth.from_env(dict(base, **e)).key      # which secret signs the cookie: APP_SESSION_SECRET, else SPACE_SIGNING_SECRET, else the client secret
        self.assertEqual(k(SPACE_SIGNING_SECRET="space"), authmod.HfAuth("i", "x", allowed_users=["me"], session_secret="space").key)
        self.assertEqual(k(SPACE_SIGNING_SECRET="space", APP_SESSION_SECRET="own"), authmod.HfAuth("i", "x", allowed_users=["me"], session_secret="own").key)
        self.assertEqual(k(), authmod.HfAuth("i", "s", allowed_users=["me"]).key)
        self.assertIsNone(authmod.HfAuth.from_env(base)._api_digest)                       # no APP_API_TOKEN: no way in with a header
        self.assertIsNone(authmod.HfAuth.from_env(dict(base, APP_API_TOKEN="  ")) ._api_digest)
        with self.assertRaisesRegex(ValueError, "APP_API_TOKEN is too short"):
            authmod.HfAuth.from_env(dict(base, APP_API_TOKEN="short"))
        self.assertIsNotNone(authmod.HfAuth.from_env(dict(base, APP_API_TOKEN=TOKEN + "\n"))._api_digest)   # a newline pasted with the secret does not matter

    @unittest.skipUnless(HAVE, "FastAPI is not installed")
    def test_serve_refuses_to_listen_beyond_this_machine_without_sign_in(self):
        import subprocess
        env = {k: v for k, v in os.environ.items() if not k.startswith(("APP_", "OAUTH_"))}
        r = subprocess.run([sys.executable, "-I", str(HERE.parent / "server" / "service" / "serve.py"), "--host", "0.0.0.0", "--port", "0"], capture_output=True, text=True, timeout=60, env=env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Refusing to listen on 0.0.0.0 without a sign-in", r.stderr + r.stdout)
        # with the sign-in on but its settings missing, the reason is one plain line and not a traceback
        env["APP_AUTH"] = "hf"
        r = subprocess.run([sys.executable, "-I", str(HERE.parent / "server" / "service" / "serve.py"), "--host", "0.0.0.0", "--port", "0"], capture_output=True, text=True, timeout=60, env=env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Cannot start: sign-in needs OAUTH_CLIENT_ID", r.stderr + r.stdout)
        self.assertNotIn("Traceback", r.stderr + r.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=1)
