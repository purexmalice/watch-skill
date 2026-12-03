#!/usr/bin/env python3
"""Offline checks for watch.py against a fake Gemini server on localhost. No real key, no internet.
  python3 proof/test_unit.py
Covers: key in header never URL, retries with backoff, model fallback, no-quota skip, permission-denied
video, local file upload with PROCESSING then ACTIVE, length thresholds, key scrubbing, no-key message."""
import contextlib, importlib.util, io, json, os, subprocess, sys, tempfile, threading
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(os.path.dirname(HERE), "watch", "watch.py")
spec = importlib.util.spec_from_file_location("watch", SCRIPT)
w = importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
FAKE = "AIzaFAKEKEYFORTESTS000000000000000000"

STATE = {"seen": [], "gen": [], "file_polls": 0, "deleted": []}
MODELS = ["gemini-flash-latest", "gemini-3.8-flash", "gemini-2.5-pro", "gemini-3.8-flash-tts", "gemini-3.1-flash-image"]


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, obj, hdr=None):
        b = json.dumps(obj).encode()
        self.send_response(code)
        for k, v in (hdr or {}).items(): self.send_header(k, v)
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def _rec(self): STATE["seen"].append((self.command, self.path, self.headers.get("x-goog-api-key")))
    def do_GET(self):
        self._rec()
        if self.path.startswith("/v1beta/models"):
            return self._send(200, {"models": [{"name": "models/" + m, "supportedGenerationMethods": ["generateContent"]} for m in MODELS]})
        if self.path.startswith("/v1beta/files/"):
            STATE["file_polls"] += 1
            st = "FAILED" if STATE.get("file_fail") else ("ACTIVE" if STATE["file_polls"] >= 2 else "PROCESSING")
            return self._send(200, {"name": "files/abc", "uri": "http://x/files/abc", "mimeType": "video/mp4", "state": st})
        self._send(404, {})
    def do_DELETE(self):
        self._rec(); STATE["deleted"].append(self.path); self._send(STATE.get("del_code", 200), {})
    def do_POST(self):
        self._rec()
        n = int(self.headers.get("Content-Length", 0)); body = self.rfile.read(n)
        if self.path.startswith("/upload/v1beta/files"):
            return self._send(200, {}, {"X-Goog-Upload-URL": f"http://127.0.0.1:{self.server.server_port}/upload/session1"})
        if self.path.startswith("/upload/session1"):
            return self._send(200, {"file": {"name": "files/abc", "uri": "http://x/files/abc", "mimeType": "video/mp4", "state": "PROCESSING"}})
        if ":generateContent" in self.path:
            model = self.path.split("/models/")[1].split(":")[0]
            STATE["gen"].append((model, json.loads(body)))
            script = SCRIPTS.get(model, [(200, "ok")])
            idx = sum(1 for m, _ in STATE["gen"] if m == model) - 1
            code, val = script[min(idx, len(script) - 1)]
            if code == 200:
                return self._send(200, {"candidates": [{"content": {"parts": [{"text": val}]}}], "usageMetadata": {}})
            return self._send(code, {"error": {"code": code, "message": val}})
        self._send(404, {})

SCRIPTS = {}
srv = HTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
w.API = f"http://127.0.0.1:{srv.server_port}"
SLEEPS = []
w.time.sleep = lambda s: SLEEPS.append(s)
w.random.uniform = lambda a, b: 0
w.youtube_check = lambda vid: ("Fake title", FAKE_MIN[0])
FAKE_MIN = [5]
TR = {"mode": "ok"}   # what the stubbed transcript fetch does inside run(): ok | nocap | fail | boom
def fake_get_transcript(vid):
    if TR["mode"] == "nocap": raise w.NoTranscript({"title": "T", "seconds": 120})
    if TR["mode"] == "fail": raise w.FetchFailed("Couldn't reach YouTube (down).")
    return {"title": "Fake title", "seconds": 120, "chapters": [], "language": "en", "auto": True,
            "cues": [(0.0, "Hello and welcome"), (30.0, "now click the gear icon"), (95.0, "that's it")]}
REAL_GT = w.get_transcript
w.get_transcript = fake_get_transcript


