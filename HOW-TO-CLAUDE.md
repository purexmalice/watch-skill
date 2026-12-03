# Watch for the Claude app (claude.ai)

Claude's chat app is a chat app, not an agent. It can't pull a YouTube transcript or watch video. On the Claude app it can't call Gemini for you either. That comes from a review of the documentation. We haven't tested it inside claude.ai.

Claude's code tool on the website only reaches an approved list of sites, mostly package managers. For Free, Pro and Max accounts we couldn't find a way to add Google's Gemini address. Claude's web tools can't send an API key or read video.

So don't paste a Gemini key into Claude chat.

The best route is Claude Code or Claude Desktop's code tab. With a free Gemini key they have Gemini watch the video, and they use the transcript when it's all talking. They tell you which and why. See `HOW-TO-AGENTS.md`.

In the Claude app, could you learn the video with your eyes closed? A talk, a podcast, copy, strategy: use the transcript route. Clicking through software, design, editing: use the Gemini paste route. Both need no key.

## Transcript route (talk-only videos, about 2 minutes)
1. Open the video on YouTube. Tap "...more" under the title, then "Show transcript". Copy all of it.
2. In a Project (see step 4 below), paste `prompts/2-make-skill.txt` with the two PASTE lines at the bottom replaced: your YouTube link, then the transcript. Send.
3. Claude writes the skill in one code block. Save it as a file named after the skill and add it to the Project's knowledge.

## Gemini paste route (videos you have to see)
1. Open the free Gemini app at https://gemini.google.com.
2. Open `prompts/1-gemini-watch.txt`. Copy it. Replace the last line with your YouTube link. Send it.
3. Copy Gemini's whole answer.
4. In Claude, make a Project (Projects, then New project). Name it Skills.
5. In the chat, paste `prompts/2-make-skill.txt` with the two PASTE lines at the bottom replaced: your YouTube link, then Gemini's answer. Send.
6. Claude writes the skill in one code block. Save it as a file named after the skill, then add it to the Project's knowledge. Every chat in that Project can use it.

Gemini only reads public YouTube videos. If it can't open yours, the video is private or removed.
