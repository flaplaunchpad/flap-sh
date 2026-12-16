# Pool Launch Protocol (beta)

Upstream: <https://docs.flap.sh/en/flap/v2/developers/pool-launch>
Reference code: [`contracts/pool-launch-example`](../../contracts/pool-launch-example)

Flap's second launch protocol, independent of the bonding curve. One transaction creates the tax token,
adds its liquidity directly to a DEX pool and burns the LP tokens – the token trades from the first block.

- Launch pages are on-chain **Launchers**, deployed by a **Launcher Factory**; each Launcher raises initial
  liquidity in its own way (presale, mint, crowdfund, …).
- Part of the supply can be reserved for a **Pool Launch Vault** running a mechanism on it.
- **Beta:** on BNB Chain mainnet the Launcher Factory (and any Vault Factory) must be audited and enabled by Flap.

| Page | Summary |
|---|---|
| [Basic mechanism](mechanism.md) | Launch flow, reserves, Token Dock, graduation, beta access |
| [Build an indexer](indexer.md) | Portal and token events, reads, structs, enums, Launcher description |
| [Launch tokens](launch-tokens.md) | How a launch happens during the beta |
| [Build Launchers and vaults](build.md) | Launcher + factory, `launchTaxTokenV2`, fee slots, distribution, vault factory, Token Dock, UI |

Contract addresses: [contract-addresses.md](../contract-addresses.md#pool-launch-protocol).
