"""OrbitPay Escrow Agent — Merry Shipmas (Fetch.ai challenge: "Get your agent hired").

A hireable uAgent that sells one service: escrow-protected job settlement
for agent-to-agent work. A buyer agent/human hires it with a job spec and
amount; this agent quotes the escrow terms, records the job in the shared
escrow core (escrow_core.py — same state machine as the Stellar Soroban
contract), and walks both sides through deliver -> release, with automatic
refund on timeout and seller claim if the buyer goes silent.

Settlement rail: Stellar testnet OrbitPay contract (see ../contracts).
This agent never holds real funds; testnet only.

Run:  python merry_agent.py          (local, mailbox via Agentverse if
                                       AGENTVERSE_API_KEY is set in env)
Chat protocol compatible so ASI:One can discover and talk to it.
"""
from __future__ import annotations

import os
import time
from datetime import datetime, timezone
from uuid import uuid4

from escrow_core import Escrow, EscrowError, sha256_hex

try:
    from uagents import Agent, Context, Model, Protocol
    from uagents_core.contrib.protocols.chat import (
        ChatAcknowledgement,
        ChatMessage,
        TextContent,
        chat_protocol_spec,
    )
except ImportError:  # pragma: no cover - exercised only without deps
    Agent = None  # type: ignore

SERVICE_NAME = "OrbitPay Escrow Agent"
TAGLINE = ("Escrow for agent-to-agent jobs: lock payment, release on proof "
           "of delivery, auto-refund on timeout.")

escrow = Escrow()
# Demo float so quotes can be exercised end-to-end in chat (testnet units).
escrow.fund("demo-buyer", 10_000_000)


def handle_text(text: str, sender: str) -> str:
    """Pure command handler — unit-testable without the uAgents runtime.

    Commands:
      hire <amount> <hours> <job description...>   create escrow job
      deliver <job_id> <deliverable text...>       record delivery hash
      release <job_id>                             buyer pays seller
      refund <job_id>                              refund after deadline
      status <job_id>                              job status
      help                                         this list
    """
    parts = text.strip().split(maxsplit=3)
    if not parts:
        return f"{SERVICE_NAME}: {TAGLINE} Send 'help'."
    cmd = parts[0].lower()
    try:
        if cmd == "help":
            return (
                f"{SERVICE_NAME} — {TAGLINE}\n"
                "hire <amount> <hours> <job description>  lock escrow for a job\n"
                "deliver <job_id> <deliverable>           record delivery proof\n"
                "release <job_id>                         buyer releases payment\n"
                "refund <job_id>                          refund after deadline\n"
                "status <job_id>                          check a job"
            )
        if cmd == "hire" and len(parts) == 4:
            amount, hours, spec = int(parts[1]), float(parts[2]), parts[3]
            buyer = sender or "demo-buyer"
            if escrow.balance(buyer) < amount:
                escrow.fund(buyer, amount)  # testnet demo float
            jid = escrow.create_job(
                buyer, SERVICE_NAME, amount,
                time.time() + hours * 3600, sha256_hex(spec))
            return (f"Job #{jid} created: {amount} units locked in escrow, "
                    f"deadline in {hours}h, spec hash {sha256_hex(spec)[:16]}… "
                    f"Deliver with: deliver {jid} <your deliverable>")
        if cmd == "deliver" and len(parts) >= 3:
            jid = int(parts[1])
            rest = text.strip().split(maxsplit=2)[2]
            escrow.deliver(SERVICE_NAME, jid, sha256_hex(rest))
            return (f"Job #{jid} delivered. Proof hash "
                    f"{sha256_hex(rest)[:16]}… Buyer: release {jid}")
        if cmd == "release" and len(parts) == 2:
            jid = int(parts[1])
            escrow.release(escrow.jobs[jid].buyer, jid)
            return f"Job #{jid} released. Seller paid {escrow.jobs[jid].amount} units."
        if cmd == "refund" and len(parts) == 2:
            jid = int(parts[1])
            escrow.refund(jid)
            return f"Job #{jid} refunded to buyer."
        if cmd == "status" and len(parts) == 2:
            job = escrow.jobs[int(parts[1])]
            return (f"Job #{job.id}: {job.status.value}, amount {job.amount}, "
                    f"buyer {job.buyer}, seller {job.seller}, "
                    f"history {' -> '.join(job.history)}")
    except (EscrowError, ValueError, KeyError) as exc:
        return f"Cannot do that: {exc}"
    return "Unknown command. Send 'help'."


def build_agent() -> "Agent":
    if Agent is None:
        raise RuntimeError("uagents not installed: pip install uagents")
    agent = Agent(
        name="orbitpay-escrow-agent",
        seed=os.environ.get("ORBITPAY_AGENT_SEED", "orbitpay-escrow-dev-seed"),
        port=8001,
        mailbox=bool(os.environ.get("AGENTVERSE_API_KEY")),
    )
    chat = Protocol(spec=chat_protocol_spec)

    @chat.on_message(ChatMessage)
    async def on_chat(ctx: Context, sender: str, msg: ChatMessage):
        await ctx.send(sender, ChatAcknowledgement(
            timestamp=datetime.now(timezone.utc),
            acknowledged_msg_id=msg.msg_id))
        text = "".join(item.text for item in msg.content
                       if isinstance(item, TextContent))
        reply = handle_text(text, sender)
        await ctx.send(sender, ChatMessage(
            timestamp=datetime.now(timezone.utc),
            msg_id=uuid4(),
            content=[TextContent(type="text", text=reply)]))

    @chat.on_message(ChatAcknowledgement)
    async def on_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
        ctx.logger.info(f"ack from {sender}")

    agent.include(chat, publish_manifest=True)
    return agent


if __name__ == "__main__":
    build_agent().run()
