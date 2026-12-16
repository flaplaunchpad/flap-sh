# Bonding curve: build an indexer

Upstream: <https://docs.flap.sh/en/flap/v2/developers/bonding-curve/build-an-indexer>

Two contracts emit everything you need (proxy addresses per chain in [contract-addresses.md](../contract-addresses.md)):

- **Portal** – token creation, curve trades, DEX migration, Agent ID gate.
- **VaultPortal** – tax-token vaults, vault factories and risk levels.

A vault launch emits events from **both** contracts in the same transaction.

## Events

### Portal · creation

Index `TokenCreated`, then enrich it with same-transaction events for the same `token`.
Apply the default when an optional event is absent.

| Event | Req. | Default when absent |
|---|---|---|
| `TokenCreated(uint256 ts, address creator, uint256 nonce, address token, string name, string symbol, string meta)` | ✔ | – (`meta` = metadata CID, `nonce` unique per Portal) |
| `TokenCurveSetV2(address token, uint256 r, uint256 h, uint256 k)` | | Use `TokenCurveSet`. Emitted for every launch since v4.7.0 |
| `TokenCurveSet(address token, address curve, uint256 curveParameter)` | | First `CurveType` (legacy, `curveParameter = 16 ether`) |
| `TokenDexSupplyThreshSet(address token, uint256 dexSupplyThresh)` | | First `DexThreshType` (6.67e8 ether) |
| `TokenQuoteSet(address token, address quoteToken)` | | Native (`address(0)`) |
| `TokenMigratorSet(address token, uint8 migratorType)` | | `V3_MIGRATOR` (0) |
| `TokenDexPreferenceSet(address token, uint8 dexId, uint8 lpFeeProfile)` | | `DEX0`, `STANDARD` |
| `TokenVersionSet(address token, uint8 version)` | | Legacy version |
| `FlapTokenTaxSet(address token, uint256 tax)` | | `0` (non-tax); for V3 it is `max(buy, sell)` |
| `FlapTokenAsymmetricTaxSet(address token, uint256 buyTax, uint256 sellTax)` | | Both = `FlapTokenTaxSet.tax` |
| `TokenExtensionEnabled(address token, bytes32 extensionID, address extensionAddress, uint8 version)` | | No extension (event carries no payload) |
| `FlapTokenStaged(uint256 ts, address creator, address token)` | | Not staged (staged = two-step launch, address fixed but not yet created) |

### Portal · trading and progress

| Event | Req. | Notes |
|---|---|---|
| `TokenBought(uint256 ts, address token, address buyer, uint256 amount, uint256 eth, uint256 fee, uint256 postPrice)` | ✔ | Curve buy |
| `TokenSold(uint256 ts, address token, address seller, uint256 amount, uint256 eth, uint256 fee, uint256 postPrice)` | ✔ | Curve sell |
| `FlapTokenCirculatingSupplyChanged(address token, uint256 newSupply)` | | Fallback: `circulatingSupply` from `getTokenV8Safe` |
| `FlapTokenProgressChanged(address token, uint256 newProgress)` | | `1e18` = 100%. Fallback: `progress` |

### Portal · Agent ID gate and buy cap

| Event | Req. | Notes |
|---|---|---|
| `FlapNFTGated(address token, address nft)` | gated tokens | Once, at launch |
| `FlapTokenMaxBuyPerOriginSet(address indexed token, uint16 bps, uint256 maxBuyAmount)` | | Only when `bps > 0`; gated launches use 200 |
| `FlapBuyQuotaUpdated(address indexed token, address indexed origin, uint256 bought, uint256 remaining)` | | After every curve buy of a capped token (not sells/transfers) |
| `FlapNFTGateUpdated(address token, address oldNft, address newNft)` | | Admin removal; `newNft` always `address(0)` |
| `FlapNFTWhitelistUpdated(address nft, bool allowed)` | | Collections usable for new launches |

### Portal · migration

| Event | Req. | Notes |
|---|---|---|
| `LaunchedToDEX(address token, address pool, uint256 amount, uint256 eth)` | ✔ | V2/V3: `pool` is the pool. CL migrators: Uniswap V4 `PoolManager` or PancakeSwap Infinity vault |
| `FlapTokenCLPoolCreated(address token, bytes32 poolId, uint160 sqrtPriceX96)` | CL | Real pool id and initial price |

### VaultPortal

