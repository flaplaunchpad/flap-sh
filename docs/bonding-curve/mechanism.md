# Bonding curve: basic mechanism

Upstream: <https://docs.flap.sh/en/flap/v2/developers/bonding-curve/basic-and-mechanism>

## Constant-product curve

```
(x + h) · (y + r) = K
```

| Symbol | Meaning |
|---|---|
| `x` | Token reserve held by the curve. Starts at 10^9 (the whole supply). |
| `y` | Quote reserve (ETH, BNB, USD stablecoins…). Starts at 0. |
| `r` | Virtual quote reserve |
| `h` | Virtual token reserve |
| `K` | Square of the virtual liquidity |

`r`, `h` and `K` depend on the chain and quote token, and are **immutable per token**.
Read them once with the Portal's `getTokenV5` / `getTokenV8Safe` (fields `r`, `h`, `k`) and cache them;
do not hard-code.

## Token basics

- Max supply 1,000,000,000 tokens, 18 decimals.
- Quote tokens include the native gas token (BNB/ETH), USDT and other enabled ERC-20s.
- Conceptually, buying mints tokens against quote and selling burns tokens for quote. In practice
  the whole supply starts inside the curve contract and is transferred in and out.

## Migration

Once buyers have acquired the supply threshold (today 80% of supply, `FOUR_FIFTHS`), the remaining
tokens and the curve's quote reserve are added to a DEX pool as liquidity.

## Multiple curves

Since Portal v2.4.0 several curves can coexist, but only one is active per quote token.

## Curve parameters by chain

> The upstream table may lag behind the contracts. Always read `r`, `h`, `k` on-chain.

| Chain / period | Quote | r | h | K |
|---|---|---|---|---|
| BSC legacy, before block 42042177 | BNB | 15 | 0 | 15·10^9 |
| BSC legacy, 42042177 – 47855189 | BNB | 4 | 0 | 4·10^9 |
| BSC legacy, 47855189 – 51314696 | BNB | 2 | 0 | 2·10^9 |
| BSC, before block 61837444 | BNB | 4 | 0 | 4·10^9 |
| BSC, before block 61837444 | USD1 / lisUSD | 2500 | 0 | 2500·10^9 |
| BSC, latest | BNB | 6.14 | 107036752 | 6797205657.28 |
| BSC, latest | USD1 / lisUSD | 3837 | 107036752 | 4247700017424 |
| ToshiMart | — | 0.5 | 0 | 0.5·10^9 |
| X Layer, before block 31564005 | — | 28 | 0 | 28·10^9 |
| X Layer, before block 32470187 | — | 21.25 | 0 | 21.25·10^9 |
| X Layer, since block 32470187 | — | 28.25 | 108002126 | 31301060059 |
| Monad mainnet | — | 50000 | 107036752 | 55351837600000 |

## Price on the curve

From the invariant, the marginal price (quote per token) at token reserve `x` is

```
price = K / (x + h)^2
```

and the quote needed to buy `Δx` tokens from reserve `x` is `K/(x - Δx + h) - K/(x + h)` (before fees).
