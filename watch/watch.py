#!/usr/bin/env python3
"""watch.py - have Gemini watch a video (picture and sound) and pull its free transcript, together.

Run these from the folder that holds this file (the watch folder). From the kit root, use watch/watch.py.

  python3 watch.py "https://www.youtube.com/watch?v=..."            DEFAULT: Gemini watches, plus the free transcript for exact wording
  python3 watch.py "https://youtu.be/..." --mode ask --question "What tool did they use?"
  python3 watch.py ./recording.mp4 --mode steps                      local file (Gemini only, a file has no transcript)
  python3 watch.py --check                                           test your key
  python3 watch.py "https://youtu.be/..." --transcript               FALLBACK ONLY: transcript alone, no key, no Gemini

Every video gets both: Gemini for what's on screen and said, the transcript for the exact words. --transcript is only for when
Gemini can't run (no key yet, daily limit hit, too long). Exit 2 = no key. Exit 3 = no captions (--transcript only).
Python standard library only. The Gemini key comes from GEMINI_API_KEY (environment) or a .env file
next to this script. It is sent in the x-goog-api-key header and is never printed.
"""
import argparse, html, json, mimetypes, os, random, re, subprocess, sys, time
import urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

API = "https://generativelanguage.googleapis.com"
HERE = os.path.dirname(os.path.abspath(__file__))
RETRY_CODES = {429, 500, 502, 503, 504}
PREFERRED = ["gemini-flash-latest", "gemini-2.5-flash", "gemini-pro-latest"]   # used only if the model list can't be read
SKIP_WORDS = ("tts", "image", "embedding", "live", "audio", "customtools", "omni", "robotics", "computer-use", "lite", "banana", "lyria", "imagen", "veo", "gemma", "learnlm", "deep-research")
WARN_MIN, STOP_MIN = 90, 180   # minutes: warn above the first, refuse above the second unless --force
VIDEO_EXT = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".mpg", ".mpeg", ".wmv", ".flv", ".3gp", ".m4v",
             ".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}

STEPS_PROMPT = """Watch this whole video closely, then write the method as a step-by-step guide someone could follow without seeing the video.

Rules:
- Cover every action in order: each click, menu, button, setting, toggle, command, file name, value and on-screen text. Quote on-screen text exactly.
- Put a timestamp in [MM:SS] (or [H:MM:SS]) at the start of every step.
- Include what the speaker says only when it explains why a step matters or changes what you should do.
- If something isn't shown or you can't read it, write "not shown" or "unclear". Never guess a value.
- Don't include sponsor reads or intros unless they change the method.

Format:
GOAL: one sentence on what the video teaches you to do.
NEEDS: tools, accounts, files and settings required before step 1.
STEPS: numbered, each with [timestamp], the exact action, and the exact setting or text involved.
PITFALLS: mistakes, warnings or "don't do this" moments from the video, with timestamps.
NOT SHOWN: anything a person would need that the video skips.
"""

ASK_PROMPT = """Watch this video, then answer the question below using only what the video shows or says.
Put a timestamp in [MM:SS] next to every claim. If the video doesn't cover it, say so.

Question: {q}
"""

KEY = None


class WatchError(Exception):
    pass


class QuotaError(WatchError):
    """Gemini's free limit is used up (429). The transcript half is saved so the next run picks up from there."""


def scrub(text):
    text = str(text)
    if KEY:
        text = text.replace(KEY, "[key hidden]")
    return re.sub(r"AIza[0-9A-Za-z_\-]{20,}", "[key hidden]", text)


def say(msg):
    print(scrub(msg), file=sys.stderr, flush=True)


# ---------------- key ----------------
def read_env_file(path):
    out = {}
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                if k.startswith("export "):
                    k = k[7:].strip()
                out[k] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return out


KEY_FILE = None   # the .env file the key was read from, if any


def load_key():
    global KEY_FILE
    KEY_FILE = None
    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        if os.environ.get(name, "").strip():
            return os.environ[name].strip()
    for d in (HERE, os.path.dirname(HERE), os.getcwd()):
        path = os.path.join(d, ".env")
        env = read_env_file(path)
        for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
            if env.get(name):
                KEY_FILE = path
                return env[name]
    return None


