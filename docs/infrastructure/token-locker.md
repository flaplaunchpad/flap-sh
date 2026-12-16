# Flap Token Locker

Upstream: <https://docs.flap.sh/en/flap/v2/developers/flap-infrastructures/flap-token-locker> ·
[Integration guide](https://docs.flap.sh/en/flap/v2/developers/flap-infrastructures/flap-token-locker/integration-guide)

Vesting locks whose locked principal **keeps earning dividends**. For a Flap tax token, the locker is a single shareholder of the
token's `Dividend` contract and splits payouts across locks by locked principal; other ERC-20s lock as principal only.

| Contract | BNB Mainnet & Testnet (CREATE2, same address) |
|---|---|
| `FlapTokenLocker` (non-upgradeable singleton) | `0x0000A8B6741441BB4Ba0DFE313a2bc7b2Cf10000` |
| `FlapTokenRegistry` (upgradeable, admission rules) | `0x0000e9f9F5e469f0EEC27F192B4DdDE04D4c0000` |

Each lock has one beneficiary who can claim released principal, collect dividends, transfer the lock or renounce it.

## Vesting

Fixed at creation. A first slice unlocks at `tgeDate`, then one slice every `cycle` seconds; nothing before `tgeDate`.

```
unlocked = locked * min(10000, tgeBps + elapsedCycles * cycleBps) / 10000
```

| `tgeBps` | `cycle` | `cycleBps` | Result |
|---|---|---|---|
| 10000 | – | – | everything at TGE (`cycle`/`cycleBps` ignored) |
| 2000 | 30 days | 1000 | 20% at TGE, +10% every 30 days, fully unlocked 240 days after TGE |
| 0 | 1 day | 100 | 1% per day for 100 days |

Partial TGE (`tgeBps < 10000`) requires `cycle > 0` and `cycleBps > 0`. No keeper: releases are computed on demand and can be claimed in one or many calls.

## Dividends

- All locks of a token share one pool that pulls from the token's `Dividend` contract and credits locks pro rata to **still-locked**
  principal (MasterChef-style accumulator). Claiming principal reduces future share; renouncing burns the rest to `0xdead`.
- The `Dividend` contract sees the locker as one holder: the token's `minimumShareBalance` applies to the locker's **total** balance.
  Above it every lock earns (even small ones); below it none do.

## Fees (snapshotted per lock, never changed afterwards)

| Fee | Current | Cap |
|---|---|---|
| Creation fee | 0 | – |
| Principal fee | 0% | 10% |
| Dividend fee | 5% | 10% |

Negotiated fees are issued off-chain as an EIP-712 `CustomFee` signed by `feeSigner`.

## Admission

| Token | Behaviour |
|---|---|
| Flap tokens of registry-open versions 5 (TaxTokenV2), 6 (TaxTokenV3), 7 (non-tax TokenV3) | principal vests, dividends collected |
| Flap tokens without a `Dividend` (e.g. `dividendBps == 0`) | principal only; `collect`/`pendingDividend` return 0 |
| Plain ERC-20s unknown to the Portal | principal only |
| Flap tokens whose version is closed in the registry | rejected – `TokenNotAllowed` |
| Transfer-hook tokens that redirect payouts (basket/vault wrappers) | never admitted |
| Rebasing tokens | unsupported |
| Vault-mode tokens (`dividendBps == 0`, rewards from the vault) | lockable, but vault rewards for the locked period accrue to the locker and are unclaimable |

Allowed dividend tokens: the token's quote (native → WBNB), the token itself, any Portal-launched token (versions 0–7), or a
registry-allowlisted token; other custom dividend tokens need Flap allowlisting.

## Trust assumptions

The locker owner can't touch principal or change existing locks – only fees for new locks. The registry owner controls admission, and
its ProxyAdmin can replace the registry implementation. Dividends depend on Flap's `Dividend` contract and its owner (the Portal), which
can exclude an address, redirect a holder's payouts or swap the dividend token before the first deposit – none of which reaches locked
principal. There is no sweep/rescue: tokens sent by mistake stay in the locker.

## Integration

```solidity
struct Schedule {
    uint64 tgeDate;   // must be in the future
    uint16 tgeBps;    // released at TGE (10000 = all)
    uint64 cycle;     // seconds between releases
    uint16 cycleBps;  // released per cycle
}
struct LockParams { address taxToken; address beneficiary; uint256 amount; Schedule schedule; }

function lock(LockParams calldata params) external payable returns (uint256 lockId);
function lockWithCustomFee(LockParams calldata params, CustomFee calldata customFee, bytes calldata signature)
    external payable returns (uint256 lockId);
```

- Approve the locker for `amount` first; `msg.value == defaultFee.creationFee` (currently 0).
- The lock records what actually arrives (fee-on-transfer tokens yield less principal). `lockId` = array index, emitted in `FlapLockCreated`.
- The first lock of a token opens its pool; the registry checks Flap-ness, version and `Dividend` (unknown tokens get a pool without dividend wiring).

| Entry point | Who | Effect |
|---|---|---|
| `claim(lockId)` | beneficiary | settles dividends then pays all releasable principal; `NothingToClaim` if none |
| `collect(lockId)` | anyone | pays pending dividends to the beneficiary; `(0, 0)` if none |
| `transferBeneficiary(lockId, to)` | beneficiary | moves the whole lock incl. unclaimed principal and dividends; not for custom-fee locks |
| `renounceBeneficiary(lockId)` | beneficiary | irreversible: settles dividends, burns remaining principal to `0xdead` |

Call `claim` before transferring or renouncing so released principal isn't lost.

Reads: `getLock(lockId) → Lock`, `unlockedAmount(lockId)` (released, claimed or not), `claimable(lockId)`, `pendingDividend(lockId)` (UI
estimate; `collect` is exact), `locksLength()`, `pools(token).dividendContract` (non-zero ⇒ earns dividends).
`Lock`: `taxToken`, `beneficiary` (0 after renounce), `locked`, `claimed`, `shares`, `rewardDebt`, `dividendBps` (snapshot), `fromCustomFee`, `schedule`.

Registry: `allowedTokenVersions(uint8) → bool`, `allowedDividendTokens(address) → bool`,
`query(address token) → (bool isAllow, address dividendContract, address dividendToken, address quoteToken)`,
`isDividendTokenAllowed(address token, address quoteToken, address dividendToken) → bool`.

### Custom fee

EIP-712 domain: name `"FlapTokenLocker"`, version `"1"`, chainId 56 or 97, `verifyingContract` = locker.
`CustomFee`: `beneficiary`, `taxToken`, `lockBeneficiary`, `amount`, `tgeDate`, `tgeBps`, `cycle`, `cycleBps`, `creationFee` (uint96),
`principalBps`, `dividendBps`, `nonce`, `deadline`. Only `beneficiary` may submit; all other fields must match `LockParams`.
Single-use, expires at `deadline`, both bps capped at 10%; rotating `feeSigner` voids unused offers; custom-fee locks can't be transferred.

### Events and errors

Events: `FlapLockCreated` (full schedule), `FlapClaimed`, `FlapDividendsSettled`, `FlapCollected`, `FlapPoked` (pool pulled dividends),
`FlapBeneficiaryTransferred`, `FlapRenounced`.

Errors: `TokenNotAllowed`, `DividendTokenNotSupported`, `PortalUnavailable` (retry), `InvalidSchedule`, `ZeroAmount`, `WrongCreationFee`,
`NotBeneficiary`, `NothingToClaim`, `CustomFeeLockNotTransferable`, and for custom fees `InvalidSignature`, `SignatureExpired`,
`SignatureUsed`, `NotFeeBeneficiary`, `Fee*Mismatch`, `FeeOverCap`.
