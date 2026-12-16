# Protocol economics

Upstream: <https://docs.flap.sh/en/flap/v2/developers/protocol-economics>

| Fee | Rate | Applies to |
|---|---|---|
| Bonding curve rate | 1% of trade amount, on every buy and sell | Tokens still on the curve on BNB Chain, Robinhood, X Layer, Monad |
| Bonding curve rate (Morph) | 2.5% | Tokens on the curve on Morph |
| Tax token protocol rate | Up to 0.3% of trade volume, independent of the token's own tax | All tax tokens |

- The bonding curve rate stops once a token migrates to a DEX.
- The exact tax-token protocol rate is publicly verifiable in the protocol contracts.

Related: [PreBond tax](bonding-curve/prebond-tax.md) (how tax stacks on the curve fee),
[commission receiver](bonding-curve/tax-token-v3.md#commission-receiver),
[vault commission guidelines](bonding-curve/build-vaults.md#5-commission).