def run(argv, scripts=None, minutes=5, env_key=FAKE):
    STATE.update(seen=[], gen=[], file_polls=0, deleted=[]); SLEEPS.clear(); SCRIPTS.clear(); SCRIPTS.update(scripts or {}); FAKE_MIN[0] = minutes
    os.environ["GEMINI_API_KEY"] = env_key
    out, err = io.StringIO(), io.StringIO()
    sys.argv = ["watch.py"] + argv
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = w.main()
    return code, out.getvalue(), err.getvalue()

results = []
def check(name, ok, detail=""):
    results.append((name, bool(ok), detail)); print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))

YT = "https://www.youtube.com/watch?v=oLmsKEkM58I"

# 1 happy path, key in header only, never in URL, never printed
code, out, err = run([YT, "--mode", "steps"])
check("happy path exit 0 and prints answer", code == 0 and "SOURCE:" in out and "ok" in out)
check("key sent as x-goog-api-key header on every call", STATE["seen"] and all(k == FAKE for _, _, k in STATE["seen"]))
check("key never appears in any URL", all(FAKE not in p for _, p, _ in STATE["seen"]))
check("key never printed to stdout or stderr", FAKE not in out + err)
check("YouTube link sent as fileData.fileUri", STATE["gen"][0][1]["contents"][0]["parts"][0]["fileData"]["fileUri"] == YT)
check("model order: latest flash first, pro last, tts/image excluded", w.model_order(MODELS) == ["gemini-flash-latest", "gemini-3.8-flash", "gemini-2.5-pro"], str(w.model_order(MODELS)))

# 2 backoff then success on same model
code, out, err = run([YT], {"gemini-flash-latest": [(503, "This model is currently experiencing high demand."), (503, "high demand"), (200, "recovered")]})
check("503 twice then success: retried on same model with growing waits", code == 0 and "recovered" in out and SLEEPS == [2, 4], str(SLEEPS))

# 3 fallback to next model after exhausting retries
code, out, err = run([YT], {"gemini-flash-latest": [(503, "busy")], "gemini-3.8-flash": [(200, "from second")]})
check("first model 503 x3 then fallback to next model", code == 0 and "from second" in out and "MODEL: gemini-3.8-flash" in out and [m for m, _ in STATE["gen"]].count("gemini-flash-latest") == 3)

# 4 no-quota 429 skips at once, 404 retired model skips at once
code, out, err = run([YT], {"gemini-flash-latest": [(404, "This model is no longer available to new users")], "gemini-3.8-flash": [(429, "You exceeded your current quota. limit: 0")], "gemini-2.5-pro": [(200, "pro answer")]})
check("404 and quota-0 models skipped with no waiting", code == 0 and "pro answer" in out and SLEEPS == [], str(SLEEPS))

# 5 everything busy: clear final message, exit 1
code, out, err = run([YT], {m: [(503, "busy")] for m in ["gemini-flash-latest", "gemini-3.8-flash", "gemini-2.5-pro"]})
check("all models busy: exit 1 with plain message", code == 1 and "Wait a few minutes" in err and "Traceback" not in err)
code, out, err = run([YT], {m: [(429, "You exceeded your current quota")] * 3 for m in ["gemini-flash-latest", "gemini-3.8-flash", "gemini-2.5-pro"]})
check("all models out of quota: says free-tier limit and reset time, not 'Google is busy'", code == 1 and "free daily limit is used up" in err and "midnight Pacific" in err and "Traceback" not in err)

# 6 private/removed video (403 on two models)
code, out, err = run([YT], {m: [(403, "The caller does not have permission")] for m in ["gemini-flash-latest", "gemini-3.8-flash", "gemini-2.5-pro"]})
check("403 on video: says private/removed, not 'bad key'", code == 1 and "private, removed" in err and "rejected the key" not in err)

# 7 bad key
code, out, err = run([YT], {"gemini-flash-latest": [(400, "API key not valid. Please pass a valid API key.")]})
check("bad key: clear message", code == 1 and "rejected the key" in err)

# 8 bad URL / missing file
code, out, err = run(["https://example.com/watch?v=abc"])
check("non-YouTube URL: clear message, no Gemini call", code == 1 and "YouTube link" in err and not STATE["gen"])
code, out, err = run(["/nope/not-here.mp4"])
check("missing file: clear message, no Gemini call", code == 1 and "can't find a file" in err and not STATE["gen"])