| Event | Req. | Notes |
|---|---|---|
| `FlapTaxVaultTokenCreated(address indexed token, address indexed vault, address indexed vaultFactory)` | to show vaults | Once per vault launch (`newTaxTokenWithVault`, `newTokenV6WithVault`, `newTokenV7WithVault`) |
| `FlapTaxVaultFactoryRegistered(address factory, bool enabled, bool official, uint8 riskLevel)` | | Full factory config – overwrite on every emission. Absent → `UNVERIFIED` |
| `AuditReportSubmitted(address indexed taxToken, address indexed auditor, uint8 riskLevel, string ipfsCid)` | | Token-level risk after audit. Absent → inherits factory level |

`FactoryAuditReportSubmitted` records a report only – don't derive the effective factory risk from it.

**Risk inheritance:** keep `token → vaultFactory` and `factory → riskLevel` maps; `AuditReportSubmitted` overrides per token.

## Reads

**Portal**

| Function | Notes |
|---|---|
| `getTokenV8Safe(address) → TokenStateV8Safe` | Full state, enums as `uint8`. BNB Chain + testnet only |
| `getTokenV7(address)` | Other chains: same fields, single `taxRate`, Solidity enums |
| `getTokenV2` … `getTokenV6` | Legacy |
| `nftGate(address token) → address` | `0` = not gated |
| `maxBuyPerOrigin(address token) → (uint16 bps, uint256 maxBuyAmount)` | |
| `buyQuotaOf(address token, address origin) → (uint256 bought, uint256 remaining)` | `remaining == type(uint256).max` = no cap |
| `nftWhitelisted(address nft) → bool` | |
| `quoteExactInput(...)` | Enforces the cap, not the NFT check; call with `from = user` |

Gate-related reads revert on Portals older than v5.27.0 – use try/catch.

**TaxTokenHelper**: `getTaxTokenInfoV2(address) → TaxTokenInfoV2`, `getDividendInfo(address taxToken, address user) → (claimed, pending)`.
For Tax Token V1 only `marketBps` (always 10000), tax rate, `vaultInfo.addr`, `quoteToken` and `totalQuoteSentToMarketing` are populated.

**VaultPortal**: `tryGetVault(address) → (bool found, VaultInfo)` (never reverts, batch-safe);
`vaultFactories(address) → (bool enabled, bool official, uint8 riskLevel, bytes29 reserved)`.

**Token**: `metaURI()` → metadata CID.

## Structs

```solidity
struct TokenStateV8Safe {
    uint8   status;                // TokenStatus
    uint256 reserve;
    uint256 circulatingSupply;
    uint256 price;                 // quote per token, 18 decimals
    uint8   tokenVersion;          // TokenVersion
    uint256 r;
    uint256 h;
    uint256 k;
    uint256 dexSupplyThresh;
    address quoteTokenAddress;     // 0 = native
    bool    nativeToQuoteSwapEnabled;
    bytes32 extensionID;           // 0 = none
    uint256 buyTaxRate;            // bps
    uint256 sellTaxRate;           // bps
    address pool;                  // 0 before migration
    uint256 progress;              // 1e18 = 100%
    uint8   lpFeeProfile;          // V3LPFeeProfile
    uint8   dexId;                 // DEXId
}

struct MarketingWalletInfo { address addr; address factory; uint8 riskLevel; bool isOfficialVault; bool isVault; bool isAIConsumer; }

struct TaxTokenInfoV2 {
    uint16 marketBps; uint16 deflationBps; uint16 lpBps; uint16 dividendBps;
    uint16 buyTaxRate; uint16 sellTaxRate;               // bps
    uint256 burntTokenAmount;
    uint256 totalQuoteSentToDividend;
    uint256 totalQuoteAddedToLiquidity;
    uint256 totalTokenAddedToLiquidity;
    uint256 totalQuoteSentToMarketing;
    address dividendToken;                               // 0 = native
    address quoteToken;
    uint256 minimumShareBalance;
    MarketingWalletInfo vaultInfo;
}

struct VaultInfo { address vault; address vaultFactory; string description; bool isOfficial; uint8 riskLevel; }
// description is display-only, not a stable format

struct Extension { bytes32 extensionId; bytes extensionData; }

struct QuoteCurveAuthV2 {
    uint256 price;      // USD reference, 18 decimals
    uint256 deadline;   // unix seconds
    bytes   signature;  // EIP-712, by a Flap curve-auth signer
}
```

## Enums

**TokenStatus**: `0` Invalid · `1` Tradable · `4` DEX · `5` Staged (`2`, `3` obsolete).

