#!/usr/bin/env bash
# OrbitPay testnet demo — one command: bash scripts/demo.sh
# Needs: stellar-cli on PATH (or STELLAR=/path/to/stellar), cargo.
# Testnet only. Creates two funded testnet identities, deploys OrbitPay,
# runs create -> deliver -> release and prints every tx hash.
set -euo pipefail
STELLAR="${STELLAR:-stellar}"
NET=testnet
# Native XLM SAC on testnet (verify before mainnet use — testnet only here).
XLM_SAC="CDLZFC3SYJYDZT7K67VZ75HPJVIEUVNIXF47ZG2FB2RMQQVU2HHGCYSC"

cd "$(dirname "$0")/.."
export PATH="$HOME/.cargo/bin:$PATH"

echo "== build contract =="
cargo build --release --target wasm32v1-none -p orbitpay
WASM=target/wasm32v1-none/release/orbitpay.wasm

echo "== identities (friendbot-funded testnet) =="
for name in orbitpay-buyer orbitpay-seller; do
  $STELLAR keys generate "$name" --network $NET 2>/dev/null || true
  addr=$($STELLAR keys address "$name")
  curl -s "https://friendbot.stellar.org/?addr=$addr" >/dev/null || true
done
BUYER=$($STELLAR keys address orbitpay-buyer)
SELLER=$($STELLAR keys address orbitpay-seller)
echo "buyer=$BUYER seller=$SELLER"

echo "== deploy =="
CONTRACT=$($STELLAR contract deploy --wasm "$WASM" \
  --source-account orbitpay-buyer --network $NET)
echo "contract=$CONTRACT"
$STELLAR contract invoke --id "$CONTRACT" --source-account orbitpay-buyer \
  --network $NET -- init --token "$XLM_SAC"

LEDGER=$(curl -s https://soroban-testnet.stellar.org -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"getLatestLedger"}' | \
  python3 -c "import sys,json;print(json.load(sys.stdin)['result']['sequence'])")
DEADLINE=$((LEDGER + 720))  # ~1 hour
JOB_HASH=$(python3 -c "import hashlib;print(hashlib.sha256(b'write a haiku about escrow').hexdigest())")
DELIV_HASH=$(python3 -c "import hashlib;print(hashlib.sha256(b'funds locked, proof delivered').hexdigest())")

echo "== create job: lock 1 XLM (10000000 stroops) =="
JOB_ID=$($STELLAR contract invoke --id "$CONTRACT" --source-account orbitpay-buyer \
  --network $NET -- create_job --buyer "$BUYER" --seller "$SELLER" \
  --amount 10000000 --deadline_ledger "$DEADLINE" --job_hash "$JOB_HASH")
echo "job_id=$JOB_ID"

echo "== deliver =="
$STELLAR contract invoke --id "$CONTRACT" --source-account orbitpay-seller \
  --network $NET -- deliver --seller "$SELLER" --job_id "$JOB_ID" \
  --deliverable_hash "$DELIV_HASH"

echo "== release =="
$STELLAR contract invoke --id "$CONTRACT" --source-account orbitpay-buyer \
  --network $NET -- release --buyer "$BUYER" --job_id "$JOB_ID"

echo "== final job state =="
$STELLAR contract invoke --id "$CONTRACT" --source-account orbitpay-buyer \
  --network $NET -- get_job --job_id "$JOB_ID"
echo "Explorer: https://stellar.expert/explorer/testnet/contract/$CONTRACT"
