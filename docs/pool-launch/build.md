# Build on the Pool Launch Protocol

Upstream: <https://docs.flap.sh/en/flap/v2/developers/pool-launch/build-on-pool-launch>
Reference code: [`contracts/pool-launch-example`](../../contracts/pool-launch-example) – interfaces and bases under `src/flap/`.

**Status:** mainnet beta (BNB Chain). Launcher Factories and Vault Factories must be audited and enabled on the
Portal by Flap. Portal: `0x000042108465206185A077Edc3F3fd2b49060000` (BNB Chain and BNB Testnet).

Two contract types:

- **Launcher** – an on-chain launch page that raises initial liquidity its own way, then launches the token into its pool.
- **Vault** – receives a share of tax revenue and can hold tokens reserved for a mechanism.

## 1. Launcher

### Creation through the Portal

`Portal.newLauncher(launcherFactory, data)` (payable) is the **only** creation path – never call the factory directly.

1. On mainnet the Portal checks the factory is enabled (`LauncherFactoryNotEnabled`).
2. It calls `factory.newLauncher(creator = msg.sender, data)` forwarding `msg.value`; `data` is opaque to the Portal.
3. It checks the result is a contract not yet recorded, stores `launcher → factory`, reads `description()` and emits
   `FlapNewLauncherCreated(launcher, launcherFactory, creator, description)`.

`getLauncher(launcher)` returns the record; `launcherFactoryMultiplier(factory)` returns `(enabled, multiplierBps)` –
0…10000 bps (10000 = no reduction), agreed at audit, set by Flap, read live at launch.

A Launcher launches **once**: it calls `launchTaxTokenV2` from its own address; a second launch reverts
`LauncherAlreadyLaunched`. Deploy one Launcher per sale.

### Launcher Factory interface

| Function | Notes |
|---|---|
| `newLauncher(creator, data)` | payable, Portal-only |
| `factorySpecVersion()` | must return `"lf-v1"` |
| `launcherDataSchema()` | layout of `data` for the creation form |
| `upgradeVaultImplementation(impl)` | Guardian-only; upgrades all Launchers of the factory (beacon proxies) |

Factories **must** inherit `LauncherFactoryBase` (Flap only enables those). The base makes `newLauncher` Portal-only,
returns `"lf-v1"` and asks you to implement:

- `_newLauncher(creator, data)` – decode `data`, deploy the Launcher (beacon proxy recommended), initialise it with the
  Portal address, creator and config, return it. `msg.value` is available.
- `launcherDataSchema()` – must match the decoding in `_newLauncher`.
- `upgradeVaultImplementation(impl)` – `onlyGuardian`, forwards to your `UpgradeableBeacon`. The Guardian is the only upgrade path.

### Default creation form

Flap renders a form from `launcherDataSchema()` when the spec is `lf-v1` and no custom UI is bound.

- Non-empty `fields` ⇒ form + simulated creation before wallet confirmation.
- Empty `fields` ⇒ no inputs; only valid if the factory accepts `0x`.
- Unreadable schema ⇒ Flap shows the factory address and a link to the guide.
- Field names unique and ordered like `_newLauncher`'s decoding; `description` is the form label; `isArray` false for one
  set of inputs, true for an array of structs.

| Field type | Contract receives |
|---|---|
| `image` | `string` – CID of metadata JSON (Flap uploads the logo) |
| `metadata` | `string` – CID of metadata JSON (logo required; description, website, X, Telegram optional) |
| `select:uint16:...` | selected value as `uint16` (unique values that fit the type) |
| `amount:BNB` | `uint256` wei (`decimals` 18) |
| `time` | `uint256` unix seconds (UTC picker) |
| `string`, `address`, `bool` | matching Solidity type |

Example BNB raise: `name`, `symbol`, `meta` (metadata), `maxMintsPerWallet` (select 1/5/10), `targetRaise` (BNB),
`startsAt`, `endsAt` (time), `recipient` (address), `allowlistOnly` (bool) → decode as
`(string, string, string, uint16, uint256, uint256, uint256, address, bool)`.