| Token version | Name |
|---|---|
| 0, 1 | `TOKEN_LEGACY_MINT_NO_PERMIT` |
| 2 | `TOKEN_V2_PERMIT` |
| 3 | `TOKEN_GOPLUS` (unused) |
| 4 | `TOKEN_TAXED` (V1, legacy) |
| 5 | `TOKEN_TAXED_V2` (legacy) |
| 6 | `TOKEN_TAXED_V3` (asymmetric buy/sell) |
| 7 | `TOKEN_V3_PERMIT` (non-tax; Uniswap V4 / PancakeSwap Infinity CL) |

**Migrator**: `0` V3_MIGRATOR · `1` V2_MIGRATOR · `2` V4_UNI_MIGRATOR · `3` PCS_INFINITY_CL_MIGRATOR (BNB only; `dexId` unused for 2/3).

**Risk level**: `0` UNVERIFIED · `1` LOW_RISK · `2` LOW_MEDIUM_RISK · `3` MEDIUM_RISK · `4` HIGH_RISK.

| Chain | DEX0 | DEX1 | DEX2 |
|---|---|---|---|
| BNB Chain | PancakeSwap | – | – |
| Robinhood Chain | Uniswap | PancakeSwap | – |
| X Layer | PotatoSwap | – | – |
| Monad | Uniswap | PancakeSwap | Monday |

Never hard-code `dexId` across chains. Tax tokens always migrate to a V2 pool.

## Extension encoding

| Extension | ID | Payload |
|---|---|---|
| Extension array | `keccak256("flap.extensions.v1")` = `0xc87a159bf445e83477134d6374216c321695c2f3e23ee3351c8d3df6ec740253` | `abi.encode(Extension[])` |
| Agent ID gate | `keccak256("flap.extension.nft_gated.v1")` = `0x9c312f81d9a1b68ba5472ca93c5447d57f897fbf4a8c468b315a67fe8016d1ab` | `abi.encode(address nft)` |
| Signed curve price | `keccak256("flap.curve.auth.v2")` = `0x0f1f338177d85790dd81a6e795b59ae3a205cb498e034240ce2261bf753f13a4` | `abi.encode(QuoteCurveAuthV2)` |
| Signed curve price v1 (retired) | `keccak256("flap.curve.auth.v1")` = `0x3526f6a0e790306d64c896eeda5ec66052ea17889e20632ff0cf512923153dad` | `abi.encode(uint8 curveType, uint256 price, uint256 deadline, bytes signature)` |

- **Array form (recommended)**: `extensionID` = array ID; for each wanted extension the first matching entry wins.
- **Single form (legacy)**: `extensionID` is the extension's own ID and `extensionData` its payload. One extension per launch.
- `bytes32(0)` = no extension.

`TokenExtensionEnabled` carries only the ID: decode the launch transaction input for payloads.
For the Agent ID gate, index `FlapNFTGated` or call `nftGate`. A decoding helper:

```ts
import { decodeAbiParameters, keccak256, toHex, type Hex } from "viem";

const EXTENSION_ARRAY_ID = keccak256(toHex("flap.extensions.v1"));
const EXTENSION_TUPLE = [{ type: "tuple[]", components: [
  { name: "extensionId", type: "bytes32" },
  { name: "extensionData", type: "bytes" },
]}] as const;

/** Returns the payload of `wanted` from a launch's (extensionID, extensionData), or null. */
export function extractExtension(extensionID: Hex, extensionData: Hex, wanted: Hex): Hex | null {
  if (extensionID === EXTENSION_ARRAY_ID) {
    const [entries] = decodeAbiParameters(EXTENSION_TUPLE, extensionData);
    return entries.find((e) => e.extensionId === wanted)?.extensionData ?? null;
  }
  return extensionID === wanted ? extensionData : null;
}
```

## Metadata

JSON fields: `description`, `image` (a CID), `website`, `twitter`, `telegram`, `creator`.
Fetch through `https://flap.mypinata.cloud/ipfs/<CID>` (see [IPFS gateway](../infrastructure/ipfs-gateway.md)).

## After migration

When `status == 4`, `pool` from `getTokenV8Safe` is the V2/V3 pool; for CL migrators use `poolId` from `FlapTokenCLPoolCreated`.

## Suggested pipeline

1. Listen to `TokenCreated` (Portal) and `FlapTaxVaultTokenCreated` (VaultPortal).
2. Gather same-transaction creation events, filling defaults.
3. Store token record, metadata CID, and `vault`/`vaultFactory` if present.
4. Track `TokenBought` / `TokenSold`, then `LaunchedToDEX` and `FlapTokenCLPoolCreated`.
5. Maintain risk levels from `FlapTaxVaultFactoryRegistered` and `AuditReportSubmitted`.
6. Mark gated tokens on `FlapNFTGated`, unmark on `FlapNFTGateUpdated`.
