# Flap Apps (draft spec)

Upstream: <https://docs.flap.sh/en/flap/v2/developers/flap-apps>
UI code: [`apps/vault-component-template`](../apps/vault-component-template) (upstream branch `feat/mini-app-v2`,
mirrored here as `upstream/vault-component-template/feat/mini-app-v2`).

> Draft: scope is reviewed case by case and details may change.

A **Flap App** is a UI + backend hosted by Flap at `flap.sh/apps/{slug}`. It needs no token, Vault or factory
and can be backed by **any** smart contract – provided the contract passes an audit by one of Flap's partner
security firms.

## Roadmap

| Item | Status |
|---|---|
| Vaults + Vault UI | Live |
| Flap App v2 developer preview | Preview |
| Flap Shared Indexer (FSI) | Beta – BNB Testnet → BNB Mainnet → Robinhood Chain |
| Flap Apps launch and catalogue | Coming |
| More shared infrastructure | Ongoing |

## Architecture

- The UI reads, simulates and writes to the contract through the **Flap SDK**.
- The contract emits [FSI](infrastructure/shared-indexer.md) events; the UI queries FSI for leaderboards, feeds and activity.
- The contract can use shared services: [Trigger Service](infrastructure/trigger-service.md), [AI Oracle](infrastructure/ai-oracle.md),
  [X General Verifier](infrastructure/x-verifier.md), [FlapVaultEx](infrastructure/vault-ex.md), [Video Generator](infrastructure/video-generator.md).
- All business state and fund-moving rules live **on-chain**; FSI is a display cache, never a settlement source.

## UI layer

- Built from `flap-vault-component-template`, branch `feat/mini-app-v2`, in standalone "Flap App v2" mode.
- Source under `src/vaults/{slug}/`: `Component.tsx`, `manifest.json`, `VaultABI.ts`, `i18n.json`.
- Apps are controlled React components, not free-form sites: no direct wallet provider, no undeclared endpoints, no hidden transaction targets.

### Manifest (v2, standalone)

`schemaVersion: 2`, `mode: "mini-app"`, `appModel: "standalone"`, immutable `slug`, stable `artifactId`, `name`,
`displayTitle` (en/zh), `match.bindings: []`, `i18n`. No token, factory or Vault bindings.

### Wallet permissions

Apps declare `walletChains` and `walletContracts` (contracts + function signatures they may call). Native value and ERC-20
approvals are capped; dynamic per-token targets are resolved on-chain; the host rejects anything outside the declared policy.

### SDK

`useFlapSdk({ chainId })` – reads, simulations, writes, receipts. The wallet is owned by the host and already connected; apps never
implement wallet connection.

## Workflow

```bash
cd apps/vault-component-template
yarn app:scaffold
yarn app:check
yarn app:e2e
yarn app:package
yarn app:verify-package
```

Submit the generated ZIP to the Flap App Workbench with slug, display titles, feature summary, endpoint declarations and
upgrade-authority notes. No on-chain registration is needed for the UI. Test on BNB Testnet or Robinhood Testnet via <https://testnet.flap.sh>.

> Packaging commands verify that they run from the official `flap-sh/flap-vault-component-template` checkout. See the
> [monorepo README](../README.md#-repository) ("Packaging a vault UI or Flap App") for how to package from this repository.

## Vault vs Flap App

| | Vault | Flap App |
|---|---|---|
| Needs a token | Yes | No |
| Contract | Must follow the Vault spec | Any contract |
| Audit | For the low-risk badge | Always required |
| Hosting | Token's Vault panel, bound to factory/vault/token | `flap.sh/apps/{slug}`, stable artifact id, no bindings |

A project can ship both; they are reviewed separately but may share contracts and UI code.
The token-bound Flap App mode (bound to an `8888` token) is deprecated for new development.

## Open questions (upstream)

- No hard boundary yet on what an app may do.
- Whether Flap App contracts follow the beacon + Guardian upgrade model of verified Vaults.
- Audit process and cost for non-Vault contracts.
- Whether audited Flap App contracts get FSI's `trusted` flag (today: only Vaults registered on VaultPortal).
- FSI `data` may move from `string` to `bytes`, changing A/B/L signatures – to be settled before signatures freeze.
- Historical (time-travel) A/B queries and default quota sizing.
- Planned WebSocket push of unconfirmed values for a "confirming" UI state (fund logic must still read chain state).