A creation fee goes in `msg.value`; optionally expose `quoteCreationFee() returns (uint256)` so Flap pre-fills it.
On the BSC testnet preview, `/create/launcher?chain=…&factory=…` works before the factory is enabled.

### `LauncherBase` (optional, storage-free)

Provides `onlyHub` (Portal), `onlyGuardian`, `description()` (renders `_description()` via `LauncherHelper.toJson`) and
`_launchOnHub` (two overloads, one with explicit `value`) calling `Portal.launchTaxTokenV2`. You implement `_description()` and `_getHub()`.

### Launcher rules

- **Salt lock** (recommended): lock from the Launcher with `Portal.lockSalt{value: SALT_LOCK_FEE()}(salt, 0)`, typically in
  `initialize`, paid from forwarded value. If the *factory* locks it instead, the Launcher's launch reverts
  `FlapSaltLockedByAnotherUser`. Without a lock, the dev can enter a salt in the Launcher UI.
- **Exact value**: native quote ⇒ `msg.value == poolQuote + creatorBuyQuote`; ERC-20 quote ⇒ `msg.value == 0` and an approval to the Portal for that sum.
- **Launch once.**
- **Creator attribution**: pass `(extensionID, extensionData) = LaunchExtensionHelper.encodeCreator(creator)` with the creator
  stored at creation; otherwise the Launcher shows as creator. Only recorded Launchers may use it.
- **Guardian recovery**: `onlyGuardian` emergency functions must remain reachable if the creator loses their key.

### Launch call

```solidity
function launchTaxTokenV2(
    CreateTaxTokenParams calldata p,
    Distribution calldata distribution,
    CreatorBuyParams calldata creatorBuy
) external payable returns (address token, address pool);
```

In one transaction: create the tax token (and its vault if there is a `VAULT` slot) → seed the V2 pool with `poolToken` and
`poolQuote` → burn the LP → hand the remaining supply to `distribution` → optional creator first buy. Trading starts in that block.
The `(kind, quoteToken)` pair must be enabled (`launchQuoteConfig`), otherwise `LaunchQuotePairNotEnabled`.

#### `CreateTaxTokenParams`

| Field | Rule |
|---|---|
| `name`, `symbol`, `meta` | `meta` = metadata CID |
| `totalSupply` | 100 – 10^15 tokens (18 decimals) |
| `salt` | token address must end in `7777` |
| `quoteToken` | `address(0)` = native |
| `dexId` | `0` |
| `poolQuote`, `poolToken` | both > 0; `poolToken ≤ totalSupply` |
| `buyTaxRate`, `sellTaxRate` | bps, each ≤ 1000 |
| `taxDuration`, `antiFarmerDuration` | seconds |
| `feeConfigs` | fee slots (below) |
| `antiSniperMode` / `exemptWindow` / `exemptAddrs` | must be `0` / `0` / empty |
| `creatorBuyQuote` | `0` = no creator buy |
| `extensionID`, `extensionData` | `bytes32(0)` or the creator extension |
| `commissionReceiver` | `address(0)` = none |