def warn_if_key_file_not_ignored(path=None):
    """If the key file sits inside a git repo and git isn't ignoring it, say so. Never fails the run."""
    path = path or KEY_FILE
    if not path or not os.path.isfile(path):
        return
    try:
        r = subprocess.run(["git", "check-ignore", "-q", "--", os.path.basename(path)],
                           cwd=os.path.dirname(os.path.abspath(path)), capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return   # no git, or git is stuck: nothing to say
    if r.returncode == 1:   # 0 = ignored, 128 = not in a git repo
        say(f"Warning: {path} holds your Gemini key, and Git is NOT ignoring it. If you commit or push this folder, your key goes with it.\n"
            "Fix: add a line that says .env to the .gitignore in that folder (the kit ships one), or move the key to a GEMINI_API_KEY environment variable.")


NO_KEY_MSG = """No Gemini key found. Setup takes about two minutes and it's free:
  1. Go to https://aistudio.google.com/apikey and sign in with a Google account.
  2. Click "Create API key" and copy it.
  3. In the folder that holds watch.py, make a file named .env with one line:
       GEMINI_API_KEY=paste-your-key-here
     (or set the GEMINI_API_KEY environment variable).
Your AI can save the key into that file for you, or you can put it there yourself.
If it ever leaks, delete it at https://aistudio.google.com/apikey and make a new one.
Then run the same command again."""


# ---------------- http ----------------
def http(method, url, body=None, headers=None, timeout=600, raw=False):
    h = {"x-goog-api-key": KEY}
    h.update(headers or {})
    data = body
    if isinstance(body, (dict, list)):
        data = json.dumps(body).encode()
        h.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            payload = r.read()
            if raw:
                return r.status, dict(r.headers), payload
            return r.status, dict(r.headers), (json.loads(payload) if payload else {})
    except urllib.error.HTTPError as e:
        payload = e.read()
        try:
            j = json.loads(payload)
        except ValueError:
            j = {"error": {"message": payload[:300].decode("utf-8", "replace")}}
        return e.code, dict(e.headers), j
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
        return 0, {}, {"error": {"message": f"network problem: {getattr(e, 'reason', e)}"}}


def err_msg(j):
    try:
        return j["error"].get("message", "")[:300]
    except Exception:
        return ""


# ---------------- models ----------------
def list_models():
    names, tok = [], None
    for _ in range(4):
        url = f"{API}/v1beta/models?pageSize=200" + (f"&pageToken={tok}" if tok else "")
        code, _, j = http("GET", url, timeout=60)
        if code != 200:
            if code in (400, 401, 403):
                raise WatchError(f"Gemini rejected the key ({code}): {err_msg(j)}\nCheck it at https://aistudio.google.com/apikey")
            return None
        for m in j.get("models", []):
            if "generateContent" in m.get("supportedGenerationMethods", []):
                names.append(m["name"].replace("models/", ""))
        tok = j.get("nextPageToken")
        if not tok:
            break
    return names


def check_key():
    """For --check. Success only on a real 200 answer from Gemini that lists usable models."""
    code, _, j = http("GET", f"{API}/v1beta/models?pageSize=200", timeout=30)
    if code == 0:
        raise WatchError("Couldn't reach Gemini, so I can't tell if your key works. Check your internet connection and try again.")
    if code in (400, 401, 403):
        raise WatchError(f"Gemini rejected the key ({code}): {err_msg(j)}\nCheck it at https://aistudio.google.com/apikey")
    if code != 200:
        raise WatchError(f"Gemini answered with an error ({code}), so I can't tell if your key works. Wait a few minutes and run --check again.")
    names = [m["name"].replace("models/", "") for m in j.get("models", [])
             if "generateContent" in m.get("supportedGenerationMethods", [])]
    if not names:
        raise WatchError("Gemini answered, but it listed no models for this key. Make a new key at https://aistudio.google.com/apikey")
    return names


def _ver(name):
    m = re.search(r"gemini-(\d+(?:\.\d+)?)", name)
    return float(m.group(1)) if m else 0.0


def model_order(listed, forced=None):
    """Newest flash models first (fast, and free-tier friendly), then pro. Google retires old
    names for new users, so this reads the live list instead of trusting a fixed one."""
    if forced:
        return [forced]
    if not listed:
        return list(PREFERRED)
    ok = [n for n in listed if ("flash" in n or "pro" in n) and not any(w in n for w in SKIP_WORDS)]

    def group(kind):
        alias = [n for n in ok if n == f"gemini-{kind}-latest"]
        stable = sorted((n for n in ok if kind in n and n not in alias and "preview" not in n and "exp" not in n), key=_ver, reverse=True)
        pre = sorted((n for n in ok if kind in n and n not in alias and n not in stable), key=_ver, reverse=True)
        return alias + stable + pre
    return group("flash") + group("pro")


# ---------------- sources ----------------
YT_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")


def youtube_id(s):
    try:
        u = urllib.parse.urlparse(s.strip())
    except ValueError:
        return None
    host = (u.hostname or "").lower().removeprefix("www.").removeprefix("m.")
    vid = None
    if host == "youtu.be":
        vid = u.path.strip("/").split("/")[0]
    elif host in ("youtube.com", "music.youtube.com", "youtube-nocookie.com"):
        if u.path == "/watch":
            vid = urllib.parse.parse_qs(u.query).get("v", [None])[0]
        else:
            m = re.match(r"^/(shorts|embed|live|v)/([^/?]+)", u.path)
            vid = m.group(2) if m else None
    return vid if vid and YT_ID.match(vid) else None


def is_url(s):
    return re.match(r"^https?://", s.strip(), re.I) is not None


def youtube_check(vid):
    """Best-effort: is the video findable, and how long is it? Never fatal except for a clear 404."""
    url = f"https://www.youtube.com/watch?v={vid}"
    oe = f"https://www.youtube.com/oembed?format=json&url={urllib.parse.quote(url, safe='')}"
    title, minutes = None, None
    try:
        with urllib.request.urlopen(urllib.request.Request(oe, headers={"User-Agent": "Mozilla/5.0"}), timeout=15) as r:
            title = json.loads(r.read()).get("title")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise WatchError("YouTube says that video doesn't exist or was removed. Check the link.")
        if e.code in (401, 403):
            say("Heads up: this video may be private or have embedding turned off. Gemini only reads public videos. Trying anyway.")
    except Exception:
        pass
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en"})
        with urllib.request.urlopen(req, timeout=15) as r:
            page = r.read(2_000_000).decode("utf-8", "replace")
        m = re.search(r'"lengthSeconds":"(\d+)"', page)
        if m:
            minutes = int(m.group(1)) / 60
        if re.search(r'"status":"(LOGIN_REQUIRED|UNPLAYABLE|ERROR)"', page) and not m:
            say("Heads up: YouTube shows this video as unavailable or private. Gemini only reads public videos. Trying anyway.")
    except Exception:
        pass
    return title, minutes


def to_seconds(t):
    if t is None:
        return None
    t = str(t).strip().lower().rstrip("s")
    if re.match(r"^\d+(\.\d+)?$", t):
        return int(float(t))
    parts = t.split(":")
    if all(p.isdigit() for p in parts) and 1 < len(parts) <= 3:
        n = 0
        for p in parts:
            n = n * 60 + int(p)
        return n
    raise WatchError(f"Couldn't read the time '{t}'. Use seconds (90) or MM:SS (1:30).")


def upload_file(path):
    ext = os.path.splitext(path)[1].lower()
    if ext not in VIDEO_EXT:
        raise WatchError(f"'{ext or path}' doesn't look like a video or audio file. Try .mp4, .mov, .webm or .mkv.")
    size = os.path.getsize(path)
    if size == 0:
        raise WatchError("That file is empty.")
    if size > 2 * 1024**3:
        raise WatchError("That file is over 2 GB, the free-tier upload limit. Trim or compress it first.")
    mime = mimetypes.guess_type(path)[0] or "video/mp4"
    say(f"Uploading {os.path.basename(path)} ({size/1e6:.1f} MB) to Gemini...")
    start_h = {"X-Goog-Upload-Protocol": "resumable", "X-Goog-Upload-Command": "start",
               "X-Goog-Upload-Header-Content-Length": str(size), "X-Goog-Upload-Header-Content-Type": mime}
    code, hdr, j = 0, {}, {}
    for attempt in range(4):
        code, hdr, j = http("POST", f"{API}/upload/v1beta/files", {"file": {"display_name": os.path.basename(path)[:80]}},
                            start_h, timeout=120)
        if code not in RETRY_CODES and code != 0:
            break
        nap(attempt, code)
    if code != 200:
        raise WatchError(f"Upload didn't start ({code}): {err_msg(j)}")
    up = next((v for k, v in hdr.items() if k.lower() == "x-goog-upload-url"), None)
    if not up:
        raise WatchError("Upload didn't start: Gemini gave no upload address.")
    with open(path, "rb") as f:
        req = urllib.request.Request(up, data=f, method="POST", headers={
            "x-goog-api-key": KEY, "Content-Length": str(size), "X-Goog-Upload-Offset": "0",
            "X-Goog-Upload-Command": "upload, finalize"})
        try:
            with urllib.request.urlopen(req, timeout=1800) as r:
                info = json.loads(r.read())["file"]
        except urllib.error.HTTPError as e:
            raise WatchError(f"Upload failed ({e.code}): {err_msg(json.loads(e.read() or b'{}'))}")
        except (urllib.error.URLError, OSError) as e:
            raise WatchError(f"Upload failed: {getattr(e, 'reason', e)}")
    name, state = info["name"], info.get("state", "PROCESSING")
    try:
        return _wait_active(name, state, info)
    except WatchError:
        # The upload landed but processing failed: remove the copy so it doesn't sit on Google's side.
        if not delete_file(name):
            delete_failed_note(name)
        raise


def _wait_active(name, state, info):
    deadline = time.time() + 900
    while state != "ACTIVE":
        if state == "FAILED":
            raise WatchError("Gemini couldn't process that file. Try re-saving it as an .mp4.")
        if time.time() > deadline:
            raise WatchError("Gemini is still processing the file after 15 minutes. Try again later or use a shorter clip.")
        say(f"Waiting for Gemini to process the file ({state})...")
        time.sleep(5)
        code, _, j = http("GET", f"{API}/v1beta/{name}", timeout=60)
        if code == 200:
            info, state = j, j.get("state", state)
        elif code not in RETRY_CODES and code != 0:
            raise WatchError(f"Couldn't check the file ({code}): {err_msg(j)}")
    return info


def delete_file(name):
    """True only if Gemini confirmed the delete. A file already gone (404) counts as deleted."""
    try:
        code, _, _ = http("DELETE", f"{API}/v1beta/{name}", timeout=30)
    except Exception:
        return False
    return code in (200, 204, 404)


def delete_failed_note(name):
    say(f"Heads up: Gemini didn't confirm deleting your uploaded copy ({name}). It can stay on Google's side for up to 48 hours, then Google deletes it by itself.\n"
        f"To delete it now, run: python3 watch.py --delete {name}\n"
        "If you want, keep private recordings out of this route.")


# ---------------- generate ----------------
def nap(attempt, code=None):
    wait = min(2 ** (attempt + 1), 30) + random.uniform(0, 1.5)
    say(f"Gemini is busy{f' ({code})' if code else ''}. Retrying in {wait:.0f}s...")
    time.sleep(wait)


def generate(models, parts, low_res, is_youtube=False, tries=3):
    body = {"contents": [{"role": "user", "parts": parts}], "generationConfig": {"temperature": 0.2}}
    if low_res:
        body["generationConfig"]["mediaResolution"] = "MEDIA_RESOLUTION_LOW"
    last = ""
    perm = 0
    quota = 0
    for mi, model in enumerate(models):
        for attempt in range(tries):
            code, _, j = http("POST", f"{API}/v1beta/models/{model}:generateContent", body, timeout=900)
            if code == 200:
                cands = j.get("candidates") or []
                text = "".join(p.get("text", "") for c in cands[:1] for p in (c.get("content") or {}).get("parts", []))
                if text.strip():
                    return model, text.strip(), j.get("usageMetadata", {})
                block = (j.get("promptFeedback") or {}).get("blockReason") or (cands[0].get("finishReason") if cands else "empty")
                last = f"{model} returned no text ({block})"
                break
            msg = err_msg(j)
            last = f"{model}: {code} {msg}"
            if code in (400, 401) and re.search(r"API key|credential", msg, re.I):
                raise WatchError(f"Gemini rejected the key ({code}). Check it at https://aistudio.google.com/apikey")
            if code == 403 and is_youtube and re.search(r"does not have permission", msg, re.I):
                perm += 1
                if perm >= 2 or mi == len(models) - 1:
                    raise WatchError("Gemini couldn't open that video. It's probably private, removed, or age or region restricted. Gemini only reads public YouTube videos.")
                break
            if code == 400 and re.search(r"token|too long|exceeds|limit", msg, re.I):
                raise WatchError("That video is too long for one pass. Re-run with --start and --end to watch part of it (for example --start 0:00 --end 45:00).")
            if code == 400 and re.search(r"video|youtube|uri|private|unavailable|not (found|accessible|supported)", msg, re.I):
                raise WatchError(f"Gemini couldn't open that video. It only reads public YouTube videos (not private, unlisted-by-request or removed). Detail: {msg}")
            if code in (404,) or (code == 400 and re.search(r"model|not supported|not found", msg, re.I)):
                break   # this model can't do it, try the next
            if code == 429:
                quota += 1
            if code == 429 and re.search(r"limit: 0|no free|billing", msg, re.I):
                break   # this model has no quota on your plan, move on at once
            if code in RETRY_CODES or code == 0:
                if attempt < (1 if code == 429 else tries - 1):
                    nap(attempt, code or "network")
                    continue
                break
            raise WatchError(f"Gemini error {code}: {msg}")
        if mi < len(models) - 1:
            say(f"{model} didn't work ({last[len(model)+2:len(model)+40] or 'no answer'}). Switching to {models[mi + 1]}...")
    if quota >= max(2, len(models) // 2) or (len(models) == 1 and quota >= 1):
        raise QuotaError("Gemini's free daily limit is used up, it resets tomorrow. The free tier also has a per-minute limit, and video uses a lot of both.\nThe daily limit resets at midnight Pacific time (3 a.m. Eastern). A per-minute limit clears in about a minute.\nIf you forced a model with --model, that model may have no free quota at all: leave --model off, or turn on billing in AI Studio.\nDetail: " + last)
    raise WatchError(f"Gemini couldn't answer right now after trying {len(models)} model(s). Last error: {last}\nThis is usually Google being busy. Wait a few minutes and run it again.")


# ---------------- transcript (free; the fallback, and the exact-words half of every run) ----------------
EXIT_NO_TRANSCRIPT = 3   # no captions exist (--transcript only)
EXIT_FETCH_FAILED = 4    # captions may exist but couldn't be fetched (network, or YouTube changed): retry, or use Gemini
INNERTUBE = "https://www.youtube.com/youtubei/v1/player?prettyPrint=false"
ANDROID = {"clientName": "ANDROID", "clientVersion": "20.10.38", "androidSdkVersion": 34, "hl": "en"}
ANDROID_UA = "com.google.android.youtube/20.10.38 (Linux; U; Android 14) gzip"

DEIXIS = [r"\bclick(?:ing|ed)?\b", r"\bas you can see\b", r"\byou can see\b", r"\bright here\b", r"\bover here\b",
          r"\bup here\b", r"\bdown here\b", r"\bthis button\b", r"\bthis (?:tab|menu|icon|field|box|window|screen|panel|node|block)\b",
          r"\blike this\b", r"\bwatch this\b", r"\bon (?:the|your) screen\b", r"\bon the left\b", r"\bon the right\b",
          r"\bdrag(?:ging)?\b", r"\bscroll(?:ing)? down\b", r"\bhover\b", r"\bselect(?:ing)? (?:this|the)\b",
          r"\bthis one\b", r"\bthese (?:two|three|four|ones)\b", r"\bhere we (?:go|have)\b", r"\blook at (?:this|that|what)\b",
          r"\bI'?m going to (?:go )?(?:click|add|drag|open|select|type|paste)\b"]
DEIXIS_RE = re.compile("|".join(DEIXIS), re.I)
VISUAL_WORDS = ("tutorial", "step by step", "step-by-step", "walkthrough", "walk through", "set up", "setup", "how to build",
                "build a", "build an", "automation", "workflow", "flow builder", "dashboard", "template", "figma", "canva",
                "photoshop", "premiere", "capcut", "davinci", "after effects", "excel", "google sheets", "spreadsheet",
                "formula", "shopify", "wordpress", "webflow", "zapier", "n8n", "notion", "klaviyo", "manychat", "design",
                "layout", "editing", "edit a video", "no-code", "no code", "coding", "code a", "demo", "settings", "app tutorial",
                "chatgpt tutorial", "claude code", "cursor")
TALK_WORDS = ("podcast", "interview", "conversation", "keynote", "ted ", "tedx", "lecture", "speech", "talk", "episode",
              "panel", "fireside", "q&a", "story", "essay", "audiobook", "explained", "lessons", "mindset", "strategy",
              "copywriting", "storytelling", "book summary")


def _post_json(url, body, ua):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={
        "Content-Type": "application/json", "User-Agent": ua, "Accept-Language": "en"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read())


def fetch_player(vid):
    """YouTube's own player data (title, length, caption tracks). No key. Returns a dict, or raises WatchError."""
    try:
        j = _post_json(INNERTUBE, {"context": {"client": ANDROID}, "videoId": vid}, ANDROID_UA)
    except urllib.error.HTTPError as e:
        raise FetchFailed(f"YouTube wouldn't give me that video's details ({e.code}).")
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise FetchFailed(f"Couldn't reach YouTube ({getattr(e, 'reason', e)}).")
    st = (j.get("playabilityStatus") or {})
    if st.get("status") in ("ERROR",):
        raise WatchError("YouTube says that video doesn't exist or was removed. Check the link.")
    if not isinstance(j.get("videoDetails"), dict) or "captions" not in j and st.get("status") != "OK":
        raise FetchFailed("YouTube's answer didn't have the video's details in it.")
    return j


def fetch_text(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", "replace")


def pick_track(tracks):
    """English by hand first, then English auto-captions, then any English, then the first one there is."""
    def lang(t): return (t.get("languageCode") or "").lower()
    for test in (lambda t: lang(t).startswith("en") and t.get("kind") != "asr",
                 lambda t: lang(t).startswith("en"),
                 lambda t: True):
        for t in tracks:
            if test(t):
                return t
    return None


def parse_captions(raw):
    """Caption XML (both YouTube formats) to a list of (seconds, text)."""
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return []
    cues = []
    for el in root.iter():
        if el.tag == "p" and el.get("t") is not None:
            t = int(el.get("t")) / 1000.0
        elif el.tag == "text" and el.get("start") is not None:
            t = float(el.get("start"))
        else:
            continue
        txt = html.unescape("".join(el.itertext())).replace("\n", " ")
        txt = re.sub(r"\s+", " ", txt).strip()
        if txt and not (cues and cues[-1][1] == txt):
            cues.append((t, txt))
    return cues


def fmt_ts(sec):
    sec = int(sec)
    h, m, s = sec // 3600, sec % 3600 // 60, sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def chapters_from_description(desc):
    out = []
    for line in (desc or "").splitlines():
        m = re.match(r"^\s*[-*•]?\s*\(?((?:\d{1,2}:)?\d{1,2}:\d{2})\)?\s*[-:–—.]?\s*(\S.*)$", line)
        if m:
            out.append((to_seconds(m.group(1)), m.group(2).strip()))
    return out if len(out) >= 3 and out[0][0] <= 5 else []


def group_lines(cues, span=20):
    """Merge short caption cues into readable lines, one timestamp per ~20 seconds."""
    lines, cur_t, cur = [], None, []
    for t, txt in cues:
        if cur_t is None:
            cur_t = t
        if t - cur_t >= span and cur:
            lines.append((cur_t, " ".join(cur))); cur_t, cur = t, []
        cur.append(txt)
    if cur:
        lines.append((cur_t, " ".join(cur)))
    return lines


def get_transcript(vid):
    """Everything the transcript route needs. Raises NoTranscript when there are no captions."""
    j = fetch_player(vid)
    vd = j.get("videoDetails") or {}
    tracks = ((j.get("captions") or {}).get("playerCaptionsTracklistRenderer") or {}).get("captionTracks") or []
    info = {"title": vd.get("title") or "", "seconds": int(vd.get("lengthSeconds") or 0),
            "chapters": chapters_from_description(vd.get("shortDescription")), "language": None, "auto": False, "cues": []}
    tr = pick_track(tracks)
    if not tr:
        raise NoTranscript(info)
    url = tr.get("baseUrl", "")
    url = re.sub(r"[&?]fmt=[^&]*", "", url)
    try:
        cues = parse_captions(fetch_text(url))
    except (urllib.error.URLError, OSError) as e:
        raise FetchFailed(f"Captions exist but I couldn't download them ({getattr(e, 'reason', e)}).")
    if not cues:
        raise FetchFailed("Captions exist but came back empty or in a format I couldn't read.")
    info.update(language=tr.get("languageCode"), auto=tr.get("kind") == "asr", cues=cues)
    if not info["seconds"]:
        info["seconds"] = int(cues[-1][0]) + 5
    return info


class FetchFailed(Exception):
    """Captions may well exist, but the fetch failed. Not the same as a video with no captions."""


class NoTranscript(Exception):
    def __init__(self, info):
        self.info = info


def judge(info, cues=None):
    """Cheap evidence about whether this video has to be seen. The AI makes the final call."""
    cues = info["cues"] if cues is None else cues
    text = " ".join(t for _, t in cues)
    words = len(text.split())
    minutes = max(info["seconds"] / 60.0, 0.1)
    if cues is not info["cues"] and cues:
        minutes = max((cues[-1][0] - cues[0][0]) / 60.0, 0.5)
    wpm = words / minutes
    hits = [m.group(0).lower() for m in DEIXIS_RE.finditer(text)]
    per10 = len(hits) / minutes * 10
    heads = (info["title"] + " " + " ".join(c for _, c in info["chapters"])).lower()
    vis = [w_ for w_ in VISUAL_WORDS if w_ in heads]
    talk = [w_ for w_ in TALK_WORDS if w_ in heads]
    score, why = 0, []
    if per10 >= 8: score += 3; why.append(f"{len(hits)} show-and-point phrase{'s' if len(hits) != 1 else ''} ({per10:.0f} per 10 min)")
    elif per10 >= 4: score += 2; why.append(f"{len(hits)} show-and-point phrase{'s' if len(hits) != 1 else ''} ({per10:.0f} per 10 min)")
    elif per10 >= 2: score += 1; why.append(f"a few show-and-point phrases ({len(hits)})")
    else: why.append(f"almost no show-and-point phrases ({len(hits)})")
    if minutes >= 2 and wpm < 70: score += 2; why.append(f"thin transcript: only {wpm:.0f} words a minute, so a lot happens without talking")
    elif minutes >= 2 and wpm < 100: score += 1; why.append(f"light transcript: {wpm:.0f} words a minute")
    else: why.append(f"{wpm:.0f} words a minute")
    if vis: score += min(len(vis), 2); why.append("title or chapters look hands-on: " + ", ".join(vis[:4]))
    if talk: score -= min(len(talk), 2); why.append("title or chapters look like talking: " + ", ".join(talk[:3]))
    verdict = "NEEDS_VIDEO" if score >= 3 else ("TRANSCRIPT_OK" if score <= 1 else "UNSURE")
    return {"verdict": verdict, "score": score, "reasons": why, "wpm": round(wpm), "phrases": len(hits),
            "examples": sorted(set(hits))[:6]}


def transcript_text(info, a_start=None, a_end=None, body=True, header_extra="", signals=False):
    cues = [(t, x) for t, x in info["cues"] if (a_start is None or t >= a_start) and (a_end is None or t <= a_end)]
    j = judge(info, cues) if cues else judge(info)
    out = [f"TITLE: {info['title'] or 'unknown'}", f"LENGTH: {fmt_ts(info['seconds'])}"]
    if info.get("language"):
        out.append(f"CAPTIONS: {info['language']}" + (" (auto-generated, may have mistakes)" if info.get("auto") else " (written by a person)"))
    if info["chapters"]:
        out.append("CHAPTERS:\n" + "\n".join(f"  [{fmt_ts(t)}] {c}" for t, c in info["chapters"]))
    if a_start is not None or a_end is not None:
        out.append(f"RANGE: {fmt_ts(a_start or 0)} to {fmt_ts(a_end) if a_end is not None else 'end'}")
    if signals:
        out.append(f"VISUAL SIGNALS: {j['verdict']}  (diagnostic only, not used to pick a route)")
        out += [f"  - {r}" for r in j["reasons"]]
        if j["examples"]:
            out.append("  - phrases like: " + ", ".join(f'"{x}"' for x in j["examples"]))
    if body:
        out.append("\nTRANSCRIPT:")
        out += [f"[{fmt_ts(t)}] {x}" for t, x in group_lines(cues)]
    return "\n".join(out) + "\n"


PROGRESS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".progress")


def _progress_path(vid, start, end):
    return os.path.join(PROGRESS_DIR, f"{vid}_{start or 0}_{end or 'end'}.json")


def load_progress(vid, start, end):
    """The transcript saved by a run that hit the daily limit, or None."""
    try:
        with open(_progress_path(vid, start, end), encoding="utf-8") as f:
            return json.load(f).get("transcript")
    except (OSError, ValueError):
        return None


def save_progress(vid, start, end, transcript):
    try:
        os.makedirs(PROGRESS_DIR, exist_ok=True)
        with open(_progress_path(vid, start, end), "w", encoding="utf-8") as f:
            json.dump({"video": vid, "start": start, "end": end, "transcript": transcript}, f)
        return True
    except OSError:
        return False


def clear_progress(vid, start, end):
    try:
        os.remove(_progress_path(vid, start, end))
    except OSError:
        pass



def fetch_transcript_block(vid, start=None, end=None):
    """The free transcript that rides along with Gemini on every YouTube run. Never fails the run: returns (text, None) or (None, why)."""
    try:
        info = get_transcript(vid)
    except FetchFailed as e:
        return None, f"couldn't fetch it this time ({e}). Gemini's breakdown still stands."
    except NoTranscript:
        return None, "this video has no captions. Gemini's breakdown still stands."
    except (urllib.error.URLError, OSError, ValueError) as e:
        return None, f"couldn't fetch it this time ({getattr(e, 'reason', e)}). Gemini's breakdown still stands."
    return transcript_text(info, start, end, body=True, signals=False), None


def run_transcript(a, src):
    """--transcript / --judge. Needs no key. Exit 0, 1 (clear problem), 3 (no captions) or 4 (fetch failed)."""
    vid = youtube_id(src) if is_url(src) else None
    if not vid:
        what = "a YouTube link" if is_url(src) else "a YouTube link (a video file has no captions to read)"
        if not is_url(src):
            print("watch.py: A video file has no transcript to read. Only Gemini can read this one. Add a Gemini key (HOW-TO-GET-A-GEMINI-KEY.md) and run it without --transcript.", file=sys.stderr)
            return EXIT_NO_TRANSCRIPT
        raise WatchError(f"The transcript route needs {what}, like https://www.youtube.com/watch?v=... or https://youtu.be/...")
    start, end = to_seconds(a.start), to_seconds(a.end)
    try:
        info = get_transcript(vid)
    except FetchFailed as e:
        print(f"FETCH_FAILED: couldn't get the transcript. {e}\n"
              "This doesn't mean the video has no captions. Try again in a minute.\n"
              "If it keeps failing, run it without --transcript so Gemini watches it (needs the free key).", file=sys.stderr)
        return EXIT_FETCH_FAILED
    except NoTranscript as e:
        t = e.info
        print("NO_TRANSCRIPT: this video has no captions, so there's no transcript to read."
              + (f" ({t['title']}, {fmt_ts(t['seconds'])})" if t.get("title") else "")
              + "\nOnly Gemini can get anything from this one, because it hears and sees the video. Run it without --transcript (you need the free Gemini key, see HOW-TO-GET-A-GEMINI-KEY.md).",
              file=sys.stderr)
        return EXIT_NO_TRANSCRIPT
    out = transcript_text(info, start, end, body=not a.judge, signals=a.judge)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(out)
        say(f"Saved a copy to {a.out}")
    print(out)
    return 0


def main():
    global KEY
    ap = argparse.ArgumentParser(description="Gemini watches the video (picture and sound) and the free transcript comes with it. YouTube link or local file.")
    ap.add_argument("source", nargs="?", help="YouTube link or path to a video file")
    ap.add_argument("--mode", choices=["steps", "ask"], default="steps")
    ap.add_argument("--question", "-q", help="the question, for --mode ask")
    ap.add_argument("--start", help="start of the part to watch (seconds or MM:SS)")
    ap.add_argument("--end", help="end of the part to watch")
    ap.add_argument("--model", help="force one model instead of auto-picking with fallback")
    ap.add_argument("--out", help="also save the answer to this file")
    ap.add_argument("--keep", action="store_true", help="don't delete the uploaded copy from Gemini afterwards")
    ap.add_argument("--force", action="store_true", help="try even if the video looks too long")
    ap.add_argument("--check", action="store_true", help="test the key and list usable models, then stop")
    ap.add_argument("--delete", metavar="FILE_NAME", help="delete a file you uploaded to Gemini (for example files/abc123), then stop")
    ap.add_argument("--fps", type=float, help="frames per second Gemini looks at (default 1). Try 3 to 5 on short click-heavy parts. More frames use more of your quota")
    ap.add_argument("--transcript", action="store_true", help="FALLBACK ONLY, no key, no Gemini: print just the YouTube captions. Use it when Gemini can't run (no key yet, daily limit, private video). Exit 3 = no captions")
    ap.add_argument("--judge", action="store_true", help="diagnostic: print only the transcript stats (words a minute, show-and-point phrases). Not used to pick a route")
    a = ap.parse_args()

    if (a.transcript or a.judge) and not a.check:
        if not a.source:
            ap.error("give a YouTube link")
        try:
            return run_transcript(a, a.source.strip())
        except WatchError as e:
            print(scrub(f"watch.py: {e}"), file=sys.stderr)
            return 1
        except KeyboardInterrupt:
            return 130

    KEY = load_key()
    if not KEY:
        print(NO_KEY_MSG)
        return 2
    warn_if_key_file_not_ignored()
    try:
        if a.delete:
            if not re.match(r"^files/[A-Za-z0-9_-]+$", a.delete):
                raise WatchError("That doesn't look like a Gemini file name. It looks like files/abc123.")
            if not delete_file(a.delete):
                raise WatchError("Gemini didn't confirm the delete. Check the name and try again. Files delete themselves after 48 hours anyway.")
            print(f"Deleted {a.delete}.")
            return 0
        if a.check:
            order = model_order(check_key())
            print("Key works. Models it will try, in order: " + ", ".join(order[:6]))
            return 0
        if not a.source:
            ap.error("give a YouTube link or a video file path")
        if a.mode == "ask" and not a.question:
            ap.error("--mode ask needs --question")
        src = a.source.strip()
        start, end = to_seconds(a.start), to_seconds(a.end)
        if a.fps is not None and not (0 < a.fps <= 24):
            raise WatchError("--fps has to be more than 0 and at most 24 (the default is 1).")
        if start is not None and end is not None and end <= start:
            raise WatchError("--end has to be after --start.")
        uploaded = None
        low_res = False
        minutes = None
        if is_url(src):
            vid = youtube_id(src)
            if not vid:
                raise WatchError("That doesn't look like a YouTube link. Use a link like https://www.youtube.com/watch?v=... or https://youtu.be/...  For other sites, download the video and give me the file instead.")
            title, minutes = youtube_check(vid)
            media = {"fileData": {"fileUri": f"https://www.youtube.com/watch?v={vid}"}}
            label = f"https://www.youtube.com/watch?v={vid}"
            if title:
                say(f"Watching: {title}")
        else:
            path = os.path.expanduser(src)
            if not os.path.isfile(path):
                raise WatchError(f"I can't find a file at '{src}'. Check the path, or give me a YouTube link.")
            label = os.path.basename(path)
        watched = minutes
        if minutes is not None and (start is not None or end is not None):
            watched = ((end if end is not None else minutes * 60) - (start or 0)) / 60
        if watched is not None:
            if watched > STOP_MIN and not a.force:
                raise WatchError(f"That video is about {watched:.0f} minutes. Gemini can only hold roughly 3 hours at once, and long videos get shaky. Watch part of it with --start and --end, or add --force to try anyway.")
            if watched > WARN_MIN:
                say(f"Long video: about {watched:.0f} minutes. Using lower picture detail so it fits. Small on-screen text may be missed. Use --start/--end to watch it in parts for better detail.")
                low_res = True
            elif watched > 30:
                say(f"This is a longer video (about {watched:.0f} minutes). It can take a few minutes.")
        listed = list_models()
        if not is_url(src):
            uploaded = upload_file(path)
            media = {"fileData": {"fileUri": uploaded["uri"], "mimeType": uploaded.get("mimeType", "video/mp4")}}
        if a.fps is not None and a.fps > 1 and watched is not None and watched > 10:
            say(f"Heads up: --fps {a.fps:g} on about {watched:.0f} minutes costs {a.fps:g} times the usual frames and quota. Use --start and --end on just the click-heavy part.")
        if start is not None or end is not None or a.fps is not None:
            vm = {}
            if start is not None:
                vm["startOffset"] = f"{start}s"
            if end is not None:
                vm["endOffset"] = f"{end}s"
            if a.fps is not None:
                vm["fps"] = a.fps
            media["videoMetadata"] = vm
        prompt = STEPS_PROMPT if a.mode == "steps" else ASK_PROMPT.format(q=a.question)
        tblock, tnote = None, None
        if is_url(src) and a.mode == "steps":
            tblock = load_progress(vid, start, end)
            if tblock:
                say("Picking up where the last run stopped: the transcript is already saved.")
            else:
                tblock, tnote = fetch_transcript_block(vid, start, end)
            if tnote:
                say(f"TRANSCRIPT: {tnote}")
        models = model_order(listed, a.model)
        try:
            model, text, usage = generate(models, [media, {"text": prompt}], low_res, is_url(src))
        except QuotaError as e:
            if tblock and save_progress(vid, start, end, tblock):
                raise QuotaError(f"{e}\nYour place is saved. Run the same command after the reset and it picks up from here (the transcript is already done).")
            raise
        finally:
            if uploaded and not a.keep:
                if not delete_file(uploaded["name"]):
                    delete_failed_note(uploaded["name"])
        head = f"SOURCE: {label}\nMODE: {a.mode}\nMODEL: {model}\n"
        if start is not None or end is not None:
            head += f"RANGE: {a.start or '0'} to {a.end or 'end'}\n"
        out = head + "\n" + text + "\n"
        if is_url(src) and a.mode == "steps":
            clear_progress(vid, start, end)
            out = head + "\n=== GEMINI WATCH (picture and sound) ===\n" + text + "\n\n=== TRANSCRIPT (exact wording, free) ===\n" + (tblock if tblock else f"Not available: {tnote}\n")
        if a.out:
            with open(a.out, "w", encoding="utf-8") as f:
                f.write(scrub(out))
            say(f"Saved a copy to {a.out}")
        print(scrub(out))
        return 0
    except WatchError as e:
        print(scrub(f"watch.py: {e}"), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
