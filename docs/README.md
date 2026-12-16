# Flap developer documentation

This folder is the in-repo developer reference for Flap. It covers every page of the
v2 developer docs at <https://docs.flap.sh/en/flap>, reorganised next to the code that
implements it. The website remains the canonical source; each page links back to it.

## Start here

| Page | What it covers |
|---|---|
| [Overview](overview.md) | What Flap is, the two launch protocols, tax tokens and vaults |
| [Official links](official-links.md) | Website, socials, docs in other languages |
| [Contract addresses](contract-addresses.md) | Every deployed contract, per protocol and chain (generated) |
| [Protocol economics](protocol-economics.md) | Protocol fees |
| [Media kit](media-kit.md) | Brand colours and logo assets |

## Bonding Curve Protocol

| Page | Code |
|---|---|
| [Protocol overview](bonding-curve/README.md) | |
| [Basic mechanism](bonding-curve/mechanism.md) | |
| [PreBond tax](bonding-curve/prebond-tax.md) | |
| [Customisation using a vault](bonding-curve/vaults.md) | |
| [Tax Token V3](bonding-curve/tax-token-v3.md) | `contracts/vault-example/src/flap/IFlapTaxTokenV3.sol`, `ITaxProcessor.sol` |
| [Agent ID gate](bonding-curve/agent-id-gate.md) | |
| [Build an indexer](bonding-curve/indexer.md) | |
| [Launch tokens](bonding-curve/launch-tokens.md) | `skills/launch-bnb-token-on-flap` |
| [Build a Tax Vault](bonding-curve/build-vaults.md) | `contracts/vault-example` |

## Pool Launch Protocol (beta)

| Page | Code |
|---|---|
| [Protocol overview](pool-launch/README.md) | |
| [Basic mechanism](pool-launch/mechanism.md) | |
| [Build an indexer](pool-launch/indexer.md) | |
| [Launch tokens](pool-launch/launch-tokens.md) | |
| [Build Launchers and Pool Launch Vaults](pool-launch/build.md) | `contracts/pool-launch-example` |

## Apps, infrastructure and agents

| Page | Code |
|---|---|
| [Flap Apps](flap-apps.md) | `apps/vault-component-template` |
| [Infrastructure overview](infrastructure/README.md) | |
| [IPFS gateway](infrastructure/ipfs-gateway.md) | |
| [AI Oracle](infrastructure/ai-oracle.md) | `contracts/vault-example/src/flap/IFlapAIProvider.sol` |
| [Video Generator](infrastructure/video-generator.md) | |
| [Trigger Service](infrastructure/trigger-service.md) | `contracts/vault-example/src/flap/IFlapTriggerService.sol` |
| [X Verifier](infrastructure/x-verifier.md) | |
| [VaultEX](infrastructure/vault-ex.md) | `contracts/vault-example/src/flap/IFlapVaultEx.sol` |
| [TCG infrastructure](infrastructure/tcg.md) | |
| [Gas sponsorship](infrastructure/gas-sponsorship.md) | |
| [Shared Indexer (FSI)](infrastructure/shared-indexer.md) | |
| [Token Locker](infrastructure/token-locker.md) | |
| [Agent skills](agent-skills.md) | `skills/` |

## Legacy material

Role-based guides from the previous docs (Token Launcher Developers, Vault Developers, …) and
Tax Token V1/V2 details live in the archived v1 docs: <https://docs.flap.sh/en/flap/archive>.