Opening price = `poolQuote / poolToken`; the launch must clear the [creation floor](mechanism.md#graduation-evaluated-once-at-launch).

#### Fee slots

`FeeType`: `NONE`=0, `DEFLATION`=1, `LP_BPS`=2, `MARKETING`=3, `VAULT`=4, `DIVIDEND`=5. `FeeConfig { feeType; bps; configData; }`.
Up to 4 slots, each type at most once, active bps sum to exactly 10000.

| Type | Effect | `configData` |
|---|---|---|
| `DEFLATION` | burned | empty |
| `LP_BPS` | added to pool liquidity | empty |
| `MARKETING` | sent to a wallet | `(address marketingAddress)` |
| `VAULT` | sent to the vault created by the factory | `(address vaultFactory, bytes vaultData)` |
| `DIVIDEND` | paid to holders | `(address dividendToken, uint256 minimumShareBalance)` |

- `MARKETING` and `VAULT` are mutually exclusive.
- `dividendToken`: `address(0)` = quote token; `0xfEEDFEEDfeEDFEedFEEdFEEDFeEdfEEdFeEdFEEd` = the token itself;
  `0xC0Dec0dec0DeC0Dec0dEc0DEC0DEC0DEC0DEC0dE` = computed by the launch's vault factory (needs a `VAULT` slot); or another supported ERC-20.
- `minimumShareBalance` between 0.001% and 0.1% of `totalSupply`.

#### Distribution

`Distribution { target; strategy; amount; configData; }` with `amount == totalSupply - poolToken`.

| Target | Meaning |
|---|---|
| `NONE` = 0 | `amount` must be 0 – whole supply in the pool |
| `EXPLICIT` = 1 | named `strategy` contract |
| `VAULT` = 2 | the launch's vault (`strategy` ignored) |

More than 1 token left over ⇒ `ExcessiveRemainder`; up to 1 token of rounding dust is burned.

#### Creator first buy

`CreatorBuyParams { minOutputAmount; permitData; }` – slippage bound and optional permit.

#### Salt lock

`lockSalt(salt, kind = 0)` reserves a token address; `msg.value == SALT_LOCK_FEE()` (0.01 BNB on BNB Chain, non-refundable).
Lock once, no expiry, consumed by the launch. `getSaltLock(salt) → (locker, launchKind, isUsed)`; events `FlapSaltLocked`, `FlapSaltUsed`.

#### Launch errors

| Error | Cause |
|---|---|
| `LaunchQuotePairNotEnabled(kind, quoteToken)` | pair not enabled |
| `QuoteTokenCreationDisabled(quoteToken)` | creation with this quote is off |
| `CreationPaused()` | paused and caller not covered by an enabled factory |
| `LaunchLiquidityTooLow(quoteUsdWad, requiredUsdWad)` | below the creation floor |
| `IncorrectNativeValue(sent, required)` | wrong `msg.value` |
| `SupplyOutOfRange`, `ZeroPoolAmount`, `PoolTokenExceedsSupply`, `InvalidTaxBps` | parameter out of range |
| `InvalidFeeConfigBps()`, `DuplicateFeeSlot(feeType)`, `TooManyFeeConfigs`, `VaultAndMarketingMutuallyExclusive()` | fee-slot rule broken |
| `ExcessiveRemainder(token, amount)` | > 1 token undistributed |
| `ExplicitStrategyRequired()`, `NoLaunchVault(token)` | missing strategy / `VAULT` target without `VAULT` slot |
| `AntiSniperDisabled()` | `antiSniperMode ≠ 0` |
| `FlapSaltLockedByAnotherUser(salt, locker)` | salt locked by someone else |
| `LauncherAlreadyLaunched(launcher)` | second launch |
| `CreatorOverrideUnauthorized(caller)`, `ZeroCreatorAddress()` | creator-extension misuse |

### Launcher description (shown on Flap)

Flap and terminals list new Launchers from `description()`, read once at creation and copied into the event.

- Follow the description spec v1 – use `LauncherBase` or match its output exactly.
- Fields: `name`, `symbol`, `quoteToken`, `targetRaise` (1e18 fixed point), `poolTokenRatio` (1e18 = 100%), `titleZh`, `titleEn` (one line),
  `summaryZh`, `summaryEn` (a few sentences). Extra languages via suffix (e.g. `titleJa`), readers fall back to `En`.
- `v` is the only number; every other value is a string (decimal amounts, lowercase hex addresses).
- Only `name` and `symbol` are user input and escaped – keep quotes and backslashes out of titles and summaries.
- Read best-effort with 200,000 gas and 4,096 bytes max; a missing/reverting description still allows creation (event carries `""`).
- Display only. Not to be confused with `launcherDataSchema().description` (form help text).

## 2. Vault

### Attaching a vault

Add a `VAULT` fee slot (type 4) with a bps share and `configData = abi.encode(vaultFactory, vaultData)`. During
`launchTaxTokenV2` the Portal calls the factory's `newVault`, puts the vault in the slot and records it (`getLaunchVault(token)`).

### Vault factory – `IDirectLaunchVaultFactory`

| Function | Notes |
|---|---|
| `newVault(token, creator, launchKind, launchParams)` | Portal-only. Validates the launch and creates the vault in one call, **before the token exists**. `launchKind = 0`, `launchParams = abi.encode(CreateTaxTokenParams, Distribution)` |
| `isQuoteTokenSupported(quote)` | must agree with `newVault` |
| `factorySpecVersion()` | `"pl-v1"` |
| `vaultDataSchema()` | same structs as bonding-curve vaults |
| `tokenCreationPolicies()` | UI hints mirroring `newVault` |
| `upgradeVaultImplementation(impl)` | Guardian-only |

There is no `onBeforeLaunch`: `newVault` rejects invalid launches by reverting.

`DirectLaunchVaultFactoryBase` (recommended) provides `onlyHub`, `onlyGuardian` and:

- `_validateLaunch(token, creator, launchKind, launchParams)` – token/creator non-zero, exactly one `VAULT` slot naming this
  factory with bps > 0, quote supported; returns decoded params, distribution and `vaultData`.
- `_requireNoReserveDistribution(d)` – for vaults that don't take reserves.

In `newVault`: `onlyHub` → `_validateLaunch` → strictly validate everything the vault depends on → deploy deterministically
from `token` behind a beacon proxy and initialise. Never call `token` (no code yet).

### Vault – `IDirectLaunchVault`

- `description()` – current state and every fee, commission and party receiving revenue or reserves.
- `vaultUISchema()` – user methods and approvals (same schema as bonding-curve vaults).
- `DirectLaunchVaultBase` (recommended) provides `onlyHub`, `onlyGuardian`, `_getTokenDockRouter()`.
- Revenue arrives in the quote token (native or ERC-20) – detect by balance delta. `receive()` must stay light and non-reverting.
  Privileged functions must also accept the Guardian.

### Reserved tokens – `IStrategy`

The non-pool supply (`totalSupply - poolToken`) must be distributed in the launch transaction, otherwise it reverts.

- The recipient implements `initializeDistribution(token, amount, configData, salt)` and emits
  `FlapDistributionInitialized(token, amount)`; the Portal approves exactly `amount` beforehand.
- With `target = VAULT` the vault must: be `onlyHub`, check `token == taxToken`, accept a single call, pull exactly `amount` via
  `transferFrom` and verify the balance change, emit the event, and deposit into the Token Dock through `_getTokenDockRouter()`
  (never cache the router) so the tokens show as a labelled reserve.
- Withdrawals use `ITokenDock.withdraw(taxToken, amount, recipient)` and are never blocked.
- Reserves start in the open dock; after audit and Portal whitelisting they move to the verified dock automatically.
- If the mechanism depends on the reserve, enforce in `newVault`: target `VAULT`, exact amount, `poolToken + amount == totalSupply`.
- A Launcher can be its own strategy (`EXPLICIT`, `strategy = address(this)`), as `MintLauncher` does.
- Shared `AllocationStrategy`: `target = EXPLICIT`, `strategy = ALLOCATION_STRATEGY`, `configData = abi.encode(creator)`. Only that
  creator can hand out tokens via `batchAllocate(token, recipients, amounts)`; `remainingOf(token)` shows what's left. A `VAULT` slot
  still receives revenue but doesn't hold the reserve.

### Token Dock – `ITokenDock`

Vaults talk only to `TokenDockRouter` (from `_getTokenDockRouter()`, never cached), never to a dock directly.

| Function | Notes |
|---|---|
| `deposit(token, amount)` | `transferFrom`, credited to `msg.sender` |
| `withdraw(token, amount, to)` | never blocked |
| `balanceOf(token, owner)` | reads both docks |
| `totalReserved(token)`, `isWhitelisted(vault, token)` | |

Events: `FlapTokenDockDeposited`, `FlapTokenDockWithdrawn`.

### Vault factory errors (base helpers)

`NotHub(caller)`, `ZeroAddress()`, `MissingVaultSlot(factory)`, `DuplicateVaultSlot(factory)`, `ZeroVaultSlotBps()`,
`UnsupportedQuoteToken(quoteToken)`, `UnsupportedLaunchKind(kind)`, `UnexpectedDistributionTarget`,
`UnexpectedDistributionAmount`, `InvalidVaultData()`.

### Vault checklist

- [ ] `newVault` is `onlyHub`, rejects other launch kinds, calls `_validateLaunch`.
- [ ] `vaultData` decoded strictly – extra/missing bytes or out-of-range values revert.
- [ ] Reserve-free vaults call `_requireNoReserveDistribution`; reserve-dependent ones check the exact distribution.
- [ ] All checks before deployment; `newVault` never calls the token.
- [ ] One vault per token, deterministic, behind a beacon; Guardian-only upgrades; no other factory owner.
- [ ] `isQuoteTokenSupported`, `vaultDataSchema`, `factorySpecVersion` (`"pl-v1"`) agree with `newVault`.
- [ ] Vault initialises once (initializers disabled in the constructor) and re-checks invariants in `initialize`.
- [ ] Revenue by balance delta; `receive()` cannot revert.
- [ ] `description()` names every fee and recipient; `vaultUISchema()` lists every user method and approval.
- [ ] Reserve-taking vaults: `initializeDistribution` is `onlyHub`, single-use, verifies the received balance, deposits into the dock.

## 3. Audit

Both factory types go through Flap's audit before enablement – same process as bonding-curve vaults (submit code, review rounds
until findings are fixed). The floor multiplier is agreed during the audit. Factories are immutable: changes mean a new factory and audit.

