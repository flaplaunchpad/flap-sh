# Flap gas sponsorship

Upstream: <https://docs.flap.sh/en/flap/v2/developers/flap-infrastructures/flap-gas-sponsorship>
> Rollout pending. BNB Smart Chain mainnet only. Access is requested through Flap's official channels.

Users sign transactions with **zero gas price**; a relay submits them and the called contract pays a BNB fee during execution.

| Component | Role |
|---|---|
| `FlapGasRegistry` (on-chain, upgradeable proxy `0x0Cd41FcA6f5F86795b26F91Aa5aDE43BcEA05924`) | allowlist + fee receiver; never holds funds |
| Relay (off-chain) | checks and simulates each signed tx, then submits; cannot alter it without breaking the signature |

```solidity
interface IFlapGasRegistry {
    function isAllowed(address target) external view returns (bool);
    function feeReceiver() external view returns (address);
}
```

## Flow

1. The app sets the gas limit and computes `gasFee`, passed to the contract as an argument.
2. The wallet signs with zero gas price and sends the raw bytes to the relay.
3. The relay checks eligibility of the destination.
4. The relay simulates: it must succeed and pay `feeReceiver()` at least the required fee.
5. The relay submits and returns the hash; fee and action succeed or revert together.

## Fee

```
gasFee = gasLimit × 0.05 gwei = gasLimit × 50,000,000 wei
```

100,000 gas ⇒ ≥ 5,000,000,000,000 wei (0.000005 BNB). Based on the **signed gas limit**, not gas used. Transaction `value` must be 0.

Transaction: chain id 56; legacy/EIP-2930 `gasPrice = 0`; EIP-1559 `maxFeePerGas = maxPriorityFeePerGas = 0`. Get nonce and gas
estimate from a normal RPC. If the gas limit changes, recompute the fee, update the call and re-sign.

## Eligibility

The relay accepts a transaction to `to` if any holds:

- `registry.isAllowed(to)`
- `registry.isAllowed(poolPortal.getLauncher(to).launcherFactory)` – Pool Launch Launcher
- `registry.isAllowed(poolPortal.getFactoryForVault(to).factory)` – Pool Launch Vault
- `registry.isAllowed(vaultPortal.getFactoryForVault(to).factory)` – Bonding-curve Vault

Allowing a factory covers every Launcher/Vault it creates (each still pays the fee). A vault is linked to its factory only after its
token launches and only if the factory was registered and enabled at that time; otherwise (`found = false`) allowlist it individually.
The bonding curve has no Launchers.

## Contract rules

- Add a `gasFee` argument to each sponsored function and send it to `feeReceiver()` – read on every call, never cache.
- Use `call`, not `transfer`/`send`.
- Cap `gasFee` on-chain (the contract can't read the tx gas limit); keep signed gas limits tight; charge only authorised users.

```solidity
uint256 public constant MAX_GAS_FEE = 0.000015 ether; // example choice: 300k gas at 0.05 gwei

function _payGasFee(address payer, uint256 gasFee) internal {
    require(gasFee <= MAX_GAS_FEE, "gas fee too high");
    balanceOf[payer] -= gasFee;                       // e.g. prepaid session balance
    (bool ok, ) = IFlapGasRegistry(REGISTRY).feeReceiver().call{value: gasFee}("");
    require(ok, "fee transfer failed");
}
```

(The upstream example game exposes `start(address session) payable`, `play(uint256 gasFee)`, `revoke(address session)`, `withdraw()`,
with `playerOf` and `balanceOf` mappings.)

## Relay API

`POST` JSON-RPC 2.0, `Content-Type: application/json`, body ≤ 64 KiB, no API key, CORS preflight → 204. Endpoint provided by Flap on request.

```json
{ "jsonrpc": "2.0", "id": 1, "method": "eth_sendRawTransaction", "params": ["0x<signed tx>"] }
```

`200` with `result` = accepted by the relay only – check the receipt.

| HTTP | JSON-RPC | Meaning |
|---|---|---|
| 400 | -32700 | malformed JSON |
| 400 | -32600 | invalid envelope (batch / missing `id`) |
| 400 | -32601 | unsupported method |
| 400 | -32602 | invalid parameter or signed tx |
| 403 | -32003 | destination and factory not allowlisted |
| 409 | -32003 | tx recently reserved for submission |
| 413 | -32600 | body > 64 KiB |
| 415 | -32600 | unsupported content type |
| 422 | -32003 | simulation reverted or fee to receiver insufficient |
| 429 | -32005 | IP/signer rate limit – honour `Retry-After` |
| 429 | -32003 | daily gas quota exhausted (resets midnight UTC) |
| 502/503/504 | -32000 | upstream failure / unavailable / timeout |

On 409, 5xx or an uncertain network result, compute `keccak256(signedBytes)` and check the receipt before resubmitting.
Test with a dedicated mainnet transaction to an allowlisted contract, coordinated with Flap.
