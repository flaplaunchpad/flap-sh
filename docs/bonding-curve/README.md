# Bonding Curve Protocol

Upstream: <https://docs.flap.sh/en/flap/v2/developers/bonding-curve>

Flap's original launch protocol. A token starts on Flap's bonding curve, where buyers and sellers
trade against the curve. When enough supply has been sold, the token migrates to a DEX and the
curve's quote reserve becomes DEX liquidity.

Tokens launch through the bonding-curve **`Portal`**, or through **`VaultPortal`** to attach a
Tax Vault that controls how tax revenue is distributed.

| Page | Summary |
|---|---|
| [Basic mechanism](mechanism.md) | Curve formula, per-chain parameters, migration |
| [PreBond tax](prebond-tax.md) | How tax tokens are taxed while still on the curve |
| [Customisation using a vault](vaults.md) | `Portal` vs `VaultPortal`, what a vault is |
| [Tax Token V3](tax-token-v3.md) | The current tax token: asymmetric rates, commission, dividends, liquidation |
| [Agent ID gate](agent-id-gate.md) | Restrict curve trading to Agent ID holders with a 2% buy cap |
| [Build an indexer](indexer.md) | Events, reads, structs, enums, extension encoding |
| [Launch tokens](launch-tokens.md) | Metadata, salt mining, `newTokenV6` / `newTokenV7`, errors |
| [Build a Tax Vault](build-vaults.md) | Vault and factory interfaces, beacon proxies, commission, audit, UI |

Contract addresses: [contract-addresses.md](../contract-addresses.md#bonding-curve-protocol).
