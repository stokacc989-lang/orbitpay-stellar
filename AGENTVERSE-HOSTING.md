# Agentverse hosting — exact steps (researched 15 Dec 2026)

Goal: host `agent/merry_agent.py` so ASI:One can discover/chat it, then paste
into Merry Shipmas dashboard: ASI:One link, Agentverse address
(`agent1qdwtw2unezgmx0zdmnecfkg6xp6dypls0kg5le4ts8dacefct76pxh9ltfp` dev-seed;
will change if seed changes), one example request, connect Fetch user counter.

## Key fact: AGENTVERSE_API_KEY is browser-only
No API/CLI route mints the first key. Official docs
(https://innovationlab.fetch.ai/resources/docs/agentverse/agentverse-api-key):
key is created in Agentverse web UI, shown once, re-auth + "Allow Access"
required. ASI:One account (junikovlak, active) is a different product/key
(`ASI_ONE_API_KEY` from asi1.ai) — not a substitute.

## Browser steps for parent (cloud browser, Google junikovlak self-tap)
1. https://agentverse.ai — sign in (Google junikovlak@gmail.com).
   If no Agentverse account yet, create one with same Google account.
2. Profile avatar (top-right) -> **API Keys**
   (direct: https://agentverse.ai/profile/api-keys).
3. **+ New API Key**: name `orbitpay-merry`, write access / all resources,
   longest permission duration offered.
4. **Generate API Key** -> re-authenticate -> **Allow Access**.
5. Copy key once (cannot view again). Store ONLY in env/secret file
   (e.g. `~/workspace/escrow-agent-core/.env` mode 600, gitignored) as
   `AGENTVERSE_API_KEY=...`. Never commit, never paste in chat/logs.
6. Also set a real `ORBITPAY_AGENT_SEED` secret before hosting (dev seed is
   public in repo history; changing seed changes agent address — do it
   BEFORE registering, then use the new address everywhere).

## Then agent-side (no browser)
```bash
cd ~/workspace/escrow-agent-core/agent
set -a; source ../.env; set +a
~/workspace/.venvs/merry/bin/python merry_agent.py   # mailbox=True via env key
```
`merry_agent.py` already sets `mailbox=bool(AGENTVERSE_API_KEY)` and includes
chat protocol with `publish_manifest=True`. Verify log lines: mailbox client
started + access token acquired + agent address. Keep process running
(mailbox agents run locally; Agentverse relays). For always-on hosting use
Agentverse hosted agent upload instead (Agents -> + Launch an Agent) — that
path is also browser-driven; mailbox route is enough if process stays up.

## Merry dashboard proof (browser, after hosting verified)
app.merryshipmas.com project `orbitpay-escrow-agent`:
- Public demo URL: https://stokacc989-lang.github.io/orbitpay-stellar/
- What did you build (<=200 chars): escrow agent + Stellar contract address
- ASI:One link: Agentverse -> Agent Profile -> Share -> ASI:One
- Agentverse address: final agent1q... (post-seed-change)
- Example request: `hire 1000000 24 write a haiku about escrow`
- Connect Fetch user counter (required; links/address alone not counted)
Deadline 20 Dec 14:59 WIB. No final submit until counter connected.
