# Get a free Gemini key

This is the free key that lets your AI actually watch videos: the clicks, settings and on-screen text. Your AI also knows when a video is talk-only and the transcript is enough, and it tells you each time which it used and why. The fallback for phones and locked computers uses the free Gemini app and needs no key.

1. Go to https://aistudio.google.com/apikey and sign in with a Google account.
2. Accept the terms if it asks.
3. Click **Create API key**. Copy it.
4. Give it to your AI. Open Codex or the Claude desktop app (Code tab), drop in `watch-skill.zip` and say: "Install the watch skill from watch-skill.zip for me. Here's my Gemini key: PASTE-YOUR-KEY-HERE"
5. Your AI saves the key in a private file, tests it and tells you the result in plain words. You want to hear "Key works". That only happens when Gemini really answered.
   - If it says it couldn't reach Gemini, check your internet connection and ask it to test again.
   - If it says Gemini didn't accept the key, make a new one on the same page and give your AI the new one.

## Keep it safe
- The key is like a password. Give it only to your own AI, to set up the skill. Never post it or put it in a screenshot.
- For extra safety, make the key in a Google project with no billing card on it. Then a leaked key can't run up a bill.
- Don't commit the `.env` file to Git. The kit ships with a `.gitignore` (in the kit folder and inside `watch`) that skips it.
  If you copy the `watch` folder into a project, keep the `.gitignore` that's inside it, or add a line that says `.env` to your own. `watch.py` warns you if it finds your key file inside a Git repo that isn't ignoring it.
- If it leaks, make a new key on the same page and delete the old one.

## What free gets you
- Google's docs say the free tier covers up to 8 hours of YouTube video a day, public videos only. Limits change, so check your own limits in AI Studio.
- Uploaded video files can be up to 2 GB on the free tier. Google keeps uploads for 48 hours, and the kit deletes its copy as soon as the answer comes back.
- On the free tier, Google's terms say it may use what you send to improve its products, and people may read it. Don't send private or confidential video. The paid tier doesn't do that.
- Gemini is busy a lot. If a run fails, wait a few minutes and try again. The script already retries and switches models for you.

Sources: https://aistudio.google.com/docs/api-key , https://aistudio.google.com/docs/video-understanding , https://aistudio.google.com/docs/terms
