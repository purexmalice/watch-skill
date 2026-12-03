# Watch for ChatGPT

Here's the honest version. ChatGPT is a chat app, not an agent. It can't pull a YouTube transcript, it can't watch a video, and it can't run the Watch script.

Gemini is the one that watches. Could you learn the video with your eyes closed? A talk, a podcast, copy, strategy: the transcript is enough. Clicking through software, design, editing: Gemini has to watch it.

The best route is Codex or Claude Code, which run the whole kit (Route 3, and `HOW-TO-AGENTS.md`). In the ChatGPT app, pick the route that matches your video.

OpenAI has also been winding down the custom GPT feature that this kind of helper used to need.

## Route 0: talk-only video (no key, about 2 minutes)
1. Open the video on YouTube. Tap "...more" under the title, then "Show transcript". Copy all of it.
2. Open `prompts/2-make-skill.txt`. Copy it. Replace the two PASTE lines at the bottom: your YouTube link, then the transcript. Send.
3. ChatGPT writes your skill in one code block. Save it as a text file named after the skill.

If the video is clicks and screens, use Route 1 or Route 3 instead.

## Route 1: videos you have to see, works on every plan, including Free (no key, about 3 minutes)
1. Open the free Gemini app at https://gemini.google.com and sign in with Google.
2. Open `prompts/1-gemini-watch.txt`. Copy it. Replace the last line with your YouTube link. Paste it into Gemini and send.
3. Gemini gives you a step-by-step breakdown with timestamps. Copy the whole answer.
4. Open ChatGPT. Open `prompts/2-make-skill.txt`. Copy it. Replace the two PASTE lines at the bottom: your YouTube link, then Gemini's answer. Send.
5. ChatGPT writes your skill in one code block. Save it as a text file named after the skill.
6. To keep it:
   - Make a ChatGPT Project and add the file to it. Chats inside that Project can use it.
   - Or paste it into a chat whenever you need it.

If Gemini says it can't open the video, the video is private or removed. Try another link.

## Route 2: a custom GPT with an Action (Business and Edu workspaces only, and it's ending)
This is the "ChatGPT calls Gemini for you" version. The GPT can't pull transcripts either, so it tells you to paste one for talk-only videos and calls Gemini for videos you have to see. Per OpenAI's help pages:
- Personal accounts (Free, Go, Plus and Pro) can't create new GPTs.
- In Business and Edu workspaces, whether you can create one depends on your workspace settings.
- New GPT creation already ended for most Enterprise workspaces on October 26, 2026.
- OpenAI says standard retirement of custom GPTs is December 11, 2026, and GPT Actions don't carry over to plugins.
- Actions aren't available in Pro mode, and a GPT can use either apps or Actions, not both.

If your workspace still lets you build one, here's the setup:
1. In ChatGPT, go to Explore GPTs, then Create. Open the Configure tab.
2. Name it Watch. Paste `chatgpt/gpt-instructions.txt` into Instructions.
3. Under Actions, click Create new action.
4. Set Authentication to API Key, Auth Type to Custom, and Custom Header Name to `x-goog-api-key`. Paste your Gemini key in the key box. (See `HOW-TO-GET-A-GEMINI-KEY.md`.) ChatGPT stores it. Don't put it in the Instructions or in a chat.
5. Paste `chatgpt/openapi.json` into the Schema box.
6. Keep the GPT private. Anything shared by link or in the store needs a privacy policy URL, and everyone using it would be spending your key.
7. Save. Send it a YouTube link.

We tested the request this schema describes against the real Gemini API. We couldn't test it inside the real ChatGPT app.

Two things are unproven. One is whether ChatGPT passes the YouTube link through exactly as written. The other is whether a long video finishes before ChatGPT's own Action time limit.

## Route 3: Codex (code route, best for any video)
If you use the Codex CLI or the Codex app with your ChatGPT login, it can run the full kit: transcript first, Gemini only when needed. See `HOW-TO-AGENTS.md`.

## What each plan can do
| Plan | Route 0 and 1 (paste) | Route 2 (GPT + Action) | Route 3 (Codex) |
|---|---|---|---|
| Free | Yes | No, can't create GPTs | Check OpenAI's current Codex access |
| Go, Plus, Pro | Yes | No, can't create GPTs | Yes, with your ChatGPT login |
| Business, Edu | Yes | Maybe, if your workspace allows it, until retirement | Yes, if your workspace allows it |

Sources: https://help.openai.com/en/articles/8554397-what-are-custom-gpts , https://help.openai.com/en/articles/9442513-configuring-actions-in-gpts , https://help.openai.com/en/articles/20001519