# 9 length thresholds
code, out, err = run([YT], minutes=120)
check("120 min video: warns, uses low media resolution", code == 0 and "Long video" in err and STATE["gen"][0][1]["generationConfig"].get("mediaResolution") == "MEDIA_RESOLUTION_LOW")
code, out, err = run([YT], minutes=200)
check("200 min video: refuses and suggests --start/--end", code == 1 and "--start" in err and not STATE["gen"])
code, out, err = run([YT, "--start", "10:00", "--end", "40:00"], minutes=600)
check("600 min video clipped to 30 min: allowed, offsets sent", code == 0 and STATE["gen"][0][1]["contents"][0]["parts"][0]["videoMetadata"] == {"startOffset": "600s", "endOffset": "2400s"})
code, out, err = run([YT], minutes=200); 
code, out, err = run([YT, "--force"], minutes=200)
check("--force overrides the length stop", code == 0)

# 10 local file upload: waits for ACTIVE, deletes copy
tmp = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False); tmp.write(b"x" * 2048); tmp.close()
code, out, err = run([tmp.name, "--mode", "ask", "--question", "what happens?"])
part0 = STATE["gen"][0][1]["contents"][0]["parts"][0]["fileData"] if STATE["gen"] else {}
check("local file: uploaded, polled until ACTIVE, then used", code == 0 and STATE["file_polls"] >= 2 and part0.get("fileUri") == "http://x/files/abc", err[-200:])
check("local file: uploaded copy deleted afterwards", STATE["deleted"] == ["/v1beta/files/abc"])
check("ask mode sends the question", "what happens?" in STATE["gen"][0][1]["contents"][0]["parts"][1]["text"])
os.unlink(tmp.name)
bad = tempfile.NamedTemporaryFile(suffix=".txt", delete=False); bad.write(b"hi"); bad.close()
code, out, err = run([bad.name])
check("non-video file rejected", code == 1 and "doesn't look like a video" in err)
os.unlink(bad.name)

# 11 scrub: an error that contains the key is hidden
w.KEY = FAKE
check("scrub() hides the key and any AIza-style key", FAKE not in w.scrub(f"boom {FAKE}") and "AIzaSyABCDEFGHIJKLMNOPQRSTUVWXYZ0123456" not in w.scrub("AIzaSyABCDEFGHIJKLMNOPQRSTUVWXYZ0123456"))

# 12 no key: separate process, clean env and cwd
with tempfile.TemporaryDirectory() as d:
    env = {k: v for k, v in os.environ.items() if "GEMINI" not in k and "GOOGLE_API" not in k}
    r = subprocess.run([sys.executable, SCRIPT, YT], cwd=d, env=env, capture_output=True, text=True)
    check("no key: exit 2 with setup steps", r.returncode == 2 and "aistudio.google.com/apikey" in r.stdout and ".env" in r.stdout)
    # .env next to script is read (copy script to temp dir with a .env)
    import shutil
    kit = os.path.join(d, "kit"); os.makedirs(kit); shutil.copy(SCRIPT, kit)
    open(os.path.join(kit, ".env"), "w").write(f"GEMINI_API_KEY={FAKE}\n")
    # Fully offline: the child process has urlopen replaced by a function that always fails, so no request leaves this machine.
    stub = ("import sys, runpy, urllib.request, urllib.error\n"
            "def _no(*a, **k): raise urllib.error.URLError('blocked in tests')\n"
            "urllib.request.urlopen = _no\n"
            "sys.argv = [sys.argv[1], '--check']\n"
            "sys.exit(runpy.run_path(sys.argv[0], run_name='__main__') and 0)\n")
    stub_path = os.path.join(d, "stub.py"); open(stub_path, "w").write(stub)
    r = subprocess.run([sys.executable, stub_path, os.path.join(kit, "watch.py")], cwd=d, env=env, capture_output=True, text=True, timeout=30)
    check(".env file is found and --check fails cleanly with the network down", "No Gemini key" not in r.stdout and "reach Gemini" in r.stderr and r.returncode == 1 and FAKE not in r.stdout + r.stderr, r.stdout[-200:] + r.stderr[-200:])

# 13 --check: success only on a real answer; unreachable network is a failure
code, out, err = run(["--check"])
check("--check with a working key: 'Key works', exit 0", code == 0 and "Key works" in out)
real_http = w.http
def fake_http(code_, j):
    return lambda *a, **k: (code_, {}, j)
