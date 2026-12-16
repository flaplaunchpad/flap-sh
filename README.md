<a href="https://flap.sh">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/hero-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset=".github/assets/hero-light.svg">
    <img alt="Flap: the on-chain token launch protocol. Contracts, vault and app UIs, agent skills and docs in one repository." src=".github/assets/hero-light.svg" width="100%">
  </picture>
</a>

<p align="center">
  <a href="https://github.com/flap-sh/flap/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/flap-sh/flap/actions/workflows/ci.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-5B31FF?style=flat-square&labelColor=0C0A1A"></a>
  <a href="contracts"><img alt="Solidity 0.8.26" src="https://img.shields.io/badge/solidity-0.8.26-5B31FF?style=flat-square&logo=solidity&labelColor=0C0A1A"></a>
  <a href="https://book.getfoundry.sh"><img alt="Built with Foundry" src="https://img.shields.io/badge/built%20with-Foundry-D0FF00?style=flat-square&labelColor=0C0A1A"></a>
  <a href="apps/vault-component-template"><img alt="Node 22+" src="https://img.shields.io/badge/node-%E2%89%A522-5B31FF?style=flat-square&logo=nodedotjs&logoColor=white&labelColor=0C0A1A"></a>
  <a href="https://docs.flap.sh/en/flap"><img alt="Docs" src="https://img.shields.io/badge/docs-docs.flap.sh-D0FF00?style=flat-square&labelColor=0C0A1A"></a>
  <a href="https://twitter.com/flapdotsh"><img alt="X @flapdotsh" src="https://img.shields.io/badge/@flapdotsh-000000?style=flat-square&logo=x&logoColor=white"></a>
  <a href="https://t.me/FlapOfficial"><img alt="Telegram" src="https://img.shields.io/badge/Telegram-FlapOfficial-5B31FF?style=flat-square&logo=telegram&logoColor=white&labelColor=0C0A1A"></a>
</p>

<p align="center">
  <a href="#-quick-start"><b>Quick start</b></a> ·
  <a href="#-how-flap-works"><b>How it works</b></a> ·
  <a href="#-build-on-flap"><b>Build on Flap</b></a> ·
  <a href="#-infrastructure"><b>Infrastructure</b></a> ·
  <a href="#-deployments"><b>Deployments</b></a> ·
  <a href="docs/README.md"><b>Docs</b></a>
</p>

<br>

**Flap** is an on-chain token launch protocol for EVM chains. Tokens launch either on Flap's **bonding curve**, which
migrates to a DEX once 80% of supply is sold, or straight into a **DEX pool** with the LP burned in the same transaction.
Tax tokens route their revenue into programmable **vaults** (buybacks, dividends, staking, games), and a set of
shared on-chain services (AI Oracle, Trigger Service, X Verifier, VaultEX, Shared Indexer, Token Locker) lets
those vaults do more than any single contract could.

This repository brings the full developer surface together: reference contracts, the UI template used for every vault and
Flap App, agent skills, a typed address registry and the complete developer documentation.

<table>
  <tr>
    <td width="25%" valign="top">
      <h3>Contracts</h3>
      Reference Tax Vault (FreeCoin V3), Pool Launch Launchers and vaults, with Foundry fork tests against the live Portals.<br><br>
      <a href="contracts"><code>contracts/</code></a>
    </td>
    <td width="25%" valign="top">
      <h3>Apps</h3>
      The Next.js template behind every Vault UI, Launcher page and Flap App, with scaffolding, e2e and packaging.<br><br>
      <a href="apps/vault-component-template"><code>apps/</code></a>
    </td>
    <td width="25%" valign="top">
      <h3>Agent skills</h3>
      <code>SKILL.md</code> skills that let Claude Code, Codex and other agents launch and trade Flap tokens.<br><br>
      <a href="skills"><code>skills/</code></a>
    </td>
    <td width="25%" valign="top">
      <h3>Registry &amp; docs</h3>
      Every deployed address as JSON, TypeScript and Solidity, plus all 33 pages of developer docs.<br><br>
      <a href="deployments"><code>deployments/</code></a> · <a href="docs"><code>docs/</code></a>
    </td>
  </tr>
</table>

<div align="center">

| 2 | 5 | 10 | 81 | 410 |
|:---:|:---:|:---:|:---:|:---:|
| launch protocols | mainnets | shared services | contract addresses tracked | commits of preserved history |

</div>

