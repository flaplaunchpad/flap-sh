# Examples

Small, compiled and tested examples used in the root README. They build against the interfaces in
[`contracts/vault-example/src/flap`](../contracts/vault-example/src/flap) and the generated address library in
[`deployments/generated`](../deployments/generated), so they never hard-code addresses.

| Example | Language | What it shows |
|---|---|---|
| [`script/LaunchTaxToken.s.sol`](script/LaunchTaxToken.s.sol) | Foundry script | Launch a Tax Token V3 on the bonding curve with `Portal.newTokenV6` |
| [`solidity/DailyKeeper.sol`](solidity/DailyKeeper.sol) | Solidity | Self-rescheduling daily job on the Flap Trigger Service ([tests](test/DailyKeeper.t.sol)) |
| [`typescript/read-token.ts`](typescript/read-token.ts) | TypeScript + viem | Read a token's curve state, tax and Agent ID gate |

```bash
# Solidity (from this folder)
forge build && forge test

# Launch (needs a metadata CID and a 7777 salt, see docs/bonding-curve/launch-tokens.md)
META_CID=bafy... SALT=0x... forge script script/LaunchTaxToken.s.sol --rpc-url $BSC_RPC_URL --broadcast --account deployer

# TypeScript
cd typescript && npm install && npm run read-token -- 0x<token>
```