w.http = fake_http(0, {"error": {"message": "network problem: down"}})
code, out, err = run(["--check"])
check("--check with Gemini unreachable: plain message, exit 1, never 'Key works'", code == 1 and "reach Gemini" in err and "internet connection" in err and "Key works" not in out + err)
w.http = fake_http(503, {"error": {"message": "busy"}})
code, out, err = run(["--check"])
check("--check with Gemini error 503: exit 1, never 'Key works'", code == 1 and "Key works" not in out + err)
w.http = fake_http(400, {"error": {"message": "API key not valid"}})
code, out, err = run(["--check"])
check("--check with a rejected key: exit 1 and says rejected", code == 1 and "rejected the key" in err and "Key works" not in out)
w.http = fake_http(200, {"models": []})
code, out, err = run(["--check"])
check("--check with a 200 but no models: exit 1", code == 1 and "Key works" not in out)
w.http = real_http

# 14 --out never writes the key to disk
leak = {"gemini-flash-latest": [(200, f"the step says use key {FAKE} and AIzaSyABCDEFGHIJKLMNOPQRSTUVWXYZ0123456")]}
with tempfile.TemporaryDirectory() as od:
    outp = os.path.join(od, "answer.md")
    code, out, err = run([YT, "--out", outp], leak)
    saved = open(outp, encoding="utf-8").read()
    check("--out file has the key redacted, same as stdout", code == 0 and FAKE not in saved and "AIzaSyABCDEF" not in saved and "[key hidden]" in saved and FAKE not in out + err)

# 15 forced model with zero free quota: says free-tier limit and reset time, not 'busy'
code, out, err = run([YT, "--model", "gemini-2.5-pro"], {"gemini-2.5-pro": [(429, "You exceeded your current quota. limit: 0")]})
check("forced model with no quota: free-tier limit + midnight Pacific, not 'busy'", code == 1 and "free daily limit is used up" in err and "midnight Pacific" in err and "busy" not in err.split("Detail:")[0], err[-300:])

# 16 git warning when the key file is inside a repo and not ignored
import shutil
if shutil.which("git"):
    with tempfile.TemporaryDirectory() as gd:
        subprocess.run(["git", "init", "-q", gd], check=True)
        envf = os.path.join(gd, ".env"); open(envf, "w").write("GEMINI_API_KEY=" + FAKE + "\n")
        def warn_text(path):
            buf = io.StringIO()
            with contextlib.redirect_stderr(buf):
                w.warn_if_key_file_not_ignored(path)
            return buf.getvalue()
        t = warn_text(envf)
        check("key file in a git repo, not ignored: plain warning, no key printed", "NOT ignoring" in t and FAKE not in t, t)
        open(os.path.join(gd, ".gitignore"), "w").write(".env\n")
        check("key file ignored by git: no warning", warn_text(envf) == "")
    with tempfile.TemporaryDirectory() as nd:
        envf = os.path.join(nd, ".env"); open(envf, "w").write("GEMINI_API_KEY=" + FAKE + "\n")
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            w.warn_if_key_file_not_ignored(envf)
        check("key file outside any git repo: no warning", buf.getvalue() == "")
else:
    print("SKIP git warning tests (git not installed)")

# 17 the shipped .gitignore covers the key file
for gi in (os.path.join(os.path.dirname(HERE), ".gitignore"), os.path.join(os.path.dirname(HERE), "watch", ".gitignore")):
    lines = open(gi).read().split()
    check("shipped " + os.path.relpath(gi, os.path.dirname(HERE)) + " ignores .env", ".env" in lines and "*.env" in lines and "!.env.example" in lines)

# 18 transcript route: no key needed, judge gives evidence, no captions = exit 3
CAP3 = '<?xml version="1.0"?><timedtext format="3"><body><p t="0" d="2000">Hello &amp; welcome</p><p t="2000" d="2000"><s>second</s><s t="500"> line</s></p><p t="4000" d="1000"> </p></body></timedtext>'
CAP1 = '<transcript><text start="1.5" dur="2">old &amp;amp; format</text></transcript>'
check("parse_captions reads format 3, joins words, skips blanks, unescapes", w.parse_captions(CAP3) == [(0.0, "Hello & welcome"), (2.0, "second line")], str(w.parse_captions(CAP3)))
check("parse_captions reads the older text format", w.parse_captions(CAP1) == [(1.5, "old & format")], str(w.parse_captions(CAP1)))
check("parse_captions on junk returns nothing", w.parse_captions("not xml") == [])
tk = [{"languageCode": "fr"}, {"languageCode": "en", "kind": "asr"}, {"languageCode": "en-US"}]
check("pick_track: human English beats auto English beats the rest", w.pick_track(tk)["languageCode"] == "en-US" and w.pick_track(tk[:2])["kind"] == "asr" and w.pick_track(tk[:1])["languageCode"] == "fr" and w.pick_track([]) is None)
check("chapters read from a description", w.chapters_from_description("Intro\n0:00 Start\n1:30 Middle\n12:05 End") == [(0, "Start"), (90, "Middle"), (725, "End")])
check("two stray timestamps in a description aren't chapters", w.chapters_from_description("0:00 a\n1:00 b") == [])

