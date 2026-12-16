# PreBond tax

Upstream: <https://docs.flap.sh/en/flap/v2/developers/bonding-curve/basic-and-mechanism/pre-bond-tax>

Since Portal **v5.4.0**, on BNB Chain and X Layer, tax tokens are taxed while still on the bonding
curve – not only after migration.

## After migration

Tax is charged on every trade through the token's main DEX pool and accumulates inside the token
contract. When the accumulated balance reaches the liquidation threshold, it is sold for the quote
token and distributed (see [dynamic liquidation threshold](tax-token-v3.md#dynamic-liquidation-threshold)).

## On the curve

To keep off-chain quoting simple, pre-bond tax is not a real token tax: it is added **on top of the
bonding-curve fee**.

| Token (BNB Chain) | Curve fee | Tax | Effective fee on the curve |
|---|---|---|---|
| Non-tax | 1% | – | 1% |
| 1% tax | 1% | 1% | 2% |
| 3% tax | 1% | 3% | 4% |
