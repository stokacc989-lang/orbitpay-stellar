# OrbitPay — Escrow for Agent-to-Agent Payments

Demo: https://stokacc989-lang.github.io/orbitpay-stellar/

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
- The Fetch.ai agent tracks jobs with the shared core; on-chain settlement
  is the Stellar contract. Wiring the agent to submit Stellar txs itself is
  the next step.