## 4. Examples (`contracts/pool-launch-example`)

| Example | What it shows |
|---|---|
| `src/vault/StakeMineVault.sol` | Docks 80% of supply, vests 1% to the dev, mines the rest to stakers |
| `src/launcher/MintLauncher.sol` | Fixed raise, launch, contributors claim half the supply, refunds if missed; itself the `EXPLICIT` strategy |
| `src/launcher-vault/CrowdLauncher.sol` + `CrowdVault.sol` | Crowdfunded launch, contributors share tax revenue; each factory accepts only the other |
| `src/vault/SplitVault.sol` | Revenue split vault |

Each example has fork tests against the live Portal on BNB Chain and BNB Testnet (`test/`).

## 5. UI

| Component | Route | Purpose |
|---|---|---|
| Launcher Config | `/create/launcher` | Creation form for the Launcher Factory (Mini Apps usually skip it) |
| Launcher | `/launcher/{launcher}` | Pre-launch page: progress and participation |
| Tax info | `/bnb/{token}/taxinfo` | The token's vault: revenue and user actions (claims…) |
| Mini App | `/apps/{slug}/…` | Standalone app with its own routes |

Testnet token pages live under `/bnb-testnet/`.

Flow: creator uses `/create/launcher` (custom or default form) → the Launcher appears on `/board?tab=launch-pages`, built from its
description → users mint/contribute on the launch page → when the raise completes the token is created and its pool seeded in the
same transaction → token page and tax info go live.

Mini Apps create Launchers through the Portal from their own page (`/apps/{slug}/create`); each launch still has its own Launcher,
listed on the home page and at `/launcher/{address}`. The Launcher component can redirect to the matching Mini App subpage via the
SDK redirect call – it replaces the history entry (Back returns to the list) and fires at most once per visit; if unavailable, the
Launcher UI is shown.
