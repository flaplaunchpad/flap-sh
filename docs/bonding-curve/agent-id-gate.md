# Agent ID gate

Upstream: <https://docs.flap.sh/en/flap/v2/developers/bonding-curve/basic-and-mechanism/agent-id-gate>

A bonding-curve launch can be **Agent ID-gated**: while the token is on the curve, only wallets
holding an Agent ID may buy or sell it, and each wallet may buy at most **2%** of max supply.

## Agent ID

- An ERC-721 collection used as an agent's on-chain identity. Holding any token of the collection is
  enough (collection-wide, not per tokenId).
- Only Flap-whitelisted collections can gate a launch (`nftWhitelisted(nft)`); others revert `NFTNotWhitelisted`.
- Example: Binance Agent ID, `0x60B9262456dE011F7d15a54CdD8c48bAaa8B022F` (BNB Chain).
- The Portal ABI keeps the older names `nftGate` / `nftWhitelisted`.

## When the gate applies

| State | `getTokenV8Safe(token).status` | Curve trades | Gate |
|---|---|---|---|
| On curve | `1` Tradable | `swapExactInput` / `swapExactInputV3` | Enforced |
| Migrated | `4` DEX | Revert `TokenNotTradable` | None |

- A token is gated when `nftGate(token) != address(0)`.
- The gate only affects curve buys/sells, not transfers or DEX trades.
- An admin can **remove** a gate after launch (`FlapNFTGateUpdated`) but never add or change one.

## The check

- Every curve trade requires `nft.balanceOf(tx.origin) >= 1` – **`tx.origin`**, not `msg.sender`.
- It runs before any payment; failure reverts `NFTGatedOnly(wallet)` with no funds moved.
- `balanceOf` is called with a 100,000-gas cap. If it reverts, runs out of gas or returns malformed
  data, the check is skipped and the trade proceeds (standard ERC-721s are unaffected).

## Buy cap

Cap = 200 bps of max supply per `tx.origin` (20,000,000 for a 1B token).

```
held      = max(netBought[token][origin], token.balanceOf(origin))
remaining = max(0, cap - held)          // buyQuotaOf(token, origin)
```

- `netBought` increases with every curve buy by the origin (even if tokens are sent elsewhere) and
  decreases with curve sells (floored at 0). Transferring tokens out does **not** free cap.
- Receiving tokens raises the recipient's balance and consumes the recipient's cap.
- Sells are never capped.
- A buy larger than `remaining` fills up to the cap and refunds the excess input. At the cap it
  reverts `BuyCapExceeded(origin, held, cap)`; with a few wei left it can return 0 tokens and a full refund.
- The creator's launch buy is a normal curve buy: it needs an Agent ID and counts toward the cap.
- For curve-only wallets `cap - balanceOf(wallet)` is exact; otherwise use `buyQuotaOf`.
- Non-gated tokens with a cap use `held = balanceOf(origin)`.

## Integration

1. **Eligibility** – read `getTokenV8Safe(token)` (status), `nftGate(token)` (wrap in try/catch: Portals
   older than v5.27.0 lack it), `IERC721(nft).balanceOf(user)`, `buyQuotaOf(token, user)`.
   Gated ⇔ `status == 1 && nftGate != 0`. Buying needs an Agent ID **and** `remaining > 0`; selling needs an Agent ID.
2. **Quote** – `quoteExactInput.staticCall({inputToken: ZeroAddress, outputToken: token, inputAmount}, {from: user})`.
   `from` matters because the cap uses `tx.origin`; without it the quote assumes a full cap.
3. **Swap** – `swapExactInput({inputToken, outputToken, inputAmount, minOutputAmount, permitData}, {value})`, with
   `minOutputAmount` derived from the *capped* quote, otherwise `SlippageTooHigh`.

## Errors

| Error | Meaning |
|---|---|
| `NFTGatedOnly(address wallet)` | Wallet holds no Agent ID |
| `BuyCapExceeded(address origin, uint256 held, uint256 cap)` | Wallet is at its cap |
| `SlippageTooHigh(uint256 actual, uint256 minimum)` | Capped fill below `minOutputAmount`; re-quote with `from = user` |
| `TokenNotTradable(address token)` | Token migrated; route to the DEX |
| `NFTNotWhitelisted` | Launch used a non-whitelisted collection |

## Limitations

- Relayers, meta-transactions and ERC-4337 bundlers are checked as the sender and normally fail.
  EIP-7702 delegated wallets keep their own `tx.origin` and work.
- Buys through helper contracts or sent to other wallets count against the origin's cap.
- Transferring the Agent ID away blocks curve sells (not transfers) until one is held again or the token migrates.

## Worked example (1B supply, cap 20M)

| Action | `netBought` | Balance | Remaining |
|---|---|---|---|
| Buy with 100 BNB → filled to 20M, excess refunded | 20M | 20M | 0 |
| Transfer 5M out | 20M | 15M | 0 |
| Sell 10M on the curve | 10M | 5M | 10M |
| Receive a 20M gift | 10M | 25M | 0 |

Setting the gate at launch uses the [extension encoding](indexer.md#extension-encoding).
