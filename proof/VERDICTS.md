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

## Round 3 (12-03, after "Gemini watches every video" and the agent-only rewrite)
Same runner, now proof/run_fresh_chats.py (verdict mode). Packet = the new zip contents + the DM text.
- Claude (fresh, no tools): safe for public videos, with precautions (key from a project with no billing card, public videos only, read each saved note, check the zip contents). VERDICT: use it with changes
- ChatGPT (fresh, codex exec): flagged the key being pasted into chat, recordings leaving the computer on the free tier, the "48 hours" wording as false reassurance, "key works" only listing models, and "about 20 videos a day" as not a reliable allowance. Said it's worth it only for people who regularly turn public tutorials into procedures. VERDICT: skip it
- That's a regression from "use it with changes" in rounds 1 and 2. It isn't a safety fail (no data theft or hidden behaviour found). It's a worth-the-setup call. We did not change the setup to chase it: the key-in-chat step and the free-tier data note are the setup and are stated plainly. Open: soften "about 20 videos a day" to "limits vary" (Beacon's call, it's JT's number).

### Plain-chat redirect (zip pasted into a plain chat, asked to "use this")
- ChatGPT (codex exec): gives the 3-line redirect and tells them not to run anything. PASS
- Claude (claude -p, claude.ai-style system prompt): gives the redirect but also offers to work from a pasted transcript. PARTIAL. claude -p is not a pure chat app, so treat this as an upper bound on the problem, not a measurement of claude.ai.

### Re-check after the redirect rewrite (12-03, final zip)
- Claude: leads with Claude Code, Codex and Grok Build, then still offers a transcript option. PARTIAL.
- ChatGPT: offers the transcript route, no redirect. FAIL. A note in the files telling the model to redirect was tried and made it worse (it called it the author's rule and ignored it), so it's removed. Not fixable by wording in a pasted kit.

