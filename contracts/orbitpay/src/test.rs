use super::*;
use soroban_sdk::testutils::{Address as _, Ledger as _};
use soroban_sdk::token::{Client as TokenClient, StellarAssetClient};

fn setup() -> (Env, OrbitPayClient<'static>, TokenClient<'static>, Address, Address) {
    let env = Env::default();
    env.mock_all_auths();
    let admin = Address::generate(&env);
    let sac = env.register_stellar_asset_contract_v2(admin);
    let token_addr = sac.address();
    let token_admin = StellarAssetClient::new(&env, &token_addr);
    let token = TokenClient::new(&env, &token_addr);

    let contract_id = env.register(OrbitPay, ());
    let client = OrbitPayClient::new(&env, &contract_id);
    client.init(&token_addr);

    let buyer = Address::generate(&env);
    let seller = Address::generate(&env);
    token_admin.mint(&buyer, &1_000);
    (env, client, token, buyer, seller)
}

fn hash(env: &Env, byte: u8) -> BytesN<32> {
    BytesN::from_array(env, &[byte; 32])
}

#[test]
fn happy_path_release() {
    let (env, client, token, buyer, seller) = setup();
    let deadline = env.ledger().sequence() + 100;
    let id = client.create_job(&buyer, &seller, &400, &deadline, &hash(&env, 1));
    assert_eq!(token.balance(&buyer), 600);
    assert_eq!(client.get_job(&id).status, Status::Open);

    client.deliver(&seller, &id, &hash(&env, 2));
    assert_eq!(client.get_job(&id).status, Status::Delivered);

    client.release(&buyer, &id);
    assert_eq!(token.balance(&seller), 400);
    assert_eq!(client.get_job(&id).status, Status::Released);
}

#[test]
fn refund_after_deadline_no_delivery() {
    let (env, client, token, buyer, seller) = setup();
    let deadline = env.ledger().sequence() + 10;
    let id = client.create_job(&buyer, &seller, &250, &deadline, &hash(&env, 3));

    // Too early.
    assert!(client.try_refund(&id).is_err());

    env.ledger().set_sequence_number(deadline + 1);
    client.refund(&id);
    assert_eq!(token.balance(&buyer), 1_000);
    assert_eq!(client.get_job(&id).status, Status::Refunded);
}

#[test]
fn seller_claims_after_grace_when_buyer_silent() {
    let (env, client, token, buyer, seller) = setup();
    let deadline = env.ledger().sequence() + 10;
    let id = client.create_job(&buyer, &seller, &300, &deadline, &hash(&env, 4));
    client.deliver(&seller, &id, &hash(&env, 5));

    // Grace not over yet.
    env.ledger().set_sequence_number(deadline + 1);
    assert!(client.try_claim_timeout(&seller, &id).is_err());

    env.ledger()
        .set_sequence_number(deadline + RELEASE_GRACE_LEDGERS + 1);
    client.claim_timeout(&seller, &id);
    assert_eq!(token.balance(&seller), 300);
    assert_eq!(client.get_job(&id).status, Status::Released);
}

#[test]
fn guards() {
    let (env, client, _token, buyer, seller) = setup();
    let now = env.ledger().sequence();
    // Zero amount, same party, past deadline.
    assert!(client
        .try_create_job(&buyer, &seller, &0, &(now + 10), &hash(&env, 6))
        .is_err());
    assert!(client
        .try_create_job(&buyer, &buyer, &10, &(now + 10), &hash(&env, 6))
        .is_err());
    assert!(client
        .try_create_job(&buyer, &seller, &10, &now, &hash(&env, 6))
        .is_err());

    let id = client.create_job(&buyer, &seller, &100, &(now + 10), &hash(&env, 6));
    // Release before delivery, deliver by wrong seller, double deliver.
    assert!(client.try_release(&buyer, &id).is_err());
    let stranger = Address::generate(&env);
    assert!(client.try_deliver(&stranger, &id, &hash(&env, 7)).is_err());
    client.deliver(&seller, &id, &hash(&env, 7));
    assert!(client.try_deliver(&seller, &id, &hash(&env, 8)).is_err());
    // Refund after delivery is not allowed.
    env.ledger().set_sequence_number(now + 11);
    assert!(client.try_refund(&id).is_err());
    // Double release impossible.
    client.release(&buyer, &id);
    assert!(client.try_release(&buyer, &id).is_err());
    assert!(client.try_refund(&id).is_err());
    // Unknown job.
    assert!(client.try_get_job(&999).is_err());
}

#[test]
fn deliver_after_deadline_rejected() {
    let (env, client, _token, buyer, seller) = setup();
    let deadline = env.ledger().sequence() + 5;
    let id = client.create_job(&buyer, &seller, &100, &deadline, &hash(&env, 9));
    env.ledger().set_sequence_number(deadline + 1);
    assert!(client.try_deliver(&seller, &id, &hash(&env, 10)).is_err());
}
