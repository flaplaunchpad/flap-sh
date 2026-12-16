# Bonding curve: launch tokens

Upstream: <https://docs.flap.sh/en/flap/v2/developers/bonding-curve/launch-tokens>
Agent-driven launch: [`skills/launch-bnb-token-on-flap`](../../skills/launch-bnb-token-on-flap/SKILL.md).

## 1. Upload metadata

Upload image + metadata in one multipart call to `https://funcs.flap.sh/api/upload` (GraphQL `create`
mutation, details in [IPFS gateway](../infrastructure/ipfs-gateway.md)). The returned CID goes into
the launch's `meta` field. Metadata holds description, website, twitter, telegram, creator – name and
symbol are launch parameters. Upload through Flap: the Flap indexer and many terminals only read files
pinned on the Flap gateway.

## 2. Find a vanity salt

The Portal deploys tokens with CREATE2 (EIP-1167 minimal proxies), so `salt` fixes the address.

| Token | Version | Required suffix (BNB Chain) | Implementation used in the prediction |
|---|---|---|---|
| Tax | `TOKEN_TAXED_V3` (6) | `7777` | Tax Token V3 impl |
| Non-tax | `TOKEN_V3_PERMIT` (7) | `8888` | Standard Token V3 impl |

- Other chains may differ (e.g. `1111` for tax tokens on Monad) – see the notes column in [contract-addresses.md](../contract-addresses.md).
- The deployer in the prediction is always the **Portal**, even when launching through VaultPortal.
- Expect tens of thousands of attempts on average.
- A wrong implementation or deployer → `VanityAddressRequirementNotMet(address)`.

### Optional: lock the salt

`Portal.lockSalt(bytes32 salt, TokenVersion tokenVersion)` (payable). `tokenVersion` must be 6 or 7 and
`msg.value == SALT_LOCK_FEE()` (0.01 BNB on BNB Chain). Only the locker can then launch with that salt;
others get `FlapSaltLockedByAnotherUser`. Lock on the Portal even when launching through VaultPortal
(it passes the caller through).

## 3. Choose the entry point

All are payable. With a native quote, `msg.value = quoteAmt` (0 for no initial buy).

| Token | Without vault | With vault |
|---|---|---|
| Tax (6) | `Portal.newTokenV6` | `VaultPortal.newTokenV6WithVault` |
| Non-tax (7) | `Portal.newTokenV7` | `VaultPortal.newTokenV7WithVault` |

Older entry points (`newTokenV2`…`newTokenV5`, `newTaxTokenWithVault`) and legacy versions are disabled.

### Current limits (BNB Chain, Portal v5.27.2)

- `Portal.newTokenV7`: only a single `DIVIDEND` slot at 10000 bps. `MARKETING_OR_VAULT` → `NewTokenV7RuleViolation(8)`;
  `DEFLATION` / `LP_BPS` → `UnsupportedV7TokenV3PermitFeeType`.
- `VaultPortal.newTokenV7WithVault`: only two whitelisted factories, both native-BNB only:
  `0x025549F52B03cF36f9e1a337c02d3AA7Af66ab32`, `0x6909aD1822Ece349CDDAb98E6F62EeeD9fAa2e10`.
- `VaultPortal.newTokenV6WithVault`: `mktBps > 0`, and the factory must support the quote token.

## Common parameters

