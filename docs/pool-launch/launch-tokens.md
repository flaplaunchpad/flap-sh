# Pool Launch: launch tokens

Upstream: <https://docs.flap.sh/en/flap/v2/developers/pool-launch/launch-tokens>

Pool Launch is in **beta**. On BNB Chain mainnet a Pool Launch token is launched **by a Launcher** whose
factory Flap has audited and enabled ([access rules](mechanism.md#access-during-the-beta)).

To launch, build a Launcher and a Launcher Factory – see [Build Launchers and vaults](build.md) and the
working examples in [`contracts/pool-launch-example`](../../contracts/pool-launch-example)
(`MintLauncher`, `CrowdLauncher`).

Checklist for a launch call, all detailed in [build.md](build.md#launch-call):

1. `(kind = 0, quoteToken)` enabled – `launchQuoteConfig(0, quote)`.
2. Salt producing a `7777` address – optionally locked with `lockSalt(salt, 0)`.
3. Metadata CID uploaded through the [Flap IPFS gateway](../infrastructure/ipfs-gateway.md).
4. Fee slots summing to 10000 bps, distribution covering `totalSupply - poolToken`.
5. Pool quote clears the creation floor – preview with `graduationFloorV2ForLauncher`.
6. Exact `msg.value` (`poolQuote + creatorBuyQuote` for native quote).
