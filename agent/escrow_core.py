"""Shared escrow state machine — mirror of contracts/orbitpay (Soroban).

One core, two hackathons:
- Stellar OrbitPay: this logic lives on-chain in the Soroban contract.
- Merry Shipmas (Fetch.ai): the uAgent in merry_agent.py uses this module
  to quote, accept and track escrow jobs conversationally, then points the
  buyer at the on-chain escrow for settlement.

Pure stdlib, no network, fully unit-tested (test_escrow_core.py).
"""
from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field
from enum import Enum

RELEASE_GRACE_SECONDS = 86_400  # 1 day, mirrors RELEASE_GRACE_LEDGERS


class Status(str, Enum):
    OPEN = "open"
    DELIVERED = "delivered"
    RELEASED = "released"
    REFUNDED = "refunded"


class EscrowError(Exception):
    pass


def sha256_hex(data: bytes | str) -> str:
    if isinstance(data, str):
        data = data.encode()
    return hashlib.sha256(data).hexdigest()


@dataclass
class Job:
    id: int
    buyer: str
    seller: str
    amount: int  # smallest unit (stroops on Stellar)
    deadline: float  # unix seconds
    job_hash: str
    deliverable_hash: str | None = None
    status: Status = Status.OPEN
    history: list[str] = field(default_factory=list)


class Escrow:
    """In-memory ledger with the exact transition rules of the contract."""

    def __init__(self) -> None:
        self.jobs: dict[int, Job] = {}
        self.balances: dict[str, int] = {}
        self._next_id = 0

    def fund(self, who: str, amount: int) -> None:
        self.balances[who] = self.balances.get(who, 0) + amount

    def balance(self, who: str) -> int:
        return self.balances.get(who, 0)

    def create_job(self, buyer: str, seller: str, amount: int,
                   deadline: float, job_hash: str,
                   now: float | None = None) -> int:
        now = time.time() if now is None else now
        if amount <= 0:
            raise EscrowError("amount must be > 0")
        if buyer == seller:
            raise EscrowError("buyer and seller must differ")
        if deadline <= now:
            raise EscrowError("deadline in the past")
        if self.balance(buyer) < amount:
            raise EscrowError("insufficient balance")
        self.balances[buyer] -= amount
        job = Job(self._next_id, buyer, seller, amount, deadline, job_hash)
        job.history.append("created")
        self.jobs[job.id] = job
        self._next_id += 1
        return job.id

    def _job(self, job_id: int) -> Job:
        if job_id not in self.jobs:
            raise EscrowError("job not found")
        return self.jobs[job_id]

    def deliver(self, seller: str, job_id: int, deliverable_hash: str,
                now: float | None = None) -> None:
        now = time.time() if now is None else now
        job = self._job(job_id)
        if job.seller != seller:
            raise EscrowError("only the seller can deliver")
        if job.status is not Status.OPEN:
            raise EscrowError("job is not open")
        if now > job.deadline:
            raise EscrowError("deadline passed")
        job.deliverable_hash = deliverable_hash
        job.status = Status.DELIVERED
        job.history.append("delivered")

    def release(self, buyer: str, job_id: int) -> None:
        job = self._job(job_id)
        if job.buyer != buyer:
            raise EscrowError("only the buyer can release")
        if job.status is not Status.DELIVERED:
            raise EscrowError("job is not delivered")
        job.status = Status.RELEASED
        job.history.append("released")
        self.fund(job.seller, job.amount)

    def claim_timeout(self, seller: str, job_id: int,
                      now: float | None = None) -> None:
        now = time.time() if now is None else now
        job = self._job(job_id)
        if job.seller != seller:
            raise EscrowError("only the seller can claim")
        if job.status is not Status.DELIVERED:
            raise EscrowError("job is not delivered")
        if now <= job.deadline + RELEASE_GRACE_SECONDS:
            raise EscrowError("grace period not over")
        job.status = Status.RELEASED
        job.history.append("claimed")
        self.fund(job.seller, job.amount)

    def refund(self, job_id: int, now: float | None = None) -> None:
        now = time.time() if now is None else now
        job = self._job(job_id)
        if job.status is not Status.OPEN:
            raise EscrowError("job is not open")
        if now <= job.deadline:
            raise EscrowError("deadline not reached")
        job.status = Status.REFUNDED
        job.history.append("refunded")
        self.fund(job.buyer, job.amount)
