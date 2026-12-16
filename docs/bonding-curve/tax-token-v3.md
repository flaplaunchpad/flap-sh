# Bonding Curve Tax Token V3

Upstream: <https://docs.flap.sh/en/flap/v2/developers/bonding-curve/basic-and-mechanism/bonding-curve-tax-token-v3>
Interfaces in this repo: `contracts/vault-example/src/flap/IFlapTaxTokenV3.sol`, `ITaxProcessor.sol`.

## Identity

| | |
|---|---|
| Contract | `FlapTaxTokenV3` |
| Token version enum | `TOKEN_TAXED_V3` = **6** |
| Scope | Bonding-curve launches only (Pool Launch uses `FlapDirectTaxToken`) |
| Entry points | `Portal.newTokenV6` (Portal ≥ v5.9.0), `VaultPortal.newTokenV6WithVault` |
| Non-tax counterpart | `TOKEN_V2_PERMIT` (1) / `TOKEN_V3_PERMIT` (7) |
| Deprecated | `TOKEN_TAXED` (V1), `TOKEN_TAXED_V2` – no new launches; existing tokens keep working |
| Reference impl (BSC) | `0x024f18294970B5c76c0691b87f138A0317156422` – the verified source on BscScan is authoritative |

When mining a `7777` vanity salt, always use the `TaxTokenV3Impl` address as the clone base,
whatever the distribution settings.

## Asymmetric tax

Rates are basis points (10000 = 100%).

| Read | Returns |
|---|---|
| `buyTaxRate()` / `sellTaxRate()` | `uint16`, e.g. 300 = 3% |
| `taxRate()` | `max(buyTaxRate, sellTaxRate)` (backward compatibility) |
| Portal `getTokenV8(token)` | `TokenStateV8` incl. `buyTaxRate`, `sellTaxRate`, `status`, `price`, `progress` (0…1e18) |

Launch events: `FlapTokenTaxSet(token, tax)` (the max rate) and
`FlapTokenAsymmetricTaxSet(token, buyTax, sellTax)` (prefer it when present).

## Commission receiver

A protocol-enforced, permanent fee share for a third-party integrator. It accrues on curve buys,
DEX buys and DEX sells for as long as the tax lasts.

- Enable by setting `commissionReceiver ≠ 0` in `NewTokenV6Params`. Only `TOKEN_TAXED_V3` accepts it; other
  token types revert.
- The integrator cannot choose the rate. The protocol computes it from `effective = max(buy, sell)`:

```
commissionBps = effective <= 100 ? 600 : floor(10000 * 6 / effective)
```

| Effective tax | `commissionBps` | Share of post-protocol-fee remainder |
|---|---|---|
| ≤ 1% (100 bps) | 600 | 6.0% |
| 2% | 300 | 3.0% |
| 3% | 200 | 2.0% |
| 5% | 120 | 1.2% |
| 10% | 60 | 0.6% |

This targets roughly 0.06% of traded volume regardless of the tax rate.
Read via `ITaxProcessor`: `commissionReceiver()`, `commissionBps()`, `commissionQuoteBalance()`.
`processor.dispatch()` pushes accumulated fee, commission, marketing and dividend balances to their receivers.

## Distribution parameters

| Field | Meaning |
|---|---|
| `mktBps`, `deflationBps`, `dividendBps`, `lpBps` | Split of the tax remainder; must sum to 10000 |
| `beneficiary` | Receives the marketing share (`mktBps`) |
| `minimumShareBalance` | Minimum holding to earn dividends (≥ 10,000 tokens when `dividendBps > 0`) |
| `taxDuration` | Seconds the tax applies (e.g. 365 days) |
| `antiFarmerDuration` | Seconds after launch during which dividend farming is blocked (e.g. 1 day, max 365 days) |

Other `NewTokenV6Params` fields: `name`, `symbol`, `meta`, `salt`, `dexThresh` (`FOUR_FIFTHS`),
`migratorType` (`V2_MIGRATOR`), `quoteToken` (`address(0)` = native), `quoteAmt`, `permitData`,
`extensionID`, `extensionData`, `dexId` (`DEX0`), `lpFeeProfile` (`LP_FEE_PROFILE_STANDARD`),
`dividendToken`, `commissionReceiver`, `tokenVersion`. Full field order: [launch-tokens.md](launch-tokens.md#newtokenv6--tax-token-without-vault).

## Vault launch

`IVaultPortal.newTokenV6WithVault(NewTokenV6WithVaultParams)`:

- Only `TOKEN_TAXED_V3`; anything else reverts `OnlyV3TaxTokenAllowed`.
- Same fields as V6 **minus** `beneficiary`, **plus** `vaultFactory` and `vaultData` (bytes).
- A factory that is not registered yields a vault marked `UNVERIFIED`.
- Lookup: `IVaultPortal.getVault(token)` (or `tryGetVault`).

## Dividends

A `Dividend` contract is **always** deployed, even when `dividendBps == 0`.
`IFlapTaxTokenV3(token).dividendContract() == ITaxProcessor(...).dividendAddress()`.

| Case | `dividendToken` | Holders are paid in |
|---|---|---|
| 1 | `MAGIC_DIVIDEND_SELF` = `0xfEEDFEEDfeEDFEedFEEdFEEDFeEdfEEdFeEdFEEd` | The tax token itself (resolved after creation) |
| 2 | `address(0)` (→ WBNB) or the `quoteToken` | The quote token – must match `quoteToken` |
| 3 | Any ERC-20 with a swap path | That token; quote is swapped through `SwapRegistry` on each dispatch |

- Case 3 is checked at launch: no swap path → `DividendSwapNotSupported`.
- `dividendBps > 0`: tax is routed automatically; `dividendToken` must be case 1, 2 or an eligible case 3.
- `dividendBps == 0` (tracker-only): no automatic payout, any `dividendToken` accepted, swap check skipped.
  Integrators may call `dividend.deposit(token, amount)` themselves.

`SwapRegistry`:

| Function | Returns |
|---|---|
| `isSwapSupported(quote, dividend)` | `bool` |
| `isSwapSupportedWithDetailedErrors(quote, dividend)` | `(bool, uint8, string)` |
| `getTrustStatus(token)` | `uint8`: `0x00` unknown (show a UI warning), `0x01` whitelisted, `0x02` blacklisted |
| `isBlacklisted(token)` | `bool` – blacklisted conversions are silently skipped during dispatch |

## Dynamic liquidation threshold

The token accumulates its own tokens from taxes and periodically sells them on the DEX for the
quote token once a threshold is reached. `TaxProcessor` stores a reference `liqExpectedOutputAmount`
at initialisation; after each liquidation it returns `int8 liqThresholdDirection`:

| Direction | Condition | Effect |
|---|---|---|
| `> 0` | Output below reference (weak price) | Threshold +1% |
| `< 0` | Output above reference (strong price) | Threshold −1% |
| `0` | Output matches reference | Unchanged |

Bounds: `MIN_LIQ_THRESHOLD` (hard floor) and `START_LIQ_THRESHOLD` (start value and recovery ceiling)
are immutable and shared by clones; `initialLiquidationThreshold` is per token.
Getters: `liquidationThreshold()`, `initialLiquidationThreshold()`, `MIN_LIQ_THRESHOLD()`, `START_LIQ_THRESHOLD()`.
Unlike V1 (which could only decrease and drift to its floor), V3 moves both ways.

Tax liquidation internals beyond this are documented only in the verified `FlapTaxTokenV3` source.
