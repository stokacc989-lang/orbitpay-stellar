#!/usr/bin/env bash
# OrbitPay refund-path testnet demo: create short-deadline job, seller never
# delivers, anyone refunds after deadline. Testnet only, zero capital.
set -euo pipefail
STELLAR="${STELLAR:-stellar}"
NET=testnet
CONTRACT="${CONTRACT:-CAPVT35APRDXYLWKTAWUVHPAF32PL2VQDL664H26UZ25EJSW4HJXF3ZH}"
BUYER=$($STELLAR keys address orbitpay-buyer)
SELLER=$($STELLAR keys address orbitpay-seller)
ledger() { curl -s -m 20 https://soroban-testnet.stellar.org -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"getLatestLedger"}' | \
  python3 -c "import sys,json;print(json.load(sys.stdin)['result']['sequence'])"; }
LEDGER=$(ledger); DEADLINE=$((LEDGER + 15))
JOB_HASH=$(python3 -c "import hashlib;print(hashlib.sha256(b'refund demo: seller never delivers').hexdigest())")
echo "ledger=$LEDGER deadline=$DEADLINE contract=$CONTRACT"
echo "== create job: lock 1 XLM, seller will not deliver =="
JOB_ID=$($STELLAR contract invoke --id "$CONTRACT" --source-account orbitpay-buyer \
  --network $NET -v -- create_job --buyer "$BUYER" --seller "$SELLER" \
  --amount 10000000 --deadline_ledger "$DEADLINE" --job_hash "$JOB_HASH" 2> >(tee /tmp/orbitpay_create.log >&2))
echo "job_id=$JOB_ID"
echo "== waiting for ledger > $DEADLINE =="
while [ "$(ledger)" -le "$DEADLINE" ]; do sleep 5; done
echo "ledger now $(ledger)"
echo "== refund (anyone can call) =="
$STELLAR contract invoke --id "$CONTRACT" --source-account orbitpay-buyer \
  --network $NET -v -- refund --job_id "$JOB_ID" 2> >(tee /tmp/orbitpay_refund.log >&2)
echo "== final job state =="
$STELLAR contract invoke --id "$CONTRACT" --source-account orbitpay-buyer \
  --network $NET -- get_job --job_id "$JOB_ID"
grep -oiE '[0-9a-f]{64}' /tmp/orbitpay_create.log /tmp/orbitpay_refund.log | sort -u || true
