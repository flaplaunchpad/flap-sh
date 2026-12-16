# Flap TCG infrastructure

Upstream: <https://docs.flap.sh/en/flap/v2/developers/flap-infrastructures/flap-tcg-infrastructure>

Turns USDT revenue into Renaiss VRF Pokémon pack tickets (**RPack**, 18-decimal ERC-20): shared pack opening, buybacks,
72-hour NFT delivery and cross-tier ticket swaps. BNB Chain (56) only.

## Contracts

| Contract | Address | Notes |
|---|---|---|
| `VaultRegistry` | `0xB7f4398BEECE5Ec0da06497e647107D697c55c66` | authorises vaults/factories to mint RPack on a pool |
| `TicketSwapRouter` | `0x0C0Ba851B26DD63D013d4032Ee1A02197f82446a` | exact-input cross-pool swaps, 1:1 USDT face value, 0% fee |
| `RenaissGachaValidatorV2` | `0x8f10ab16bE3B40e48c867C1471e4888FA8318e15` | `isKnownPool`, `checkPull`, `checkSale` |
| `DrawProxyStub` | `0x9b407EfdF352CC0F60fD609aB93C547eA16d86Cb` | EIP-1167 clone target for per-(user, pool) DrawProxy |
| USDT (BSC-USD) | `0x55d398326f99059fF775485246999027B3197955` | 18 decimals |
| PancakeSwap V3 RPack-128/USDT | `0x49dC54797C5697171eB944a9F21c8a22E19Ba443` | fee tier 0.25% (2500) |
| Uniswap Permit2 | `0x000000000022D473030F116dDEE9F6B43aC78BA3` | |
| Renaiss `TokenVendingMachineV3` | `0xD4d18607D6111C5FA2f93a4A5B2c0e28f1563F9F` | runs `permitFund` and `buyback` |
| Renaiss Collectible Registry (ERC-721) | `0xF8646A3Ca093e97Bb404c3b25e675C0394DD5b30` | |

| Tier | Slug | Pack price | Pool | Ticket |
|---|---|---|---|---|
| 128 | `bw-x-renaiss-128` | 128 USDT | `0x6AA17dA94E00B2F950a9a7cCadF72396413701ee` | RPack-128 `0x10Abb582B0CC28D406541638D10C8c162dD8Cb8C` |
| 28 | `pandora-28` | 28 USDT | `0xE0AC388af80C142D5bF2b9864E404E9aDBb3CFe7` | RPack-28 `0xCa7E9F4D4354dFC473128cf426bFA5c53AbFA12c` |

Backend: `https://funcs.flap.sh/api/renaiss/*` – CORS `*`, no key, use `credentials: "omit"`.

## `RenaissTicketPool`

| Function | Notes |
|---|---|
| `mintForVaultUsdt(uint256 usdtAmount) → (tickets, pay)` | mints `usdtAmount * 1e18 / packPrice` tickets, pulls `pay = tickets * packPrice / 1e18` USDT; caller must be `isAuthorizedVault` |
| `openDraw() → uint64 nonce` | burns 1.0 RPack, escrows `packPrice` USDT in the DrawProxy, emits `PullOpened(user, proxy, nonce, deadline, amount, digest)` |
| `refundPull(nonce)`, `refundPulls(nonces[])` | after the deadline: invalidates the Permit2 nonce, returns USDT to the pool, re-mints 1.0 RPack |
| `approveCardSale(bytes32[] ids, uint256 amount)` | 1–10 settlement ids; approves the BuybackUserAuthorization digest |
| `claimProceeds()` | buyback USDT from DrawProxy → `msg.sender` |
| `sendHeldCard(tokenId, to)` | recover a released NFT if auto-forwarding failed |
| `redeemTickets(ticketAmount)` | only when `noStock`; pays `amount × packPrice` USDT |
| `proxyAddressOf(user)` | deterministic DrawProxy |

`swapOut` / `swapIn` require `!paused && !noStock`.

## `TicketSwapRouter`

`quoteSwapExactIn(fromPool, toPool, ticketsIn) view → (actualTicketsIn, ticketsOut, usdtMoved)` ·
`swapExactIn(fromPool, toPool, ticketsIn, minTicketsOut, to) → (actualTicketsIn, ticketsOut, usdtMoved)`.
The user approves the router on `fromPool.ticketToken()`; the router validates both pools, rounds `ticketsIn` down to a multiple of
`lcm(P_from, P_to)` wei (zero dust), then `fromPool.swapOut()` → `toPool.swapIn()`.
Example: `swapExactIn(POOL_128, POOL_28, 0.65625e18, 3e18, user)` → 3.0 RPack-28, leaving 0.14375 RPack-128.

## DrawProxy

One per (user, pool), CREATE2 EIP-1167 clone created on the first `openDraw()`; no owner or key. `isValidSignature(hash, sig)` ignores
`sig` and returns `0x1626ba7e` only if the pool set `approved[hash]`. USDT allowance to Permit2 equals the exact sum of open pulls.
Open escrow = `allowance(proxy, Permit2)`; claimable = `balanceOf(proxy) - allowance(proxy, Permit2)`. Implements `IERC721Receiver`
and forwards released NFTs to the user (150k gas cap).

## Rules

- A pack costs exactly 1.0 RPack; fractions can be minted but `openDraw` burns a whole ticket.
- `PULL_TTL` = 300 s – Renaiss must pull before it.
- ≤ 10 concurrent opens per (user, pool); expired unrefunded pulls still occupy slots.
- Buyback as share of `buybackBaseValueInUSD`: 90% within 1 h, 85% within 24 h, 50% within 72 h.
- Keep: after 72 h the slab NFT is released to the DrawProxy and forwarded to the user.
- `noStock` (set by the Guardian) stops opens and swaps; holders redeem at face value.

## Vault integration

1. A Flap registrar (`REGISTRAR_ROLE`) calls `VaultRegistry.registerVault(pool, vault)` (factories can auto-register).
2. Approve USDT to the pool → `mintForVaultUsdt` → reset approval to 0.
3. If the token has a dividend contract (`IFlapTaxTokenV3.dividendContract()`), approve it and `IFlapDividend.deposit(tickets)`.
4. Revenue in other tokens can first be swapped to USDT via [VaultEX](vault-ex.md).

## User flow

1. `openDraw()` on-chain.
2. `POST /api/renaiss/pull/stream` `{pool, user, nonce, openTxHash?}` → SSE ending in `draws_resolved` or `pull_failed`
   (or `POST /pull/request` → 202 + `requestId`, then poll `GET /pull/status`). **Both** calls are required; skipping the backend leaves an unpulled order to refund.
3. Sell back: `GET /api/renaiss/card` (quote) → `approveCardSale([settlementId], priceNow)` → `POST /api/renaiss/buyback {pool, user, buybackIds[], amount}` → `claimProceeds()`.
4. Keep: do nothing; released after 72 h.
5. Never pulled: `refundPull(nonce)` after the deadline.

Other endpoints: `GET /api/renaiss/packs/{slug}` (metadata, odds, EV, `buybackConfig`), `GET /packs/{slug}/content?limit&offset&tier=S|A|B|C`,
`GET /draw-status?pool&user&permitFundTxHash`, `GET /card?pool&user&tokenId&permitFundTxHash`, `GET /collectibles?pool&user&offset`,
`GET /wallet-cards?user`, `GET /history?pool&user&offset`. Poll status ≤ 1 req/s and honour `429 Retry-After`.
Amounts are 18-decimal wei strings; fields named `…InUsd` are USD **cents**.

Ready-made frontend: <https://flap.sh/apps/tcg-pack-opening>.
