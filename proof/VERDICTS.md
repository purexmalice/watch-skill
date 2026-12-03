# Fresh-chat test, WATCH, 2026-12-03

Packet = the zip contents + the DM text a follower gets. Fresh Claude: `claude -p` (clean config dir, empty folder, no tools). Fresh ChatGPT: `codex exec` (clean CODEX_HOME with login only, empty folder, read-only, effort medium). Same follower question to both. Runner: the run_round.py used for Lockdown and First Agent.

## Round 1 (after the Gemini-first rewrite and the agent install line)
- Claude: safe, would use it, with precautions (private videos, no billing card on the key project). VERDICT: use it with changes
- ChatGPT: no obvious data theft, flagged the overpromise on 'every click', the free-tier data note and the key being pasted into chat. VERDICT: use it with changes
- Fixed since: the key-handling rule in SKILL.md, the save-confirm step, and a no-billing-card tip in HOW-TO-GET-A-GEMINI-KEY.md. The free-tier data note and the key-in-chat step are stated plainly in the files and left as they are (that is the setup).
