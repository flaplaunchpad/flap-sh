# Flap infrastructure

Upstream: <https://docs.flap.sh/en/flap/v2/developers/flap-infrastructures>

Shared services usable from either launch protocol (and from Flap Apps). Addresses:
[contract-addresses.md → Infrastructure](../contract-addresses.md#infrastructure).

| Service | What it does | Page |
|---|---|---|
| IPFS Gateway | Upload token image + metadata in one call; pin existing IPFS content on the Flap gateway | [ipfs-gateway.md](ipfs-gateway.md) |
| AI Oracle | Verifiable on-chain LLM decisions | [ai-oracle.md](ai-oracle.md) |
| Video Generator | On-chain AI video clips | [video-generator.md](video-generator.md) |
| Trigger Service | Delayed or immediate callbacks to your contract | [trigger-service.md](trigger-service.md) |
| X Verifier | Prove on-chain that an X account posted a text | [x-verifier.md](x-verifier.md) |
| VaultEX | Swap any token to another without writing DEX routing | [vault-ex.md](vault-ex.md) |
| TCG Infrastructure | Turn USDT revenue into Renaiss VRF Pokémon pack tickets (RPack) | [tcg.md](tcg.md) |
| Gas Sponsorship | Zero-gas-price relay on BNB Smart Chain; the contract pays the fee (rollout pending) | [gas-sponsorship.md](gas-sponsorship.md) |
| Shared Indexer (FSI) | Index and query any contract's events over HTTP (beta) | [shared-indexer.md](shared-indexer.md) |
| Token Locker | Vesting locks that keep earning dividends | [token-locker.md](token-locker.md) |

## Callback gas limits at a glance

| Service | Max callback gas |
|---|---|
| AI Oracle / Video Generator | 2,000,000 (fulfilment forwards ≤ 1M; refund call ≤ 1M) |
| Trigger Service | 2,000,000 |
| VaultEX | 200,000 |
