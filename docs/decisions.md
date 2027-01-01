# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D3 and D5-D8 are the owner's standing answers, given in the harness prompt. D4 is the skill's default.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-31 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first) |
| D2 | 2026-12-31 | Romanization source for names | official, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-31 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-31 | Abbreviations | engine work first (default), abbreviate | Skill default: engine work first, abbreviate only as a flagged last resort |
| D5 | 2026-12-31 | Graphics text left in Japanese | none (default), list | Translate all (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version |
| D6 | 2026-12-31 | Specs and plans | need approval, pre-approved | Pre-approved, every checkpoint; commit and push to main at each phase end. Never `gh release create`, never change repo visibility: the run ends at a built, verified release zip |
| D7 | 2026-12-31 | Review agent for independent reviews | claude, codex, opencode, antigravity | codex, through the skill's `review_agent.py` |
| D9 | 2026-12-31 | Spellings of Kastol, Lumen, Genes, Magdaf (agent's default under D2, not asked) | natural Western (Castor, Geness, Magduff), or the only published English spellings | The published ones (English Wikipedia's Elvandia Story page and pages citing it); no official English cast list exists. Every other name: natural Western spelling, in `glossary.md` |
| D10 | 2026-12-31 | Review agent, replaces D7 | - | `claude:claude-sonnet-5-6`, given in the harness prompt; codex no longer |
| D8 | 2026-12-31 | Existing saves, memory cards or savestates | - | None provided; build the debug tool as usual |
| D11 | 2027-01-01 | Release after the user playtest fixes | re-tour and v1.1, or v1.0 without a re-tour | v1.0 rebuilt with the fixes, no re-tour, published on GitHub, then a cleanup (replaces D6's "never publish"). The 73 tour sheets are waived: only pictures and subtitle times changed; the prologue, Ch 1 card and movies m05, m10, m11 were checked in the emulator |
| D12 | 2027-01-01 | Repo visibility | stay private, public | Public, after the v1.0 release (replaces D6's "never change repo visibility" for this repo); the user was told the history holds the Japanese script and the commit email |