def mk(title, minutes, text, chapters=()):
    words = text.split(); n = max(len(words) // 10, 1)
    cues = [(i * minutes * 60.0 / n, " ".join(words[i * 10:(i + 1) * 10])) for i in range(n)]
    return {"title": title, "seconds": int(minutes * 60), "chapters": list(chapters), "cues": cues, "language": "en", "auto": True}
talk = " ".join(["so the idea behind a good subject line is that people decide fast and the whole story is about trust"] * 120)
click = " ".join(["now click here on this button and as you can see over here we drag the node down here like this"] * 40)
thin = " ".join(["okay"] * 60)
check("judge: talk-only sample is TRANSCRIPT_OK", w.judge(mk("How to write emails that sell (talk)", 10, talk))["verdict"] == "TRANSCRIPT_OK", str(w.judge(mk("x", 10, talk))))
check("judge: click-through software tutorial is NEEDS_VIDEO", w.judge(mk("Flow builder tutorial, full setup", 10, click))["verdict"] == "NEEDS_VIDEO")
check("judge: thin transcript on a long video leans to video", w.judge(mk("Untitled", 20, thin))["verdict"] in ("NEEDS_VIDEO", "UNSURE") and w.judge(mk("Untitled", 20, thin))["wpm"] < 10)
mid = w.judge(mk("Walkthrough", 10, talk + " " + " ".join(["click here"] * 25)))
check("judge: mixed sample lands in the middle, with reasons", mid["verdict"] in ("UNSURE", "NEEDS_VIDEO") and len(mid["reasons"]) >= 2)

def tr_run(argv, info=None, nocap=False):
    """Run main() on the transcript route with the key lookup booby-trapped and Gemini calls counted."""
    STATE.update(seen=[], gen=[]); calls = []
    real = (w.fetch_player, w.fetch_text, w.load_key)
    player = {"videoDetails": {"title": (info or {}).get("title", "A talk"), "lengthSeconds": "120", "shortDescription": ""},
              "captions": None if nocap else {"playerCaptionsTracklistRenderer": {"captionTracks": [{"languageCode": "en", "baseUrl": "https://example.invalid/t?v=1&fmt=srv3"}]}}}
    w.get_transcript = REAL_GT
    w.fetch_player = lambda vid: player
    w.fetch_text = lambda url: (calls.append(url), CAP3)[1]
    def boom(): raise AssertionError("key lookup on the transcript route")
    w.load_key = boom
    os.environ.pop("GEMINI_API_KEY", None)
    out, err = io.StringIO(), io.StringIO(); sys.argv = ["watch.py"] + argv
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = w.main()
    finally:
        w.fetch_player, w.fetch_text, w.load_key = real
        w.get_transcript = fake_get_transcript
    return code, out.getvalue(), err.getvalue(), calls

code, out, err, calls = tr_run([YT, "--transcript"])
check("--transcript with no key: exit 0, prints title, length and timestamped text, no routing signals", code == 0 and "TITLE: A talk" in out and "LENGTH: 02:00" in out and "VISUAL SIGNALS:" not in out and "[00:00] Hello & welcome second line" in out and "No Gemini key" not in out + err, out + err)
check("--transcript never calls Gemini and strips fmt= from the caption url", not STATE["seen"] and calls and "fmt=" not in calls[0])
code, out, err, calls = tr_run([YT, "--judge"])
check("--judge (diagnostic) prints the stats only, no transcript body, exit 0", code == 0 and "VISUAL SIGNALS:" in out and "TRANSCRIPT:" not in out)
code, out, err, calls = tr_run([YT, "--transcript"], nocap=True)
check("--transcript, no captions: exit 3 with a plain message pointing at Gemini", code == 3 and "NO_TRANSCRIPT" in err and "Gemini" in err and "Traceback" not in err, err)
code, out, err, calls = tr_run(["https://example.com/x", "--transcript"])
check("--transcript on a non-YouTube link: exit 1, plain message", code == 1 and "YouTube link" in err)
code, out, err, calls = tr_run(["/some/video.mp4", "--transcript"])
check("--transcript on a video file: exit 3 (needs Gemini), not a crash", code == 3 and "Gemini" in err)
with tempfile.TemporaryDirectory() as d:
    env = {k: v for k, v in os.environ.items() if "GEMINI" not in k and "GOOGLE_API" not in k}
    r = subprocess.run([sys.executable, SCRIPT, YT], cwd=d, env=env, capture_output=True, text=True)
    check("exit 2 (no key) still fires on the Gemini route", r.returncode == 2)

# 19 fetch failure is not "no captions"; delete is checked; --fps request shape
import urllib.error
def fail_run(argv, player_exc=None, text_exc=None, text=CAP3):
    real = (w.fetch_player, w.fetch_text, w.load_key)
    player = {"videoDetails": {"title": "T", "lengthSeconds": "120", "shortDescription": ""},
              "captions": {"playerCaptionsTracklistRenderer": {"captionTracks": [{"languageCode": "en", "baseUrl": "https://example.invalid/t"}]}}}
    def fp(vid):
        if player_exc: raise player_exc
        return player
    def ft(url):
        if text_exc: raise text_exc
        return text
    w.get_transcript = REAL_GT
    w.fetch_player, w.fetch_text = fp, ft
    os.environ.pop("GEMINI_API_KEY", None)
    out, err = io.StringIO(), io.StringIO(); sys.argv = ["watch.py"] + argv
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = w.main()
    finally:
        w.fetch_player, w.fetch_text, w.load_key = real
        w.get_transcript = fake_get_transcript
    return code, out.getvalue(), err.getvalue()
code, out, err = fail_run([YT, "--transcript"], player_exc=w.FetchFailed("Couldn't reach YouTube (down)."))
check("fetch failure: exit 4 (not 3), says it doesn't mean no captions, says retry or use Gemini, no paste step", code == 4 and "FETCH_FAILED" in err and "doesn't mean" in err and "Show transcript" not in err and "paste" not in err and "NO_TRANSCRIPT" not in err, err)
code, out, err = fail_run([YT, "--transcript"], text_exc=urllib.error.URLError("boom"))
check("caption download fails: exit 4, not 3", code == 4 and "couldn't download" in err)
code, out, err = fail_run([YT, "--transcript"], text="<garbage")
check("captions exist but unreadable: exit 4, not 3", code == 4 and "FETCH_FAILED" in err)

code, out, err = run(["--delete", "files/abc"])
check("--delete removes the file and says so", code == 0 and "Deleted files/abc" in out and STATE["deleted"] == ["/v1beta/files/abc"])
code, out, err = run(["--delete", "../etc"])
check("--delete refuses a name that isn't files/...", code == 1 and not STATE["deleted"])
tmp = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False); tmp.write(b"x" * 2048); tmp.close()
STATE["del_code"] = 500
code, out, err = run([tmp.name])
check("upload copy not deleted: still succeeds, warns 48 hours and gives the --delete command", code == 0 and "48 hours" in err and "--delete files/abc" in err and FAKE not in err, err)
STATE["del_code"] = 200
code, out, err = run([tmp.name])
check("upload copy deleted: no warning", code == 0 and "48 hours" not in err)
STATE["file_fail"] = True
code, out, err = run([tmp.name])
check("upload lands but processing fails: copy still deleted, clear error", code == 1 and STATE["deleted"] == ["/v1beta/files/abc"] and "couldn't process" in err, err)
STATE["file_fail"] = False
os.unlink(tmp.name)

