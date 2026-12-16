# Deployments

`addresses.json` lists every Flap contract by protocol (`bondingCurve`, `poolLaunch`, `infrastructure`, `external`) and chain.
Edit only this file, then run `make addresses` to regenerate:

| File | Use |
|---|---|
| `generated/addresses.ts` | `import { addresses } from ".../deployments/generated/addresses"` → `addresses.bondingCurve.bsc.Portal` |
| `generated/FlapAddresses.sol` | `FlapAddresses.bcPortal()`, `FlapAddresses.plPortal()`, `FlapAddresses.infraTriggerService()` … resolved by `block.chainid` |
| `../docs/contract-addresses.md` | human-readable tables |

Solidity function prefixes: `bc` bonding curve, `pl` Pool Launch, `infra` infrastructure, `ext` third-party.
Chains without a known chain id (Toshimart, Muffun, Robinhood testnet) appear only in the TypeScript and Markdown outputs.

`make check-addresses` validates EIP-55 checksums and cross-checks address literals found in `contracts/**`.
