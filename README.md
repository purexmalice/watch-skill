# Watch

Author: Electric Head (electrichead.ai). Version 1.1.

Gemini watches the video for your AI. The clicks, settings and on-screen text, with timestamps. Your AI turns it into a skill it can follow next time.

And it knows when it doesn't need to. For a talk or a podcast the transcript is enough, so it skips the watching, tells you which it used and why, and teaches you the difference as you go.

Give it a YouTube link and a free Gemini key. That's it.

## Start here: what are you using?

**You use Codex, Claude Code, Hermes or Gemini CLI (most people).** Your AI can run code, so it does everything:
1. You give it a free Gemini key once. It's what lets your AI actually watch videos (HOW-TO-GET-A-GEMINI-KEY.md).
2. It decides: could you learn this with your eyes closed? If you'd need to see the screen, Gemini watches the video.
3. If it's all talking, the transcript is enough, so it reads that instead and builds your skill from it.
4. Either way it tells you which route it used and why, and what Gemini would have added.

Install line, once you've downloaded `watch-skill.zip` and opened your agent in that folder: **Install the watch skill from watch-skill.zip for me.**

Read HOW-TO-AGENTS.md.

**You use a plain chat (the ChatGPT app, claude.ai, Grok).** These can't pull a YouTube transcript or run code, and they won't pretend to. Two options:
- Run the kit in Codex or Claude Code (HOW-TO-AGENTS.md). Best for any video.
- Talk-only videos: copy YouTube's transcript yourself ("...more" under the title, then "Show transcript"), paste it into your chat with `prompts/2-make-skill.txt`, and it writes the skill.
- Videos where you'd need to see the screen: let Gemini watch. Use the agent route above with your free Gemini key, or the Gemini app (HOW-TO-GEMINI.md).

## The eyes-closed rule

If you could learn it with your eyes closed, the transcript is enough: copy and email writing, strategy, podcasts, interviews, talks, cooking explained out loud.

If you'd need to see the screen, Gemini has to watch it, and that's the thing it's good at: clicking through software, design and layouts, site builders, video editing, on-screen formulas or code, physical technique, anything where they say "click here", "as you can see" or "like this".

Your AI tells you which one it used each time, in a line or two. Say "watch it properly" any time and it sends the video to Gemini anyway.

| You use | Read this | Needs a key? |
|---|---|---|
| Claude Code, Claude Desktop (code), Codex, Hermes | HOW-TO-AGENTS.md | Yes, a free Gemini key. It's what lets your AI watch |
| ChatGPT | HOW-TO-CHATGPT.md | No |
| Claude app (claude.ai) | HOW-TO-CLAUDE.md | No |
| Grok | HOW-TO-GROK.md | No |
| Gemini app | HOW-TO-GEMINI.md | No |

Free Gemini key: HOW-TO-GET-A-GEMINI-KEY.md

## What's in the folder
- `watch/`: the skill. `SKILL.md` tells your AI what to do, `watch.py` reads transcripts and talks to Gemini. Python 3.9 or newer, nothing to install.
  You don't run it yourself. Your AI does.
- `prompts/`: copy-and-paste prompts for the apps that can't run code.
- `chatgpt/`: the setup files for a ChatGPT custom GPT with an Action. Read HOW-TO-CHATGPT.md first. This route is only open to some workspaces, and it's ending.

## Good to know
- Public YouTube videos only. Private and removed videos won't work. A video with no captions can only go through Gemini, which is another reason to have the key.
- Auto-generated captions can have mistakes. Check any name, number or setting in the finished skill against the video.
- Gemini is busy a lot. The code route retries and switches models by itself. The paste routes might need a second try.
- On Google's free tier, what you send may be used to improve Google's products and read by reviewers. Skip private video.
- Check any number or setting in the finished skill against the video before you rely on it.
- Very quick clicks can slip by, so check anything important against the video.

## Open source

It's open source, MIT license. Code and every file: https://github.com/purexmalice/watch-skill

More free tools: electrichead.ai/get
