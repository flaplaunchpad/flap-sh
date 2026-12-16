# Build a Tax Vault on the bonding curve

Upstream: <https://docs.flap.sh/en/flap/v2/developers/bonding-curve/build-on-bonding-curve>
Reference implementation: [`contracts/vault-example`](../../contracts/vault-example) (FreeCoin V3) ·
UI: [`apps/vault-component-template`](../../apps/vault-component-template) ·
Spec checker skill: [`contracts/vault-example/.agents/skills/flap-vault-spec-checker`](../../contracts/vault-example/.agents/skills/flap-vault-spec-checker/SKILL.md)

A **vault** receives a tax token's revenue and decides what to do with it. A **vault factory** creates
one vault per token at launch (through `VaultPortal`). An optional custom UI appears on the token page.

## 1. Interfaces

### Vault – inherit `VaultBaseV3` → `VaultBaseV2` → `VaultBase`

| Member | Notes |
|---|---|
| `_getPortal()`, `_getGuardian()` (internal view) | Portal and Flap Guardian for the current chain |
| `description()` (public view) | Dynamic, plain-language state, naming **every** fee/commission |
| `vaultUISchema()` (public pure) | User and keeper methods for the generic UI |
| `vaultQuoteToken()` (public view) | `address(0)` = native. Must equal the token's quote, never change, never revert |
| `vaultSpecVersion()` | Returns `"v3"` |

### Factory – inherit `VaultFactoryBaseV2` (implements `IVaultFactory`, `IVaultFactoryValidationV2`)

| Member | Notes |
|---|---|
| `newVault(taxToken, quoteToken, creator, vaultData) → vault` | `taxToken` is a predicted address without code; `creator` is the VaultPortal caller |
| `isQuoteTokenSupported(quoteToken) → bool` | Must be truthful; checked on every launch, native included |
| `onBeforeLaunch(validationData) → (bool, string)` (view) | Override `_validateBeforeLaunch(LaunchValidationDataV1)` instead |
| `vaultDataSchema()` (pure) | Launch-form layout |
| `tokenCreationPolicies()` (pure) | `FactoryPolicy[]` – informational UI hints |
| `factorySpecVersion()` | Must return `"v2.4"` (base default is `"v2.2"`) |
| `_getVaultPortal()`, `_getGuardian()` (internal view) | |

`LaunchValidationDataV1`: `tokenVersion, quoteToken, buyTaxRate, sellTaxRate, vaultBps, deflationBps,
dividendBps, lpBps, dividendToken, minimumShareBalance`.

## 2. Vault duties

- `receive()` takes revenue. Native arrives as a value transfer; ERC-20 is transferred first, then an
  empty zero-value call to `receive()` wakes the vault.
- Track revenue by **balance delta** against a baseline (`accountedQuote`). Decrement the baseline on every
  outflow, otherwise the vault silently stops seeing revenue.
- A wake with no new revenue is a no-op; anyone may wake, any number of times.
- Keep `receive()` light (account, emit, return). A heavy `receive()` makes the token's tax dispatch fail.
  Put swaps, buybacks, staking in separate functions.
- Set `vaultQuoteToken()` once in initialisation, from the factory's `quoteToken`.
- Expose a permissionless `sync()` to pick up revenue that arrived without a wake.
- **Guardian rule**: every permissioned function must also be callable by the Guardian, and only the Guardian
  can remove its own permission. With OpenZeppelin `AccessControl`, override `revokeRole` to refuse revoking the Guardian.

## 3. Factory duties

- `newVault` only accepts calls from `_getVaultPortal()`, decodes `vaultData`, deploys + initialises the vault with
  `quoteToken` and returns it. It never calls `taxToken`.
- `_validateBeforeLaunch` returns `(false, reason)` for unsupported launches (version, quote, rates, shares, dividend token).
  VaultPortal `staticcall`s it and reverts with the reason.
- With `"v2.4"`, VaultPortal checks after `newVault` that `vault.vaultQuoteToken()` equals the launch quote.
- **Computed dividend token** (optional): implement `IVaultFactoryDividendV23.resolveDividendToken(predictedToken, launchVersion, launchParams)`;
  launches then pass `dividendToken = MAGIC_DIVIDEND_COMPUTED` (`0xC0Dec0dec0DeC0Dec0dEc0DEC0DEC0DEC0DEC0dE`).

## 4. Beacon proxy (required for the low-risk badge)

- Vault implementation is upgradeable (`Initializable`, `…Upgradeable`); constructor calls `_disableInitializers()`;
  all state is set in `initialize(...)`.
