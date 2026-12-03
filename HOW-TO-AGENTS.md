# Watch for Claude Code, Claude Desktop (code), Codex and Hermes

These agents can run code, so this is the full version.

Your AI can't really watch a video. Gemini can, picture and sound. It sees the clicks, settings and on-screen text, and hears what's said.

Your agent has Gemini watch every video, pulls the free transcript too so exact words are quoted right, and saves what it learned as a skill it keeps.

## Set up (3 minutes)
1. Download `watch-skill.zip` and keep it as a zip. Open Codex or Claude Code (in the Claude desktop app, open the Code tab), then drop the zip in.
   Using Hermes or another agent that works in a folder? Open it in the folder you saved the zip in.
   No agent yet? Codex: https://openai.com/codex, Claude Code: https://claude.com/claude-code, or Grok Build: https://grok.com/product/build
2. Say this:

> Install the watch skill.

Your agent puts the skill where it keeps skills and checks that Python is there. You don't make any files and you don't run anything.

3. Right away your agent walks you to the free Gemini key (the link and the three clicks) and asks you to paste it. It saves it in a private file, tests it and tells you "Key works". Then it asks for your first YouTube link.

No key yet? Say so. It can still read transcripts until you add one, and it tells you what that misses. It asks again the first time you give it a video.

If you need Python (3.9 or newer), your agent tells you and points you to the official download page, python.org/downloads. Install it from there, then open your agent again.

## Use it
Say this to your agent:

> Use the watch skill on https://www.youtube.com/watch?v=VIDEO_ID and turn it into a skill.

If your agent doesn't pick up skills on its own, say: "Read the watch skill and follow it."

For a file on your computer: "Use the watch skill on /path/to/video.mp4."

For a question: "Use the watch skill on this link and tell me which settings they change."

## What happens on every video
1. Gemini watches it, picture and sound. That's the main thing.
2. The free transcript comes along, so names, numbers and quotes are exact.
3. Your agent merges both into one skill, shows it to you, and saves it after you say yes.

It only falls back to the transcript alone when Gemini can't: no key yet, the daily free limit is used up, the video is private or removed, or it's too long to watch whole.

When that happens it says so in one line and tells you what's missing, mostly the on-screen clicks and settings.

To see the evidence yourself, ask your agent to show you the Gemini breakdown and the transcript it used.

## What you get
- A new skill file, saved where your agent loads skills so it's there next time.
  - Claude Code: `~/.claude/skills/<name>/SKILL.md`, or the project's `.claude/skills/` if you ask for that.
  - Codex: `~/.agents/skills/<name>/SKILL.md`.
  - Other agents: their skills folder, or `skills/<name>/SKILL.md` in the folder you ran it from, and your agent tells you where to put it.
- It has when to use it, the steps with timestamps, pitfalls and the source video.
- Your agent shows you the skill and the exact path it saved. Read it before you rely on it. A video can be wrong or out of date.
- It asks before it overwrites a skill with the same name.

## Good to know
- Auto-generated captions can have mistakes. Check any name, number or setting in the finished skill against the video before you rely on it.
- Very quick clicks can slip by, so check anything important against the video.
- On Google's free tier, what you send may be used to improve Google's products and read by reviewers. Skip private video.
- YouTube links must be public. Private and removed videos fail with a clear message. A video with no captions still works, because Gemini hears it.
- Long videos: over 90 minutes it warns you and drops picture detail. Over 3 hours it stops. Ask your agent to watch just part of it.
- Gemini reads about 1 frame a second. For fast clicking, your agent can re-watch a short stretch at a higher frame rate, which uses more of your free quota.
- Video files you give Gemini are uploaded to Google. Google keeps them for up to 48 hours at most, and the script deletes your copy right after. Keep private recordings out of it.
- If the transcript can't be fetched, Gemini's breakdown still stands. It doesn't mean there are no captions, and your agent can try again.
- Gemini is often busy. The script retries with a pause, then tries the next model on its own.
- To watch a different video, or just part of one, ask your agent. It does the rest.
- If Gemini says you've hit the free-tier limit, the daily limit resets at midnight Pacific time.