code, out, err = run([YT, "--start", "7:00", "--end", "8:30", "--fps", "4"])
check("--fps with a range: videoMetadata has offsets and fps 4", code == 0 and STATE["gen"][0][1]["contents"][0]["parts"][0]["videoMetadata"] == {"startOffset": "420s", "endOffset": "510s", "fps": 4.0}, str(STATE["gen"][0][1]["contents"][0]["parts"][0].get("videoMetadata")))
code, out, err = run([YT, "--fps", "3"])
check("--fps alone: videoMetadata is just fps", STATE["gen"][0][1]["contents"][0]["parts"][0]["videoMetadata"] == {"fps": 3.0})
code, out, err = run([YT])
check("no --fps: no videoMetadata at all (default 1 fps)", "videoMetadata" not in STATE["gen"][0][1]["contents"][0]["parts"][0])
code, out, err = run([YT, "--fps", "30"])
check("--fps out of range: exit 1, no Gemini call", code == 1 and "--fps" in err and not STATE["gen"])
code, out, err = run([YT, "--fps", "0"])
check("--fps 0: exit 1", code == 1 and not STATE["gen"])
code, out, err = run([YT, "--fps", "5"], minutes=60)
check("--fps 5 on a long video warns about quota", code == 0 and "quota" in err)

