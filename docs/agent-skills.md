# Agent skills

Upstream: <https://docs.flap.sh/en/flap/v2/developers/agent-skills> ·
[Using Flap skills with the Binance Agentic Wallet](https://docs.flap.sh/en/flap/v2/developers/agent-skills/using-with-binance-agentic-wallet)
Code: [`skills/`](../skills)

Flap publishes skills in the common `SKILL.md` format, usable by Claude Code, Codex, OpenClaw, Hermes and any agent that
supports it. You invoke them with natural-language prompts.

| Skill | Folder | Registry |
|---|---|---|
| Launch a BNB token on Flap (v1.3.0) | [`skills/launch-bnb-token-on-flap`](../skills/launch-bnb-token-on-flap/SKILL.md) | <https://clawhub.ai/flapguy/launch-bnb-token-on-flap> |
| Trade a Flap token | [`skills/trade-flap-token`](../skills/trade-flap-token/SKILL.md) | – |

Vault-development skills ship with the vault example: `contracts/vault-example/.agents/skills/`
(`flap-vault-spec-checker`, `verify-solc`, `extract-sources`).

## Launch skill

Launches **Flap Tax Token V3** tokens on BNB Chain (standard non-tax launches are no longer supported) against any Flap-supported
BNB Chain quote token. It uploads metadata to IPFS, mines a vanity salt, encodes calldata and broadcasts.

Example prompts:

1. Tax token whose fees are gifted to an X account through the Gift Vault – 5% buy/sell tax, 0.00001 BNB initial buy.
2. Tax token routed through a custom vault factory address – 3% buy/sell, no initial buy.
3. Tax token without a vault, fees to a beneficiary – 0% buy, 3% sell, 0.05 BNB initial buy.
4. Tax token quoted in USDT – 2% buy, 5% sell, 50 USDT initial buy.

## With the Binance Agentic Wallet

Launch a token entirely from a chat, using two skills:
[binance-agentic-wallet](https://github.com/binance/binance-skills-hub/blob/main/skills/binance-web3/binance-agentic-wallet/SKILL.md)
and [launch-bnb-token-on-flap](https://github.com/flap-sh/flap-skills/blob/main/launch-bnb-token-on-flap/SKILL.md).

1. **Install the wallet skill** – ask the agent to install it from its URL; it also installs the `baw` CLI.
2. **Sign in** – the agent returns a pairing code and a link/QR valid ≈ 5 minutes. Open it in the Binance App, check the code, approve.
   Never share the code or link: completing pairing grants agent-level wallet control.
3. **Configure security in the Binance App** (Agentic Wallet management → settings, top right):
   - Developer Mode: **enabled** (needed for `contract-call` preview/execute, e.g. `Portal.newTokenV6`);
   - Abnormal Transaction Handling: **Need Confirmation** (not Auto Reject);
   - Tradable Tokens: **All tokens**.
   The CLI can only read these settings; ask the agent to verify Developer Mode.
4. **Install the launch skill** from its URL.
5. **Launch** – e.g. a token "chAIn" quoted against a BStock, no vault, 1%/1% tax, 100% of tax to dividends, no initial buy.
   BStocks seen upstream: SPCXB, SKHYB, SPYB, QQQB, NVDAB, AAPLB, TSLAB, MSFTB, GOOGLB, HOODB, BABAB, GMEB – the list changes, so the
   agent must re-fetch it from the quote-token API (`/api/launch/quote-tokens`, filter `chainId == 56`).

What the agent does: resolve the quote token's address and decimals → upload metadata to the Flap IPFS gateway → mine a CREATE2 salt
ending in `7777` → encode `Portal.newTokenV6` with `dividendToken` = the quote token (required for ERC-20 quotes with dividends) →
sanity-check with `cast call` before touching the wallet.

Two-step confirmation: `contract-call preview` (nothing signed; the agent shows the parsed result and asks) → after explicit approval,
`contract-call execute` with the preview's `requestId`, then poll the chain and report the token and `https://flap.sh/bnb/<token>`.

Notes: the simulator's gas ceiling for preview is reportedly 5,000,000 (a tax-token launch needs ≈ 2.0–2.5M). A generic
"execution reverted" from the simulator can't distinguish a real revert from a simulator limit – cross-check with a live RPC (`cast call`).
Quotes may be native BNB, stablecoins or BStocks.
