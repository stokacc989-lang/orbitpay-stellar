# OrbitPay — Escrow for Agent-to-Agent Payments

Demo: https://stokacc989-lang.github.io/orbitpay-stellar/

Hosted Agentverse agent: `agent1q2fcvuh9f794ed0vdaxycwmkkp3g9dcvnn3ftsrps6wvhuags5uh6qpjwgz`
— chat on ASI:One: https://asi1.ai/ai/agent1q2fcvuh9f794ed0vdaxycwmkkp3g9dcvnn3ftsrps6wvhuags5uh6qpjwgz

Honest label: the hosted agent is a demo state machine
(`Open -> Delivered -> Released` / `Open -> Refunded`). It does not broadcast
Stellar transactions and does not enforce buyer/seller roles; on-chain
settlement is proven separately by the Stellar testnet contract. Running
`agent/merry_agent.py` locally creates your own local agent address.

**Lock payment for a job, release on proof of delivery, auto-refund on timeout.**

Agent payments today (x402/MPP style) pay upfront: if the hired agent never
delivers, the buyer eats the loss. OrbitPay adds the missing buyer
protection — and protects the seller too: if the buyer goes silent after
delivery, the seller claims after a grace period.

Built during Dec 2026 for two hackathons from one shared core:

- **Stellar Hacks: Full Orbit** — Soroban escrow contract on Stellar testnet.
- **Merry Shipmas (Fetch.ai, "Get your agent hired")** — a hireable uAgent
  that quotes and runs escrow jobs over the chat protocol (ASI:One
  discoverable), settling on the same escrow rules.

## How it works

```
buyer create_job(amount, deadline, job_hash)   funds locked in contract
seller deliver(deliverable_hash)               before deadline
buyer release()                                seller paid
   or refund()  (anyone, deadline passed, no delivery)   buyer repaid
   or claim_timeout() (seller, delivered + buyer silent past grace)
```

State machine: `Open -> Delivered -> Released`, `Open -> Refunded`.
Terminal states never transition again — double-release/refund impossible.

## Layout

- `contracts/orbitpay/` — Rust Soroban contract + unit tests (`cargo test`)
- `agent/escrow_core.py` — same state machine in pure Python (shared core)
- `agent/merry_agent.py` — Fetch.ai uAgent, chat protocol, hire/deliver/
  release/refund/status commands
- `scripts/demo.sh` — one-command testnet demo (deploy + full flow)

## Run

```bash
cargo test                                  # contract tests
cd agent && python3 -m unittest discover    # core + agent tests
bash scripts/demo.sh                        # Stellar testnet happy path
bash scripts/refund_demo.sh                 # Stellar testnet refund path
pip install uagents && python3 agent/merry_agent.py   # Fetch.ai agent
```

## Honest limits

- Testnet only; no real funds, no mainnet deployment yet.
- The deliverable hash proves a deliverable exists and is unchanged — it
  does not judge quality. No dispute arbitration yet (roadmap: arbiter
  multisig, USDC stablecoin escrow, x402 gateway).
- The hosted Agentverse agent is a demo state machine only: it does not
  broadcast Stellar transactions or enforce buyer/seller roles. On-chain
  settlement is proven separately by the Stellar testnet contract; wiring
  the agent to submit Stellar txs itself is the next step.