| Field | Meaning |
|---|---|
| `name`, `symbol` | Token name and symbol |
| `meta` | Metadata CID |
| `dexThresh` | Migration trigger; only `1` (`FOUR_FIFTHS`, 80% sold) accepted |
| `salt` | From step 2 |
| `migratorType` | `1` (V2) for tax tokens; `3` (PancakeSwap Infinity CL) for non-tax V7 on BNB Chain |
| `quoteToken` | Quote asset; `address(0)` = native |
| `quoteAmt` | Creator's first buy |
| `permitData` | Optional EIP-2612 permit for an ERC-20 `quoteAmt`, else `0x` |
| `extensionID`, `extensionData` | Optional extensions (e.g. Agent ID gate); `bytes32(0)` / `0x` for none |
| `dexId` | Target DEX; `0` = PancakeSwap on BNB Chain |
| `buyTaxRate`, `sellTaxRate` | bps, 100–1000; 0 for non-tax |
| `taxDuration` | Seconds the tax applies |
| `antiFarmerDuration` | Seconds blocking dividend farming after launch, max 365 days |
| `commissionReceiver` | [Commission](tax-token-v3.md#commission-receiver) recipient; `0` for none; must be 0 for non-tax |

## `newTokenV6` – tax token without vault

Single struct argument, returns the token address. Field order:

`name, symbol, meta, dexThresh, salt, migratorType, quoteToken, quoteAmt, beneficiary, permitData,
extensionID, extensionData, dexId, lpFeeProfile, buyTaxRate, sellTaxRate, taxDuration,
antiFarmerDuration, mktBps, deflationBps, dividendBps, lpBps, minimumShareBalance, dividendToken,
commissionReceiver, tokenVersion`

- `mktBps + deflationBps + dividendBps + lpBps == 10000`; `mktBps` goes to `beneficiary`.
- `minimumShareBalance ≥ 10,000 tokens` when `dividendBps > 0`.
- `dividendToken`: `0`/quote token → paid in quote; `0xfEEDFEED…FEED` → paid in the token itself; any other ERC-20 with a `SwapRegistry` path.

Example: 3% buy / 5% sell for one year, 40% to the beneficiary and 60% as BNB dividends, 0.1 BNB first buy,
`migratorType = 1`, `dexThresh = 1`, `tokenVersion = 6`, `minimumShareBalance = 10_000e18`.

## `VaultPortal.newTokenV6WithVault` – tax token with vault

- Same fields as V6 **minus** `beneficiary`, **plus** `vaultFactory`, `vaultData`.
- `vaultData` layout is defined by the factory – read `vaultDataSchema()`.
- VaultPortal creates the vault then sets it as beneficiary; emits `FlapTaxVaultTokenCreated(token, vault, vaultFactory)`.
- Checks `isQuoteTokenSupported` (`UnsupportedQuoteToken`) and, on newer factories, `vaultQuoteToken()` (`VaultQuoteTokenMismatch`).
- Factories may impose launch rules, listed by `tokenCreationPolicies()`.

## `Portal.newTokenV7` – non-tax token

Fields: `name, symbol, meta, dexThresh, salt, migratorType, quoteToken, quoteAmt, permitData, extensionID,
extensionData, dexId, buyTaxRate, sellTaxRate, taxDuration, antiFarmerDuration, commissionReceiver,
tokenVersion, feeConfigs`.

`feeConfigs` is a fixed `FeeConfig[4]` replacing `beneficiary` and the four bps fields.

- `FeeType`: `NONE`, `MARKETING_OR_VAULT`, `DIVIDEND`, `DEFLATION`, `LP_BPS`.
- `FeeConfig { feeType; bps; marketingAddress /* MARKETING_OR_VAULT */; dividendToken /* DIVIDEND */; minimumShareBalance /* DIVIDEND, ≥ 10,000 tokens */ }`.
- Active slots sum to 10000, each `bps > 0`, no repeated type. For `DIVIDEND`, `dividendToken == quoteToken`.

Example: one `DIVIDEND` slot at 10000 bps paid in BNB, three `NONE` slots, `migratorType = 3`,
`dexThresh = 1`, `tokenVersion = 7`, `8888` salt.

## `VaultPortal.newTokenV7WithVault`

Same as V7 plus `vaultFactory`, `vaultData`. Exactly one `MARKETING_OR_VAULT` slot is required; its
address is a placeholder replaced by the new vault. Zero or multiple such slots → `InvalidFeeConfig()`.

## ERC-20 quote tokens

- Set `quoteToken`, send no `msg.value`, fund `quoteAmt` via allowance.
- Without vault: approve (or permit) the **Portal**.
- With vault: approve (or permit) the **VaultPortal**. It pulls `quoteAmt`, approves the Portal for that exact
  amount, sends you the bought tokens and refunds unused quote.
- Check the factory's `isQuoteTokenSupported` – most factories accept only native BNB.

## Errors

| Error | Cause |
|---|---|
| `VanityAddressRequirementNotMet(address)` | Wrong suffix for the token type |
| `FlapSaltLockedByAnotherUser(bytes32, address)` | Salt locked by someone else |
| `FeatureDisabled()` | Entry point or version not open |
| `NewTokenV7RuleViolation(uint8)` | 2 = commission on non-tax · 4 = tax on V7 · 7 = wrong migrator · 8 = marketing/vault slot on non-tax |
| `InvalidTaxDistribution()` | Tax bps ≠ 10000 |
| `MinimumShareBalanceTooLow()` | Dividend minimum < 10,000 tokens |
| `InvalidDexThresholdType(uint8)` | `dexThresh ≠ 1` |
| `UnsupportedQuoteToken(address)` | Factory rejects the quote |
| `VaultQuoteTokenMismatch(address, address)` | Vault quote ≠ launch quote |
| `PermitFailed(address, address, address)` | Allowance to VaultPortal still below `quoteAmt` after the permit |
