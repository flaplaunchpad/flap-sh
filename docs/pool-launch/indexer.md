# Pool Launch: build an indexer

Upstream: <https://docs.flap.sh/en/flap/v2/developers/pool-launch/build-an-indexer>

One Pool Launch **Portal** per chain – proxy `0x000042108465206185A077Edc3F3fd2b49060000` on BNB Chain and
BNB Chain Testnet. It is a different contract from the bonding-curve Portal. Event fields are not indexed
unless marked `indexed`.

## Portal events

### Launchers

```solidity
event FlapNewLauncherCreated(address launcher, address launcherFactory, address creator, string description);
event FlapLauncherFactoryMultiplierSet(address factory, uint16 multiplierBps, bool enabled);
```

- `FlapNewLauncherCreated` – required to list Launchers; fires when a Launcher is created through an enabled
  factory. No event for a token ⇒ it was launched directly. Empty `description` ⇒ none available.
- `FlapLauncherFactoryMultiplierSet` – optional; absent ⇒ `(enabled = false, multiplierBps = 10000)`.

### Token creation

```solidity
event FlapDirectLaunched(address token, uint8 kind, address creator, bytes32 schemaId, bytes data);
event FlapNewVaultCreated(address token, address vault, address vaultFactory, address creator);
event FlapDistributionExecuted(address token, uint8 target, address strategy, uint256 amount);
event FlapSaltLocked(address locker, bytes32 salt, address tokenAddress, uint8 launchKind, uint256 ts);
event FlapSaltUsed(address locker, bytes32 salt, address tokenAddress, uint8 launchKind, uint256 ts);
```

- `FlapDirectLaunched` (required) – the single launch record per token. `kind 0 = DIRECT_V2_POOL_TAX` (only kind so far).
  Decode `data` as `DirectLaunchV2Data` only when `schemaId == keccak256("DirectLaunchV2(DirectLaunchV2Data)")`; skip unknown schemas.
  `creator` is the caller, or the user a Launcher declared via the creator extension.
- `FlapNewVaultCreated` – right after `FlapDirectLaunched` when the launch has a `VAULT` fee slot; absent ⇒ no vault.
- `FlapDistributionExecuted` – `target`: 0 NONE, 1 EXPLICIT, 2 VAULT. Absent ⇒ remainder still pending.
- `FlapSaltLocked` / `FlapSaltUsed` – optional; let you show a token address before launch.

### Graduation

```solidity
event FlapTokenGraduated(address token);
```

Required. For `DIRECT_V2_POOL_TAX` it is only ever emitted inside the launch transaction; no event ⇒ the token
is **New** and will not graduate for that kind. Index by `(token, kind)` and keep listening: future kinds may graduate later.

### Other (optional)

```solidity
event FlapVaultFactoryRegistered(address factory, bool enabled, bool official, uint8 riskLevel);
event FlapAuditReportSubmitted(address indexed taxToken, address indexed auditor, uint8 riskLevel, string ipfsCid);
event FlapVaultWhitelisted(address indexed token, address indexed vault);
event FlapVaultFactoryMultiplierSet(address factory, uint16 multiplierBps, bool enabled);
event FlapLaunchQuoteConfigSet(uint8 indexed kind, address indexed quoteToken, bool enabled, uint256 quotePriceUsd);
event FlapCreationPausedSet(bool paused);
```

| Event | Meaning / default |
|---|---|
| `FlapVaultFactoryRegistered` | Full factory config; absent ⇒ `UNVERIFIED` |
| `FlapAuditReportSubmitted` | Token's own risk level; absent ⇒ factory level |
| `FlapVaultWhitelisted` | Low-risk vault's reserve eligible for the verified Token Dock; absent ⇒ open dock |
| `FlapLaunchQuoteConfigSet` | Quote enablement + USD price used for the graduation floor |
| `FlapCreationPausedSet` | Pause/resume for callers no enabled factory covers |

## Token events (emitted by each `FlapDirectTaxToken`)

```solidity
event FlapTokenBalanceChanged(address from, address to, uint256 value, uint256 fromBalance, uint256 toBalance);
event FlapTaxLiquidationError(bytes reason);
```

- `FlapTokenBalanceChanged` mirrors ERC-20 `Transfer` and adds both post-transfer balances (`address(0)` = mint/burn).
- `FlapTaxLiquidationError` – a tax swap failed; the trade itself succeeded.
- Trades happen on the token's V2 pool: index its standard `Swap` and `Sync` events.

## Reads (Pool Launch Portal)

```solidity
function getLaunchToken(address token) external view returns (LaunchTokenState memory);
function getLaunchAllocation(address token) external view returns (LaunchAllocationView memory);
function getLaunchVault(address token) external view returns (address vault, address vaultFactory);
function getLaunchVaultInfo(address token) external view returns (LaunchVaultInfo memory);
function getLauncher(address launcher) external view returns (LauncherRecord memory);
function launcherFactoryMultiplier(address factory) external view returns (bool enabled, uint16 multiplierBps);
function graduationFloorV2(GraduationFloorParams calldata) external view returns (GraduationFloorResultV2 memory);
function graduationFloorV2ForLauncher(GraduationFloorParams calldata, address launcher) external view returns (GraduationFloorResultV2 memory);
function graduationFloor(...) external view returns (...); // legacy: first four fields of GraduationFloorResultV2
function launchQuoteConfig(uint8 kind, address quoteToken) external view returns (bool enabled, uint256 quotePriceUsd);
```

