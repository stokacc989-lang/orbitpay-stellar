#![no_std]
//! OrbitPay — escrow for agent-to-agent payments on Stellar (Soroban).
//!
//! Buyer locks tokens for one job. Seller delivers a deliverable hash before
//! the deadline. Buyer releases payment, or:
//!   - anyone refunds the buyer if the deadline passes with no delivery, or
//!   - the seller claims after a grace period if the buyer goes silent
//!     after delivery (protects the seller from a disappearing buyer).
//!
//! State machine: Open -> Delivered -> Released
//!                Open -> Refunded
//!                Delivered -> Released (buyer release or seller timeout claim)
//! Terminal states (Released, Refunded) can never transition again, so
//! double-release / double-refund are impossible by construction.
//!
//! Honest limits: the deliverable hash proves a deliverable exists and is
//! unchanged; it does not judge quality. There is no dispute arbitration.

use soroban_sdk::{
    contract, contracterror, contractimpl, contracttype, symbol_short, token, Address, BytesN,
    Env,
};

/// Ledgers after the deadline that a buyer has to release a delivered job
/// before the seller may claim. ~1 day at ~5s/ledger.
pub const RELEASE_GRACE_LEDGERS: u32 = 17_280;

#[contracterror]
#[derive(Copy, Clone, Debug, Eq, PartialEq)]
#[repr(u32)]
pub enum Error {
    AlreadyInitialized = 1,
    NotInitialized = 2,
    InvalidAmount = 3,
    DeadlineInPast = 4,
    JobNotFound = 5,
    WrongState = 6,
    NotSeller = 7,
    DeadlinePassed = 8,
    DeadlineNotReached = 9,
    SameParty = 10,
}

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum Status {
    Open,
    Delivered,
    Released,
    Refunded,
}

#[contracttype]
#[derive(Clone, Debug)]
pub struct Job {
    pub buyer: Address,
    pub seller: Address,
    pub amount: i128,
    pub deadline_ledger: u32,
    pub job_hash: BytesN<32>,
    pub deliverable_hash: Option<BytesN<32>>,
    pub status: Status,
}

#[contracttype]
pub enum DataKey {
    Token,
    NextId,
    Job(u64),
}

#[contract]
pub struct OrbitPay;

#[contractimpl]
impl OrbitPay {
    /// Set the token contract (e.g. the native XLM SAC on testnet) once.
    pub fn init(env: Env, token: Address) -> Result<(), Error> {
        if env.storage().instance().has(&DataKey::Token) {
            return Err(Error::AlreadyInitialized);
        }
        env.storage().instance().set(&DataKey::Token, &token);
        env.storage().instance().set(&DataKey::NextId, &0u64);
        Ok(())
    }

    /// Buyer creates and funds a job in one call. Returns the job id.
    pub fn create_job(
        env: Env,
        buyer: Address,
        seller: Address,
        amount: i128,
        deadline_ledger: u32,
        job_hash: BytesN<32>,
    ) -> Result<u64, Error> {
        buyer.require_auth();
        if amount <= 0 {
            return Err(Error::InvalidAmount);
        }
        if buyer == seller {
            return Err(Error::SameParty);
        }
        if deadline_ledger <= env.ledger().sequence() {
            return Err(Error::DeadlineInPast);
        }
        let token_addr = Self::token(&env)?;
        token::Client::new(&env, &token_addr).transfer(
            &buyer,
            &env.current_contract_address(),
            &amount,
        );

        let id: u64 = env
            .storage()
            .instance()
            .get(&DataKey::NextId)
            .unwrap_or(0);
        let job = Job {
            buyer: buyer.clone(),
            seller: seller.clone(),
            amount,
            deadline_ledger,
            job_hash,
            deliverable_hash: None,
            status: Status::Open,
        };
        env.storage().persistent().set(&DataKey::Job(id), &job);
        env.storage()
            .instance()
            .set(&DataKey::NextId, &(id + 1));
        env.events().publish(
            (symbol_short!("created"), id),
            (buyer, seller, amount, deadline_ledger),
        );
        Ok(id)
    }

