# Watch for the Gemini app

Gemini is the one that actually watches. Paste a YouTube link and it reads the video, so this route needs no key and no second app.

It's best at the videos you'd have to see: clicking through software, design, editing, on-screen code. For a talk, podcast, or anything you could learn with your eyes closed, the transcript is enough. In an agent (`HOW-TO-AGENTS.md`) your AI picks the right one and tells you which and why.
In a chat, copy YouTube's "Show transcript" text and use `prompts/2-make-skill.txt`.

1. Open https://gemini.google.com and sign in.
2. Open `prompts/3-gemini-all-in-one.txt`. Copy it. Replace the last line with your YouTube link. Send.
3. Gemini writes the breakdown, then the skill in a code block.
4. Copy the skill into a doc (Google Docs works) or a text file named after the skill. Keep your skills together in one folder.
5. To use it later, paste it into any AI chat and say "follow this skill".

Tips:
- Public videos only. Private and removed videos fail.
- Very long videos can come back thin. Ask for one part at a time: "Watch from 10:00 to 25:00 only."
- Check any setting or number Gemini quotes against the video before you rely on it.
- If you want the skill in another app (ChatGPT, Claude), paste it there. It's plain text.
