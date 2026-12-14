# OrbitPay testnet deployment — 15 Dec 2026 ~00:00 WIB

- Contract: `CAPVT35APRDXYLWKTAWUVHPAF32PL2VQDL664H26UZ25EJSW4HJXF3ZH`
- Explorer: https://stellar.expert/explorer/testnet/contract/CAPVT35APRDXYLWKTAWUVHPAF32PL2VQDL664H26UZ25EJSW4HJXF3ZH
- Token: native XLM SAC testnet `CDLZFC3SYJYDZT7K67VZ75HPJVIEUVNIXF47ZG2FB2RMQQVU2HHGCYSC`
- Buyer: `GDO5K5TCXFHZVAXCIZUI2ZGPADDNOBPAFME5BWTMJZMWQFGV7WS3KAEX`
- Seller: `GABTRVNPIBNWUVQMTHHN2DS4DWFYTKUL5VMDT5N5OOSFWRREA2KHXVDH`
- Job #0: lock 1 XLM -> deliver -> release, final status Released
  - create: https://stellar.expert/explorer/testnet/tx/3dbdd50ed7278955689edea73dccf202aa9dd17480d905fa2b3936a51d00d7b4
  - deliver: https://stellar.expert/explorer/testnet/tx/8c5c387449902886d98eaf297a5c981c077a09d043a768b43796dd85b89dc208
  - release: https://stellar.expert/explorer/testnet/tx/0f6d40faace2766acfd7341e986d112b70f04b9a10f8ba09fec3c8fd71546d47
- Reproduce: `STELLAR=~/workspace/.tools/stellar bash scripts/demo.sh`
  (deploys a fresh contract each run; friendbot-funded identities)
- Fetch.ai agent address (dev seed): `agent1qdwtw2unezgmx0zdmnecfkg6xp6dypls0kg5le4ts8dacefct76pxh9ltfp`
