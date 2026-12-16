# Pool Launch: basic mechanism

Upstream: <https://docs.flap.sh/en/flap/v2/developers/pool-launch/basic-and-mechanism>

No curve: the creator chooses total supply, the share of supply put in the pool, and how the initial
liquidity is raised.

## Actors

| Actor | Role |
|---|---|
| **Launcher** | The on-chain launch page. Holds pre-token logic (presale, mint, game sale, crowdfund, allowlist) and its own state (pricing, caps, contributions, claims). When its condition is met it calls `launchTaxTokenV2` on the Portal. One Launcher launches one token, once. |
| **Launcher Factory** | Deploys one Launcher per launch. Built on `LauncherFactoryBase`. |
| **Pool Launch Portal** (Flap) | `newLauncher(factory, data)` checks the factory is enabled, deploys the Launcher, records its factory and emits `FlapNewLauncherCreated`. At launch it creates the token, seeds the pool and burns the LP. It never reads Launcher internals. |
| **Vault** (optional) | Receives a share of tax revenue and, optionally, a token reserve. |

A Launcher can expose a **description** (name/symbol, quote token, raise target, pool share, EN/CN title and
summary – display only) and can declare the sale starter as the token's **creator**.

## Launch flow

1. The Launcher raises funds until its threshold. If its deadline passes first, its own rule applies (e.g. refunds).
2. The Launcher calls `launchTaxTokenV2`: token created, raised funds + the pool's token share go into the DEX pool, LP burned.
3. Contributors claim their share; the vault (if any) runs its mechanism.

### Example: `MintLauncher`

Contributors send BNB until the target; the contribution that reaches it launches the token in the same
transaction. The whole raise is the pool's quote side and half the supply goes to the pool; the other half
stays in the Launcher and is claimed pro rata. If the deadline passes first, contributors reclaim their BNB.
Also provided: `CrowdLauncher` + `CrowdVault` (contributors share tax revenue). Base contracts: `LauncherBase`, `LauncherFactoryBase`.

## Reserves and the Token Dock

Part of the non-pool supply can be reserved and sent to a Pool Launch Vault inside the launch transaction.
The vault receives tax revenue and holds the reserve; its code defines its use (mining/staking rewards, airdrops,
vesting, releases tied to market cap…). Reserved tokens sit in Flap's shared **Token Dock**, which terminals can
label as "reserved".

## Graduation (evaluated once, at launch)

```
quoteUsd        = poolQuote × quoteUsdPrice
graduationFloor = $1,500 × multiplier × totalSupply / poolToken
creationFloor   = $750   × multiplier × totalSupply / poolToken

graduated      ⇔ quoteUsd ≥ graduationFloor
launch allowed ⇔ quoteUsd ≥ creationFloor     (otherwise LaunchLiquidityTooLow)
```

- Floors scale with `1 / poolShare`: graduation floor is $3,000 at 50% in the pool, $7,500 at 20%.
- `multiplier` = 1 (10000 bps) unless the Vault Factory or Launcher Factory was given a lower one during audit.
- Quote USD prices are set by Flap via `launchQuoteConfig`; preview with `graduationFloorV2`.
- No later migration: price rises after launch don't change the status.

**Worked example** – BNB at $600, 3 BNB in the pool, 50% of supply: `quoteUsd = $1,800`, creation floor $1,500
(allowed), graduation floor $3,000 → the token launches as **New**; 2 more BNB would have graduated it.

## Access during the beta

- `newLauncher` with a factory that isn't enabled reverts `LauncherFactoryNotEnabled`.
- On BNB Chain, token creation is paused for everyone except Launchers from an enabled factory. Disabling a factory
  stops its Launchers from launching during the pause.
- A Vault Factory used by the launch must also be audited and enabled (the Launcher doesn't need it to pass the pause).
- Process: contact Flap → audit (floor multiplier agreed here) → Flap enables the factory on the Portal → optional custom UI.
  A default creation form exists. Audited factories are reused without re-audit unless changed.
- BSC Testnet lets you try Launcher creation from the factory schema before enablement.