- `getLaunchToken` reverts `LaunchTokenNotFound` for non-Pool-Launch tokens – usable as an *is Pool Launch?* check.
- `getLaunchVault` / `getLaunchVaultInfo` return zeros without a `VAULT` slot.
- `getLauncher` returns zero for addresses not created by `Portal.newLauncher` – use it to verify a Launcher's origin.
- The Portal doesn't record which Launcher launched a token: take it from the launch transaction (`to`).
- `graduationFloorV2ForLauncher` applies the Launcher factory's multiplier; an enabled vault factory's multiplier takes precedence.

**Token** (`FlapDirectTaxToken`, ERC-20 plus): `mainPool()`, `quoteToken()`, `buyTaxRate()`, `sellTaxRate()`,
`taxRate()` (max of the two, bps), `taxExpirationTime()`, `taxProcessor()`, `dividendContract()`, `metaURI()`,
`maxSupply()`, `launchBlock()`, `launchTime()`.

**Pool**: `getReserves()`, `token0()` on `mainPool()`; price = quote reserve / token reserve.

**Helper**: `TaxTokenHelper.getTaxTokenInfoV2(token)` also works for Pool Launch tokens (split, cumulative stats,
dividend token, vault + risk).

## Structs

```solidity
struct DirectLaunchV2Data {        // `data` of FlapDirectLaunched
    uint256 nonce;                 // global launch nonce, shared with bonding-curve launches
    uint256 ts;                    // launch block timestamp
    uint8   tokenVersion;          // TOKEN_DIRECT_TAXED (0)
    address quoteToken;            // 0 = native
    uint8   migratorType;          // always V2_MIGRATOR
    uint256 initialPriceWad;       // quote per token, 1e18 fixed point
    string  name;
    string  symbol;
    string  meta;                  // metadata CID
    address pool;                  // V2 pool
    uint256 totalSupply;           // 18 decimals
    uint8   antiSniperMode;        // always 0 in this version
    uint16  maxBuyBps;             // always 0 on this path
}

struct LaunchTokenState {
    uint8   kind;                  // 0 = DIRECT_V2_POOL_TAX
    uint8   tokenVersion;          // 0 = TOKEN_DIRECT_TAXED
    uint8   externalVenue;         // MigratorType (V2_MIGRATOR)
    uint8   dexId;
    uint8   quoteTokenType;        // native vs ERC-20
    address quoteTokenAddress;
    uint8   status;                // 6 = Created (pool not seeded), 4 = DEX
    uint256 circulatingSupply;
    uint256 pendingRemainder;      // dev-reserved tokens a distribution may still hand out
    address pool;
    uint8   poolType;              // 0 = V2
    bytes   venueData;             // empty for V2
    uint256 totalSupply;
}

struct LaunchAllocationView { uint256 totalSupply; uint256 poolToken; uint256 poolQuote; }
// opening price = poolQuote / poolToken; reserved = totalSupply - poolToken; older tokens return 0 seeds

struct LaunchVaultInfo { address vault; address vaultFactory; bool isOfficial; uint8 riskLevel; uint8 category; }

struct LauncherRecord { address launcherFactory; }

struct GraduationFloorParams {
    address quoteToken;            // 0 = native
    uint256 quotePriceUsd;         // 18-decimal USD price
    uint256 poolQuote;
    uint256 poolToken;
    uint256 totalSupply;
    address vaultFactory;          // VAULT-slot factory, 0 = none
}

struct GraduationFloorResultV2 {
    bool    meetsFloor;            // will graduate
    uint256 floorUsdWad;           // graduation floor (total USD of pool quote)
    uint256 quoteUsdWad;           // USD value of poolQuote
    uint16  multiplierBps;         // 10000 = 1x
    bool    meetsCreateFloor;      // false ⇒ launch reverts LaunchLiquidityTooLow
    uint256 createFloorUsdWad;
}
```

Shortfall = `max(0, floorUsdWad - quoteUsdWad)`; in quote units `shortfall * 1e18 / quotePriceUsd`, then scaled to
the quote token's decimals. Both floors are **total USD of the pool quote**, not per-token prices.

## Enums

| Enum | Values |
|---|---|
| LaunchKind | 0 `DIRECT_V2_POOL_TAX` |
| TokenVersion | 0 `TOKEN_DIRECT_TAXED` |
| MigratorType | `V2_MIGRATOR` |
| Status | 6 Created (pool not seeded), 4 DEX |
| PoolType | 0 V2 |
| RiskLevel | 0 UNVERIFIED, 1 LOW, 2 LOW_MEDIUM, 3 MEDIUM, 4 HIGH |
| DistributionTarget | 0 NONE, 1 EXPLICIT, 2 VAULT |
| Multiplier | 10000 = 1x |
| Launcher description version | `v` = 1 |

## Launcher description format

`description` is a JSON object; `v` is the only numeric key, all other values are strings. Amounts are 1e18 decimal
strings, addresses lowercase hex, keys camelCase. Keys: `name`, `symbol`, `quoteToken`, `targetRaise`,
`poolTokenRatio`, `titleEn`, `titleZh`, `summaryEn`, `summaryZh` (other languages: capitalised suffix, fall back to `En`).

Parsing rules: empty string ⇒ no description (creation never fails because of it); non-empty non-JSON ⇒ plain text;
ignore unknown keys and hide empty ones; parse `targetRaise` with `BigInt`; **display only** – never use it for
gating, accounting or payments.

## Suggested pipeline

1. Subscribe to `FlapNewLauncherCreated` to list Launchers.
2. On `FlapDirectLaunched`, check `schemaId`, decode `DirectLaunchV2Data`, store token, pool, quote, supply, opening price.
3. In the same transaction capture `FlapNewVaultCreated`, `FlapDistributionExecuted`, `FlapTokenGraduated` (none ⇒ "New").
4. If launched by a Launcher, the transaction `to` is the Launcher – confirm with `getLauncher(to)`; `creator` is the declared user.
5. Track `FlapTokenBalanceChanged` and the pool's swaps.