> [!NOTE]
> The Pool Launch Protocol is in **beta** on BNB Chain: Launcher and Vault factories must be audited and enabled by Flap
> before they can launch on mainnet. Everything in [`contracts/`](contracts) is a reference implementation; see [Security](#-security).

<br>

## ⚡ Quick start

```bash
git clone --recurse-submodules https://github.com/flap-sh/flap.git && cd flap
make bootstrap   # submodules + node dependencies
make build       # compile every Foundry project
make test        # run the Foundry test suites
make check       # address registry, docs links, UI lint and typecheck
```

<details>
<summary><b>Requirements</b></summary>
<br>

| Tool | Version | Used by |
|---|---|---|
| Git | 2.30+ | submodules, history |
| [Foundry](https://book.getfoundry.sh/getting-started/installation) | stable | `contracts/`, `examples/` |
| Node.js | 22+ (CI uses 24 for the UI) | `apps/`, `tools/`, `examples/typescript` |
| Yarn | 1.x | `apps/vault-component-template` |
| Python | 3.10+ (optional) | `tools/readme-assets` |

</details>

<details>
<summary><b>Work on a single package</b></summary>
<br>

Every package still works on its own, exactly as it did upstream.

```bash
# Bonding-curve Tax Vault reference
cd contracts/vault-example && forge test

# Pool Launch Launchers and vaults (fork tests need BSC_RPC_URL / BSC_TESTNET_RPC_URL)
cd contracts/pool-launch-example && cp .env.example .env && forge test

# Vault / Launcher / Flap App UI
cd apps/vault-component-template && yarn install --frozen-lockfile && yarn dev   # http://localhost:3000

# Agent skills: point your agent at the SKILL.md
open skills/launch-bnb-token-on-flap/SKILL.md
```

</details>

<details>
<summary><b>Fork tests and RPC endpoints</b></summary>
<br>

| Package | Variables | Without them |
|---|---|---|
| `contracts/vault-example` | `BSC_RPC_URL`, `ROBINHOOD_RPC_URL` | falls back to public RPCs (`bsc-dataseed.bnbchain.org`, `rpc.mainnet.chain.robinhood.com`) |
| `contracts/pool-launch-example` | `BSC_RPC_URL`, `BSC_TESTNET_RPC_URL` | fork tests are skipped |

Public nodes rate-limit and prune state. Use a provider key for full runs; in CI, set them as repository secrets.

</details>

<br>

## 🧭 How Flap works

```mermaid
flowchart TB
    subgraph launch["① Launch"]
        direction LR
        L["Launcher<br/><sub>presale · mint · crowdfund</sub>"] -- launchTaxTokenV2 --> PLP["Pool Launch Portal<br/><sub>beta · LP burned</sub>"]
        VP["VaultPortal<br/><sub>token + vault in one tx</sub>"] --> P["Portal<br/><sub>bonding curve → DEX at 80%</sub>"]
    end
    subgraph token["② Trade"]
        direction LR
        T["Tax Token V3<br/><sub>buy / sell tax</sub>"] --> TP["Tax processor<br/><sub>protocol fee · commission</sub>"]
    end
    subgraph value["③ Revenue"]
        direction LR
        V["Vault<br/><sub>your logic</sub>"]
        D["Dividends"]
        B["Burn"]
        LP["Liquidity"]
    end
    PLP --> T
    P --> T
    TP --> V & D & B & LP
    V -. calls .-> I["Shared services<br/><sub>Trigger · AI Oracle · VaultEX · X Verifier · FSI · Token Locker</sub>"]
```

### Bonding curve

A constant-product curve with virtual reserves, `(x + h)(y + r) = K`. Buyers trade against the curve until 80% of the
fixed 1 B supply is sold; the remaining tokens and the quote reserve then become DEX liquidity.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/bonding-curve-dark.svg">
  <img alt="Flap bonding curve on BNB Chain: FDV rises from 5.55 BNB at launch to 72.1 BNB at 80% sold, when about 16 BNB has been raised and the token migrates to PancakeSwap." src=".github/assets/bonding-curve-light.svg" width="100%">
</picture>

<details>
<summary><b>Curve parameters and fees by chain</b></summary>
<br>

| Chain | Quote | r | h | K | Curve fee |
|---|---|---|---|---|---|
| BNB Chain | BNB | 6.14 | 107,036,752 | 6,797,205,657.28 | 1% |
| BNB Chain | USD1 / lisUSD | 3,837 | 107,036,752 | 4,247,700,017,424 | 1% |
| X Layer | – | 28.25 | 108,002,126 | 31,301,060,059 | 1% |
| Monad | – | 50,000 | 107,036,752 | 55,351,837,600,000 | 1% |
| Robinhood Chain | – | read on-chain | | | 1% |

Price at token reserve `x` is `K / (x + h)²`. Parameters are immutable per token and the table can lag behind the
contracts, so read `r`, `h`, `k` from `Portal.getTokenV8Safe(token)`. Tax tokens add their tax on top of the curve fee
while on the curve ([PreBond tax](docs/bonding-curve/prebond-tax.md)). Full history: [mechanism.md](docs/bonding-curve/mechanism.md).

</details>

### Tax tokens and vaults

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/tax-flow-dark.svg">
  <img alt="Tax revenue flow: buys and sells pay tax to the tax processor, which takes the protocol fee and optional commission, then splits the rest between vault or marketing, dividends, burn and liquidity." src=".github/assets/tax-flow-light.svg" width="100%">
</picture>

<details>
<summary><b>Commission for integrators</b></summary>
<br>

A launch can name a permanent `commissionReceiver`. The rate is set by the protocol so that it targets about 0.06% of
traded volume whatever the tax:

| Effective tax (max of buy/sell) | ≤ 1% | 2% | 3% | 5% | 10% |
|---|:---:|:---:|:---:|:---:|:---:|
| Commission on post-fee revenue | 6% | 3% | 2% | 1.2% | 0.6% |

`commissionBps = tax ≤ 100 ? 600 : 10000 * 6 / tax`. See [Tax Token V3](docs/bonding-curve/tax-token-v3.md#commission-receiver).

</details>

### Pool Launch (beta)

```mermaid
sequenceDiagram
    autonumber
    actor Creator
    actor Buyers
    participant Portal as Pool Launch Portal
    participant L as Launcher
    participant DEX as V2 pool
    participant Dock as Token Dock / Vault

    Creator->>Portal: newLauncher(factory, data)
    Portal->>L: deploy via audited factory
    Buyers->>L: contribute / mint
    Note over L: raise target reached
    L->>Portal: launchTaxTokenV2(params, distribution, creatorBuy)
    Portal->>DEX: create token, seed pool, burn LP
    Portal->>Dock: reserve non-pool supply
    Portal-->>Buyers: trading live in the same block
```

A launch **graduates** when the pool's quote is worth at least `$1,500 × multiplier × totalSupply / poolToken`
(half of that is the minimum to launch at all). With 50% of supply in the pool that is $3,000.
Details: [mechanism](docs/pool-launch/mechanism.md) · [build Launchers and vaults](docs/pool-launch/build.md).

<details>
<summary><b>Token lifecycle at a glance</b></summary>
<br>

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Staged: two-step launch
    [*] --> Tradable: Portal.newTokenV6 / V7
    Staged --> Tradable
    Tradable --> DEX: 80% sold (LaunchedToDEX)
    [*] --> DEX: Pool Launch (FlapDirectLaunched)
    DEX --> [*]
```

`TokenStatus`: `0` Invalid · `1` Tradable · `4` DEX · `5` Staged · `6` Created (Pool Launch, pool not yet seeded).

</details>

<br>

## 🛠 Build on Flap

<details open>
<summary><b>Read any token's state</b> · TypeScript + viem</summary>
<br>

```ts
import { createPublicClient, http, parseAbi } from "viem";
import { bsc } from "viem/chains";
import { addresses } from "./deployments/generated/addresses";

const portalAbi = parseAbi([
  "function getTokenV8Safe(address) view returns ((uint8 status, uint256 reserve, uint256 circulatingSupply, uint256 price, uint8 tokenVersion, uint256 r, uint256 h, uint256 k, uint256 dexSupplyThresh, address quoteTokenAddress, bool nativeToQuoteSwapEnabled, bytes32 extensionID, uint256 buyTaxRate, uint256 sellTaxRate, address pool, uint256 progress, uint8 lpFeeProfile, uint8 dexId))",
]);

const token = "0x…7777"; // any Flap token
const client = createPublicClient({ chain: bsc, transport: http() });
const state = await client.readContract({
  address: addresses.bondingCurve.bsc.Portal,
  abi: portalAbi,
  functionName: "getTokenV8Safe",
  args: [token],
});
// state.progress is 1e18 = 100%; state.status 1 = on curve, 4 = migrated
```

Runnable version: [`examples/typescript/read-token.ts`](examples/typescript/read-token.ts) (`npm run read-token -- 0x…`).

</details>

<details>
<summary><b>Launch a tax token</b> · Foundry script</summary>
<br>

```solidity
IPortalTypes.NewTokenV6Params memory p;
p.name = "Example";               p.symbol = "EXMPL";
p.meta = metadataCid;             p.salt = salt;              // address must end in 7777
p.dexThresh = IPortalCommonTypes.DexThreshType.FOUR_FIFTHS;  // migrate at 80% sold
p.migratorType = IPortalTypes.MigratorType.V2_MIGRATOR;
p.buyTaxRate = 300;               p.sellTaxRate = 500;        // 3% buy, 5% sell
p.taxDuration = 365 days;         p.antiFarmerDuration = 1 days;
p.mktBps = 4_000;                 p.dividendBps = 6_000;      // 40% to you, 60% BNB dividends
p.beneficiary = msg.sender;       p.minimumShareBalance = 10_000 ether;
p.tokenVersion = IPortalTypes.TokenVersion.TOKEN_TAXED_V3;

address token = IPortal(payable(FlapAddresses.bcPortal())).newTokenV6{value: initialBuy}(p);
```

Full script with every field: [`examples/script/LaunchTaxToken.s.sol`](examples/script/LaunchTaxToken.s.sol).
Metadata upload and salt mining: [launch-tokens.md](docs/bonding-curve/launch-tokens.md).

</details>

<details>
<summary><b>Run code every day without a keeper</b> · Trigger Service</summary>
<br>

```solidity
contract DailyKeeper is ITriggerReceiver {
    IFlapTriggerService public immutable triggerService = IFlapTriggerService(FlapAddresses.infraTriggerService());
    uint256 public pendingRequest;

    function start() external { _schedule(); }

    function trigger(uint256 requestId) external {
        if (msg.sender != address(triggerService)) revert OnlyTriggerService();
        if (requestId != pendingRequest) revert UnknownRequest(requestId);
        pendingRequest = 0;
        _work();                                   // your periodic action
        _schedule();                               // and again tomorrow
    }

    function _schedule() internal {
        pendingRequest = triggerService.requestTrigger{value: triggerService.getFee()}(
            uint64(block.timestamp + 1 days)
        );
    }
}
```

Tested example: [`examples/solidity/DailyKeeper.sol`](examples/solidity/DailyKeeper.sol) · [tests](examples/test/DailyKeeper.t.sol).

</details>

<details>
<summary><b>Resolve addresses on any chain</b> · generated Solidity library</summary>
<br>

```solidity
import {FlapAddresses} from "deployments/generated/FlapAddresses.sol";

address portal  = FlapAddresses.bcPortal();          // bonding-curve Portal for block.chainid
address vaultEx = FlapAddresses.infraFlapVaultEx();  // reverts FlapAddresses__Unsupported on chains without it
address pool    = FlapAddresses.plPortal();          // Pool Launch Portal (BNB Chain, BNB Testnet)
```

Prefixes: `bc` bonding curve · `pl` Pool Launch · `infra` infrastructure · `ext` third-party.
Generated from [`deployments/addresses.json`](deployments/addresses.json) by `make addresses`.

</details>

### Guides

| I want to… | Start here | Reference code |
|---|---|---|
| Launch a token | [Bonding curve launch](docs/bonding-curve/launch-tokens.md) · [Pool Launch](docs/pool-launch/launch-tokens.md) | [`skills/launch-bnb-token-on-flap`](skills/launch-bnb-token-on-flap) |
| Build a Tax Vault | [Build a Tax Vault](docs/bonding-curve/build-vaults.md) | [`contracts/vault-example`](contracts/vault-example) |
| Build a Launcher | [Build on Pool Launch](docs/pool-launch/build.md) | [`contracts/pool-launch-example`](contracts/pool-launch-example) |
| Ship a vault UI or Flap App | [Flap Apps](docs/flap-apps.md) | [`apps/vault-component-template`](apps/vault-component-template) |
| Index Flap tokens | [Bonding curve indexer](docs/bonding-curve/indexer.md) · [Pool Launch indexer](docs/pool-launch/indexer.md) | [`deployments/`](deployments) |
| Gate a launch to AI agents | [Agent ID gate](docs/bonding-curve/agent-id-gate.md) | |
| Let an agent launch for me | [Agent skills](docs/agent-skills.md) | [`skills/`](skills) |

<br>

## 🧩 Infrastructure

Shared services any vault, Launcher or Flap App can call.

| Service | What it does | Callback gas | Docs |
|---|---|---:|---|
| **Trigger Service** | Delayed or immediate callbacks to your contract | 2,000,000 | [→](docs/infrastructure/trigger-service.md) |
| **AI Oracle** | An LLM picks one of N choices on-chain; reasoning pinned to IPFS | 1,000,000 | [→](docs/infrastructure/ai-oracle.md) |
| **Video Generator** | AI video clips per contract session, delivered on-chain | 2,000,000 | [→](docs/infrastructure/video-generator.md) |
| **VaultEX** | Swap any ERC-20 to another, routed off-chain, settled on-chain | 200,000 | [→](docs/infrastructure/vault-ex.md) |
| **X Verifier** | Prove that an X account posted a given text | – | [→](docs/infrastructure/x-verifier.md) |
| **Shared Indexer (FSI)** | Emit a template event, query it over HTTP | – | [→](docs/infrastructure/shared-indexer.md) |
| **Token Locker** | Vesting locks that keep earning dividends | – | [→](docs/infrastructure/token-locker.md) |
| **TCG** | Turn USDT revenue into Pokémon pack tickets | – | [→](docs/infrastructure/tcg.md) |
| **Gas Sponsorship** | Zero-gas-price transactions paid by your contract | – | [→](docs/infrastructure/gas-sponsorship.md) |
| **IPFS Gateway** | Token metadata upload and pinning | – | [→](docs/infrastructure/ipfs-gateway.md) |

<br>

## 🌐 Deployments

| | BNB Chain | Robinhood | Base | X Layer | Monad |
|---|:---:|:---:|:---:|:---:|:---:|
| Bonding curve Portal | ✓ | ✓ | ✓ | ✓ | ✓ |
| VaultPortal (tax vaults) | ✓ | ✓ | ✓ | ✓ | ✓ |
| Tax Token V3 | ✓ | ✓ | ✓ | ✓ | ✓ |
| Pool Launch | ✓ | | | | |
| Trigger Service | ✓ | ✓ | | | |
| X Verifier | ✓ | ✓ | | | |
| AI Oracle · Video · VaultEX · Token Locker | ✓ | | | | |

Testnets: BNB Chain Testnet (Portal, VaultPortal, Pool Launch and most services) and Robinhood Testnet.

<details>
<summary><b>Core contracts on BNB Chain</b></summary>
<br>

| Contract | Address |
|---|---|
| Portal (bonding curve) | [`0xe2cE6ab80874Fa9Fa2aAE65D277Dd6B8e65C9De0`](https://bscscan.com/address/0xe2cE6ab80874Fa9Fa2aAE65D277Dd6B8e65C9De0) |
| VaultPortal | [`0x90497450f2a706f1951b5bdda52B4E5d16f34C06`](https://bscscan.com/address/0x90497450f2a706f1951b5bdda52B4E5d16f34C06) |
| Tax Token V3 implementation | [`0x024f18294970B5c76c0691b87f138A0317156422`](https://bscscan.com/address/0x024f18294970B5c76c0691b87f138A0317156422) |
| Pool Launch Portal | [`0x000042108465206185A077Edc3F3fd2b49060000`](https://bscscan.com/address/0x000042108465206185A077Edc3F3fd2b49060000) |
| Trigger Service | [`0xcf4EE25035CF883895110f367F5BA8172416a7F9`](https://bscscan.com/address/0xcf4EE25035CF883895110f367F5BA8172416a7F9) |
| FlapAIProvider | [`0xaEe3a7Ca6fe6b53f6c32a3e8407eC5A9dF8B7E39`](https://bscscan.com/address/0xaEe3a7Ca6fe6b53f6c32a3e8407eC5A9dF8B7E39) |
| FlapVaultEx | [`0x000048Df69f3d2af22Df6DC2d3B01FB592b90000`](https://bscscan.com/address/0x000048Df69f3d2af22Df6DC2d3B01FB592b90000) |
| FlapTokenLocker | [`0x0000A8B6741441BB4Ba0DFE313a2bc7b2Cf10000`](https://bscscan.com/address/0x0000A8B6741441BB4Ba0DFE313a2bc7b2Cf10000) |

Every chain, every contract: [docs/contract-addresses.md](docs/contract-addresses.md) ·
machine-readable: [`deployments/addresses.json`](deployments/addresses.json).

</details>

> [!IMPORTANT]
> Only trust addresses from this registry or from [docs.flap.sh](https://docs.flap.sh/en/flap/v2/developers/deployed-contract-addresses).
> CI rejects any address that is not EIP-55 checksummed and any generated file that is out of date.

<br>

## 📦 Repository

<details>
<summary><b>Layout</b></summary>
<br>

```text
.
├── contracts/
│   ├── vault-example/              Tax Vault reference (FreeCoin V3), beacon proxies, fork tests
│   └── pool-launch-example/        Pool Launch interfaces, MintLauncher, CrowdLauncher, Split/StakeMine/Crowd vaults
├── apps/
│   └── vault-component-template/   Next.js template for Vault UIs, Launcher pages and Flap Apps
├── skills/                         launch-bnb-token-on-flap, trade-flap-token
├── examples/                       Compiled and tested README examples (Solidity, Foundry script, TypeScript)
├── deployments/                    addresses.json → generated TypeScript + Solidity bindings
├── docs/                           Developer documentation (bonding curve, Pool Launch, apps, infrastructure)
├── tools/                          Registry validation, code generation, docs link checker, README assets
└── scripts/                        Upstream sync
```

</details>

<details>
<summary><b>Packages and their upstream repositories</b></summary>
<br>

| Package | Upstream | Stack |
|---|---|---|
| [`contracts/vault-example`](contracts/vault-example) | [flap-sh/FlapVaultExample](https://github.com/flap-sh/FlapVaultExample) | Foundry, solc 0.8.26 |
| [`contracts/pool-launch-example`](contracts/pool-launch-example) | [flap-sh/FlapPoolLaunchVaultExample](https://github.com/flap-sh/FlapPoolLaunchVaultExample) | Foundry, solc 0.8.26 |
| [`apps/vault-component-template`](apps/vault-component-template) | [flap-sh/flap-vault-component-template](https://github.com/flap-sh/flap-vault-component-template) | Next.js, React, Yarn 1 |
| [`skills`](skills) | [flap-sh/flap-skills](https://github.com/flap-sh/flap-skills) | `SKILL.md` |

Each package was imported with its **full git history**: `git log -- contracts/vault-example` works as before, and every
upstream branch is kept as `upstream/<package>/<branch>`. To pull new upstream commits:

```bash
scripts/sync-upstream.sh            # all packages
scripts/sync-upstream.sh skills     # just one
```

The script repeats the same history rewrite used for the import, so existing commits keep their hashes and only new
commits are merged.

</details>

<details>
<summary><b>Make targets</b></summary>
<br>

| Command | Does |
|---|---|
| `make bootstrap` | init submodules, install `tools/` and UI dependencies |
| `make build` / `make test` | build / test every Foundry package |
| `make fmt` / `make fmt-check` | format / check Solidity formatting |
| `make addresses` | regenerate bindings and `docs/contract-addresses.md` |
| `make check` | registry, docs links, UI lint and typecheck |
| `make sync` | pull upstream commits into every package |

</details>

<details>
<summary><b>Packaging a vault UI or Flap App</b></summary>
<br>

Development, lint, typecheck, unit and e2e tests of `apps/vault-component-template` run inside this monorepo.
Packaging for submission (`yarn vault:package`, `yarn app:package`, `yarn build`) checks that it runs from the official
`flap-sh/flap-vault-component-template` checkout, so package from there. `scripts/sync-upstream.sh` keeps the two in step,
or extract the folder with `git subtree split --prefix apps/vault-component-template`.

</details>

<br>

## 🔐 Security

- Report vulnerabilities **privately**; see [SECURITY.md](SECURITY.md).
- Verified vaults and Launchers are beacon proxies whose only upgrade authority is the **Flap Guardian**.
- Vault and Launcher factories get the low-risk badge only after Flap's audit. Unaudited factories are shown with a warning.
- The contracts here are references. Fork-test anything you deploy against the live Portals.

## 🤝 Contributing

Pull requests are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md), run `make check`, and keep each PR to one package.

## 📄 License

[MIT](LICENSE). Solidity sources carry `SPDX-License-Identifier: MIT`; `apps/vault-component-template` ships its own
[MIT license](apps/vault-component-template/LICENSE).

<br>

<p align="center">
  <a href="https://flap.sh">flap.sh</a> ·
  <a href="https://docs.flap.sh/en/flap">docs.flap.sh</a> ·
  <a href="https://twitter.com/flapdotsh">@flapdotsh</a> ·
  <a href="https://t.me/FlapOfficial">Telegram</a> ·
  <a href="docs/media-kit.md">Media kit</a>
</p>
