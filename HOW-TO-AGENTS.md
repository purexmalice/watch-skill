# Watch for Claude Code, Claude Desktop (code), Codex and Hermes

These agents can run code, so this is the full version. Gemini watches the video for you, the clicks, settings and on-screen text. It also knows when it doesn't need to: for a talk or a podcast it reads the transcript instead. Either way it tells you which it used and why, then saves a skill file for you.

## Set up (3 minutes)
You need a free Gemini key. It's what lets your AI actually watch videos. Get it first (see `HOW-TO-GET-A-GEMINI-KEY.md`), then do this.

1. Download `watch-skill.zip` and keep it as a zip. No agent yet? Get one, free: Codex from OpenAI (https://openai.com/codex/) or the Claude desktop app with Claude Code from Anthropic (https://claude.com/download). Open it (in Claude, open the Code tab), then drop the zip in or open the folder you saved it in. Using Hermes or another agent that works in a folder? Open it in that folder.
2. Say this:

> Install the watch skill from watch-skill.zip for me.

Your agent puts the skill where it keeps skills and checks that Python is there. You don't make any files and you don't run anything.

3. Your agent asks for your Gemini key. Paste it, or put it in your first message:

> Here's my Gemini key: PASTE-YOUR-KEY-HERE

Your agent saves it in a private file, tests it and tells you "Key works".

No key yet? You can add it any time. Your agent asks the first time a video needs watching, and until then it can read transcripts.

If you need Python (3.9 or newer), your agent tells you and points you to the official download page, python.org/downloads. Install it from there, then open your agent again.

## Use it
Say this to your agent:

> Use the watch skill on https://www.youtube.com/watch?v=VIDEO_ID and turn it into a skill.

If your agent doesn't pick up skills on its own, say: "Read the watch skill and follow it."

For a file on your computer: "Use the watch skill on /path/to/video.mp4."

For a question: "Use the watch skill on this link and tell me which settings they change."

## How it picks
1. It pulls the transcript first. That's free and fast, and it's how it checks whether the video has to be seen.
2. It asks: could you learn this with your eyes closed? Talks, podcasts, copy, strategy: yes, the transcript is enough. Clicking through software, design, editing, on-screen code: no, Gemini watches.
3. If only some parts are on-screen work and the video is long, Gemini watches just those parts.
4. Say "watch it properly" or "use Gemini" and it goes straight to Gemini.
5. If the video needs Gemini and you haven't set up a key, it tells you what the transcript gave you, what you'd miss, and where to get a key.
6. Every time, it tells you in a line or two which route it used and why, and when it used the transcript, what Gemini would have added. The first time it explains the rule. After that it's one line. That's how you learn when Gemini matters.

To see the evidence yourself, ask your agent to show you the transcript and the signals it used.

## What you get
- A new skill file, saved where your agent loads skills so it's there next time.
  - Claude Code: `~/.claude/skills/<name>/SKILL.md`, or the project's `.claude/skills/` if you ask for that.
  - Codex: `~/.agents/skills/<name>/SKILL.md`.
  - Other agents: their skills folder, or `skills/<name>/SKILL.md` in the folder you ran it from, and your agent tells you where to put it.
- It has when to use it, the steps with timestamps, pitfalls and the source video.
- Your agent shows you the skill and the exact path it saved. Read it before you rely on it. A video can be wrong or out of date.
- It asks before it overwrites a skill with the same name.

## Good to know
- YouTube links must be public. Private and removed videos fail with a clear message. A video with no captions goes to Gemini.
- Long videos: over 90 minutes it warns you and drops picture detail. Over 3 hours it stops. Ask your agent to watch just part of it.
- Gemini reads about 1 frame a second. For fast clicking, your agent can re-watch a short stretch at a higher frame rate, which uses more of your free quota.
- Video files you give Gemini are uploaded to Google. Google keeps them for up to 48 hours at most, and the script deletes your copy right after. Keep private recordings out of it.
- If the transcript can't be fetched, it doesn't mean there are no captions. Paste YouTube's "Show transcript" text to your agent for a talk-only video.
- Gemini is often busy. The script retries with a pause, then tries the next model on its own.
- To watch a different video, or just part of one, ask your agent. It does the rest.
- If Gemini says you've hit the free-tier limit, the daily limit resets at midnight Pacific time.