    /// Seller records proof of delivery (hash of the deliverable).
    pub fn deliver(
        env: Env,
        seller: Address,
        job_id: u64,
        deliverable_hash: BytesN<32>,
    ) -> Result<(), Error> {
        seller.require_auth();
        let mut job = Self::load(&env, job_id)?;
        if job.seller != seller {
            return Err(Error::NotSeller);
        }
        if job.status != Status::Open {
            return Err(Error::WrongState);
        }
        if env.ledger().sequence() > job.deadline_ledger {
            return Err(Error::DeadlinePassed);
        }
        job.deliverable_hash = Some(deliverable_hash.clone());
        job.status = Status::Delivered;
        env.storage().persistent().set(&DataKey::Job(job_id), &job);
        env.events()
            .publish((symbol_short!("delivered"), job_id), deliverable_hash);
        Ok(())
    }

    /// Buyer approves the delivery and pays the seller.
    pub fn release(env: Env, buyer: Address, job_id: u64) -> Result<(), Error> {
        buyer.require_auth();
        let mut job = Self::load(&env, job_id)?;
        if job.buyer != buyer {
            return Err(Error::WrongState);
        }
        if job.status != Status::Delivered {
            return Err(Error::WrongState);
        }
        job.status = Status::Released;
        env.storage().persistent().set(&DataKey::Job(job_id), &job);
        let token_addr = Self::token(&env)?;
        token::Client::new(&env, &token_addr).transfer(
            &env.current_contract_address(),
            &job.seller,
            &job.amount,
        );
        env.events()
            .publish((symbol_short!("released"), job_id), job.amount);
        Ok(())
    }

    /// Seller claims after delivery if the buyer stays silent past
    /// deadline + grace. Prevents a disappearing buyer from locking funds.
    pub fn claim_timeout(env: Env, seller: Address, job_id: u64) -> Result<(), Error> {
        seller.require_auth();
        let mut job = Self::load(&env, job_id)?;
        if job.seller != seller {
            return Err(Error::NotSeller);
        }
        if job.status != Status::Delivered {
            return Err(Error::WrongState);
        }
        if env.ledger().sequence() <= job.deadline_ledger + RELEASE_GRACE_LEDGERS {
            return Err(Error::DeadlineNotReached);
        }
        job.status = Status::Released;
        env.storage().persistent().set(&DataKey::Job(job_id), &job);
        let token_addr = Self::token(&env)?;
        token::Client::new(&env, &token_addr).transfer(
            &env.current_contract_address(),
            &job.seller,
            &job.amount,
        );
        env.events()
            .publish((symbol_short!("claimed"), job_id), job.amount);
        Ok(())
    }

    /// Permissionless refund: deadline passed, nothing delivered.
    pub fn refund(env: Env, job_id: u64) -> Result<(), Error> {
        let mut job = Self::load(&env, job_id)?;
        if job.status != Status::Open {
            return Err(Error::WrongState);
        }
        if env.ledger().sequence() <= job.deadline_ledger {
            return Err(Error::DeadlineNotReached);
        }
        job.status = Status::Refunded;
        env.storage().persistent().set(&DataKey::Job(job_id), &job);
        let token_addr = Self::token(&env)?;
        token::Client::new(&env, &token_addr).transfer(
            &env.current_contract_address(),
            &job.buyer,
            &job.amount,
        );
        env.events()
            .publish((symbol_short!("refunded"), job_id), job.amount);
        Ok(())
    }

    pub fn get_job(env: Env, job_id: u64) -> Result<Job, Error> {
        Self::load(&env, job_id)
    }

    pub fn job_count(env: Env) -> u64 {
        env.storage()
            .instance()
            .get(&DataKey::NextId)
            .unwrap_or(0)
    }

    fn token(env: &Env) -> Result<Address, Error> {
        env.storage()
            .instance()
            .get(&DataKey::Token)
            .ok_or(Error::NotInitialized)
    }

    fn load(env: &Env, job_id: u64) -> Result<Job, Error> {
        env.storage()
            .persistent()
            .get(&DataKey::Job(job_id))
            .ok_or(Error::JobNotFound)
    }
}

#[cfg(test)]
mod test;
