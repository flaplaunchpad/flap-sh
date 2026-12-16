# Overview

Upstream: <https://docs.flap.sh/en/flap> · <https://docs.flap.sh/en/flap/v2/developers>

Flap is an on-chain token launch protocol for EVM chains. It ships two **independent** launch
protocols; every token belongs to exactly one of them.

| | Bonding Curve launch | Pool Launch (beta) |
|---|---|---|
| Token starts on | Flap's bonding curve | A DEX pool, from the first block |
| Liquidity | Added at migration, from the curve's reserve | Supplied by the creator/Launcher at launch |
| Supply | Fixed: 1,000,000,000 | Chosen by the creator (100 – 10^15) |
| Reserved supply for a mechanism | No | Yes, held by a Pool Launch Vault (via Token Dock) |
| Tax revenue customisation | Tax Vault | Pool Launch Vault |
| Entry point | `Portal` / `VaultPortal` | Pool Launch `Portal` |
| LP | Created at migration | Burned in the launch transaction |

## Tax tokens and vaults

- Both protocols support **tax tokens**. The UI offers tax rates of 1%, 3%, 5% or 10%; on-chain,
  buy and sell rates are set independently in basis points (see [Tax Token V3](bonding-curve/tax-token-v3.md)).
- A **Flap Tax Vault** is a smart contract that receives tax revenue and decides what happens to it:
  splitting, buy-back-and-burn, dividends, staking, games, and so on.
- Developers publish vault templates as **Vault Factories**. Anyone can launch with any factory
  (permissionless); audited factories get a low-risk badge.
- Pool Launch burns its LP tokens, so liquidity cannot be pulled. Part of the supply can be reserved
  for a Pool Launch Vault, and developers can build custom launch pages (Launchers) for fundraising.

## Ecosystem

Flap tokens are supported by wallets and terminals including OKX Wallet, Binance Wallet, GMGN,
Debot, Ave.ai, Dragun and Axiom.

## How each protocol guide is organised

Both protocol sections follow the same four parts:

1. **Basic mechanism** – how the protocol works.
2. **Build an indexer** – events to index and on-chain reads.
3. **Launch tokens** – how to launch.
4. **Build on the protocol** – vaults, Launchers and their UIs.

Shared services usable from either protocol are described under [infrastructure](infrastructure/README.md).