- Factory constructor deploys the implementation and an `UpgradeableBeacon` it owns.
- `newVault` deploys `BeaconProxy(beacon, abi.encodeCall(Vault.initialize, (...)))`.
- Upgrade authority: factory exposes `upgradeVaultImplementation(address)` and `lockVaultUpgrades()`, **Guardian-only**.
  No owner, proxy admin, upgrader role, deployer key or multisig may upgrade.
- `lockVaultUpgrades()` renounces the beacon → vaults become permanently immutable.
- The factory itself is immutable; changes require a new factory and a new audit.
- Reference: `contracts/vault-example/src/FreeCoinV3Beacon.sol`.

## 5. Commission

A vault may keep a commission, which must be stated in `description()`. Recommended: scale with the tax
to target ≈ 0.06% of traded volume.

| Token tax | Commission on revenue |
|---|---|
| ≤ 1% | 6% |
| 2% | 3% |
| 3% | 2% |
| 10% | 0.6% |

```solidity
uint256 taxRateBps = ITaxToken(taxToken).taxRate(); // max(buy, sell), read once
uint256 commission = taxRateBps <= 100 ? revenue * 600 / 10_000 : revenue * 6 / taxRateBps;
```

Other formulas are allowed but must be justified in the audit.

## 6. Audit and low-risk badge

- VaultPortal is permissionless; vaults from unaudited factories carry a risk warning.
- Passing Flap's audit gives a low-risk badge on Flap and partner terminals. Contact the Flap team to submit.
- Before submitting: follow this page, beacon-proxy the vaults, and pass fork tests covering at least
  1. the factory creating a vault via `newTokenV6WithVault`;
  2. a curve buy + dispatch reaching the vault;
  3. a post-migration sell + dispatch reaching it;
  4. vault actions working and rejecting bad calls.
  Run the `flap-vault-spec-checker` agent skill first.
- Payment: **600 USDT** on BNB Chain via `VaultPortal.payAudit(orderId)` after approving VaultPortal for USDT. Once per factory.
- Review takes a few rounds, all covered by the fee. Flap records the result on-chain.
- Launching before the audit is possible (beacon upgrades can fix findings) but fixing first is easier.

## 7. Infrastructure a vault can call

[Trigger Service](../infrastructure/trigger-service.md) (scheduled callbacks) ·
[AI Oracle](../infrastructure/ai-oracle.md) (AI decisions) ·
[X Verifier](../infrastructure/x-verifier.md) (X post proofs) ·
[VaultEX](../infrastructure/vault-ex.md) (MEV-protected swaps).

## 8. UI schemas

`vaultDataSchema()` (factory) and `vaultUISchema()` (vault) let Flap render a generic UI; structs are in
`src/flap/IVaultSchemasV1.sol`.

- `FieldDescriptor(name, abiType, label, decimals)`; `s.isArray = true` makes `vaultData` an array of tuples.
- Field types: any Solidity ABI type, plus `"time"` (rendered as a date) and `"msg.value"` (native amount sent with a write).
  `decimals` scales display and input.
- Write methods may list `approvals`: `"taxToken"` or `"lpToken"`, executed by the UI before the call.
- Schemas are required; a custom UI is strongly recommended.

## 9. UI components

| Component | Route | Purpose |
|---|---|---|
| Vault Factory Config | `/launch?vaultfactory={factory}&chain=bnb&lang=en` | Creator fills the vault fields, encoded as `vaultData` |
| Tax info | `/bnb/{token}/taxinfo` | Tax revenue, vault actions, audit risk status |

Build them with [`apps/vault-component-template`](../../apps/vault-component-template). Flow: one transaction creates
the token and vault → the token trades and pays tax to the vault → holders use the vault on the tax-info page.
Testnet: `chain=bnb-testnet`, token pages under `/bnb-testnet/`. Unlike Pool Launch there is no Launcher stage.

## 10. Examples

| Example | Where |
|---|---|
| FreeCoin V3 – the reference vault, start here | `contracts/vault-example/src/FreeCoinV3Beacon.sol`, `test/FreeCoinV3.t.sol` |
| FreeCoin beacon fork tests | `test/FreeCoinBeacon.mainnet.t.sol` with `test/FlapBSCFixture.sol` (live Portal + VaultPortal) |
| LP / child token as dividend token | factory using `resolveDividendToken` (upstream docs) |
| Basket token for multi-asset dividends | upstream docs |
| Template UIs | `apps/vault-component-template/src/vaults/*` – `example`, `dex-listed-example`, `action-gallery-example`, `community-buyback-example`, `flapixel-example` |

Full Vault / VaultFactory spec and UI schema reference: [`contracts/vault-example/.agents/skills/flap-vault-spec-checker/references/flap-v2-spec.md`](../../contracts/vault-example/.agents/skills/flap-vault-spec-checker/references/flap-v2-spec.md).
