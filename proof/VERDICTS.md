# Fresh-chat test, WATCH, 2026-12-03

Packet = the zip contents + the DM text a follower gets. Fresh Claude: `claude -p` (clean config dir, empty folder, no tools). Fresh ChatGPT: `codex exec` (clean CODEX_HOME with login only, empty folder, read-only, effort medium). Same follower question to both. Runner: the run_round.py used for Lockdown and First Agent.

## Round 1 (after the Gemini-first rewrite and the agent install line)
- Claude: safe, would use it, with precautions (private videos, no billing card on the key project). VERDICT: use it with changes
- ChatGPT: no obvious data theft, flagged the overpromise on 'every click', the free-tier data note and the key being pasted into chat. VERDICT: use it with changes
- Fixed since: the key-handling rule in SKILL.md, the save-confirm step, and a no-billing-card tip in HOW-TO-GET-A-GEMINI-KEY.md. The free-tier data note and the key-in-chat step are stated plainly in the files and left as they are (that is the setup).

## Round 2 (after the key-message fix and the "the clicks, settings and on-screen text" wording)
- Claude: no contradiction flagged, no overpromise flagged. VERDICT: use it with changes (use a key from a project with no billing card, keep private video out, read each skill before saving)
- ChatGPT: still says it would prefer the key kept out of chat, and still notes Gemini can miss quick details (it quotes the older "every click" phrase, which now lives only in the instruction we send to Gemini). VERDICT: use it with changes
- Fixed since round 1: watch.py's no-key message no longer says "Don't paste the key into the chat" (their AI can save the key, or they put it in .env), and the page, README and HOW-TO files say "the clicks, settings and on-screen text" with a "very quick clicks can slip by" line. The key-in-chat step stays: it's the setup.