# 20 default mode: Gemini AND transcript together, every YouTube run (JT 12-03)
TR["mode"] = "ok"
code, out, err = run([YT])
check("default YouTube run: Gemini answer and transcript are both in the output", code == 0 and "=== GEMINI WATCH" in out and "=== TRANSCRIPT" in out and "[00:30] now click the gear icon" in out and len(STATE["gen"]) == 1, out)
check("default run: Gemini section comes first, transcript after, no routing signals", out.index("=== GEMINI WATCH") < out.index("=== TRANSCRIPT") and "VISUAL SIGNALS" not in out)
code, out, err = run([YT, "--start", "0:20", "--end", "0:40"])
check("default run with a range: transcript is clipped to the same range", code == 0 and "now click the gear icon" in out and "Hello and welcome" not in out and "that's it" not in out, out)
TR["mode"] = "nocap"
code, out, err = run([YT])
check("no captions: Gemini still runs, output says the transcript isn't available, exit 0", code == 0 and "=== GEMINI WATCH" in out and "Not available: this video has no captions" in out and "TRANSCRIPT:" in err and len(STATE["gen"]) == 1, out + err)
TR["mode"] = "fail"
code, out, err = run([YT])
check("transcript fetch fails: Gemini still runs and the run isn't failed", code == 0 and "=== GEMINI WATCH" in out and "Not available" in out)
TR["mode"] = "ok"
code, out, err = run([YT, "--mode", "ask", "--question", "which tool?"])
check("--mode ask on a YouTube link: Gemini only, no transcript block", code == 0 and "=== TRANSCRIPT" not in out and "=== GEMINI" not in out)
tmp2 = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False); tmp2.write(b"x" * 2048); tmp2.close()
code, out, err = run([tmp2.name])
check("local file: Gemini only, no transcript block, no transcript fetch", code == 0 and "=== TRANSCRIPT" not in out)
os.unlink(tmp2.name)
code, out, err = run([YT], {"gemini-flash-latest": [(429, "You exceeded your current quota, limit: 0")], "gemini-3.8-flash": [(429, "You exceeded your current quota, limit: 0")], "gemini-2.5-pro": [(429, "You exceeded your current quota, limit: 0")]})
check("daily limit hit: exit 1 with the plain limit message (the agent then falls back to --transcript)", code == 1 and "free daily limit is used up" in err)
check("daily limit hit: the plain line says it resets tomorrow", "resets tomorrow" in err)
check("daily limit hit: progress saved and the message says the next run picks up", "Your place is saved" in err, err[-300:])
_pf = os.path.join(os.path.dirname(SCRIPT), ".progress")
check("daily limit hit: progress file holds the transcript", os.path.isdir(_pf) and any(f.endswith(".json") for f in os.listdir(_pf)))
code, out, err = run([YT])
check("rerun after the reset: reuses the saved transcript, finishes, and clears the progress file", code == 0 and "=== GEMINI WATCH" in out and "Picking up where the last run stopped" in err and not any(f.endswith(".json") for f in os.listdir(_pf)), err[-300:])
import shutil as _sh; _sh.rmtree(_pf, ignore_errors=True)
with tempfile.TemporaryDirectory() as d:
    env = {k: v for k, v in os.environ.items() if "GEMINI" not in k and "GOOGLE_API" not in k}
    r = subprocess.run([sys.executable, SCRIPT, "--help"], cwd=d, env=env, capture_output=True, text=True)
    check("--help says Gemini plus transcript by default and --transcript is the fallback only", "FALLBACK ONLY" in " ".join(r.stdout.split()) and "free transcript comes with it" in " ".join(r.stdout.split()), r.stdout[:300])

bad = [n for n, ok, _ in results if not ok]
print(f"\n{len(results) - len(bad)}/{len(results)} passed")
sys.exit(1 if bad else 0)
