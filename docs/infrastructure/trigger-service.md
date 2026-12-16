# Flap Trigger Service

Upstream: <https://docs.flap.sh/en/flap/v2/developers/flap-infrastructures/flap-trigger-service>
Interface: [`contracts/vault-example/src/flap/IFlapTriggerService.sol`](../../contracts/vault-example/src/flap/IFlapTriggerService.sol)
(upstream path `src/misc/IFlapTriggerService.sol`).

An on-chain scheduler: contracts request delayed or immediate callbacks, executed by a trusted backend through an MEV-protected RPC.

| Network | Address | Fee (`msg.value`) | Max callback gas |
|---|---|---|---|
| BNB Chain | `0xcf4EE25035CF883895110f367F5BA8172416a7F9` | 0.0002 BNB | 2,000,000 |
| BNB Testnet | `0x560E9830926C9e0EB98a59c6b9902383Fc0D9Eb2` | 0.0002 BNB | 2,000,000 |
| Robinhood Chain | `0xD3421B1b616a72bB88993A0cf75709BB8D532cc1` | 0.0004 ETH (temporarily elevated) | 2,000,000 |
| Robinhood Testnet | `0x34e7624e2c8F944Db1adD9a604fdB7C439CaEa1c` | 0.0004 ETH | 2,000,000 |

Call `getFee()` on every request – fees may change (Robinhood may become dynamic, tracking L1 gas). Overpayment is not refunded.

## Flow

1. Your contract calls `requestTrigger{value: getFee()}(executeAfter)` (`0` = as soon as possible).
2. The service emits `FlapTriggerRequested`.
3. Once due, the backend calls `trigger(requestId)`.
4. The service calls your `trigger(requestId)` with at most `getMaxCallbackGas()` gas.
5. `FlapTriggerExecuted(requestId, success, data)` is emitted. Exceeding the gas ⇒ status `FAILED`.

`executeAfter` is a **lower bound**, not a deadline: congestion, backend latency, inclusion and MEV protection add delay.

**Retry**: anyone may call `retryTrigger(requestId)` on a `FAILED` request; it forwards all available gas, reverts `RetryFailed`
on failure, and on success transfers the stored fee to the fee receiver.

## Receiver – `ITriggerReceiver`

- Implement `trigger(uint256 requestId)`.
- Require `msg.sender == triggerService`.
- Use a reentrancy guard if you make external calls or change state.
- Stay within `getMaxCallbackGas()`; don't assume exact timing.

Pattern: store the pending action keyed by `requestId`; in `trigger`, check the sender, load **and delete** the entry before any
external call, then execute under a reentrancy guard.

```solidity
contract Scheduled is ITriggerReceiver, ReentrancyGuard {
    IFlapTriggerService public immutable svc;
    mapping(uint256 => uint256) public pendingAmount;

    function schedule(uint256 amount, uint64 executeAfter) external payable {
        uint256 id = svc.requestTrigger{value: svc.getFee()}(executeAfter);
        pendingAmount[id] = amount;
    }

    function trigger(uint256 requestId) external nonReentrant {
        require(msg.sender == address(svc), "only trigger service");
        uint256 amount = pendingAmount[requestId];
        delete pendingAmount[requestId];
        if (amount != 0) _execute(amount);
    }
    // ...
}
```

## Types

```solidity
enum TriggerStatus { PENDING, EXECUTED, FAILED }
struct TriggerRequest {
    address requester;
    uint64  executeAfter;
    TriggerStatus status;
    uint128 feePaid;      // wei
}
// slot 0: status (8) | executeAfter (64) | requester (160) | 24 reserved bits; slot 1: feePaid (128)
```

## Functions

| Function | Access | Notes |
|---|---|---|
| `requestTrigger(uint64 executeAfter) payable returns (uint256)` | anyone | `msg.value ≥ getFee()`; `executeAfter` 0 or ≥ `block.timestamp` |
| `trigger(uint256 requestId)` | `TRIGGER_ROLE` | |
| `triggerMultiple(uint256[] requestIds)` | `TRIGGER_ROLE` | invalid/completed ids skipped |
| `retryTrigger(uint256 requestId)` | anyone | `FAILED` only |
| `getFee()`, `getMaxCallbackGas()` | view | |
| `getRequest(uint256)` | view | reverts for unknown ids |
| `getRequestCount()` | view | = next request id |
| `isRequestReady(uint256)` | view | exists, `PENDING`, and `block.timestamp ≥ executeAfter` |
| `getRequests(uint256[])` | view | unknown ids → zeroed structs |
| `getRequestsPaginated(offset, limit) → (TriggerRequest[], total)` | view | newest first |
| `getRequestsByRequesterPaginated(requester, offset, limit) → (TriggerRequest[], total)` | view | newest first |

## Events and errors

Events: `FlapTriggerRequested(uint256 requestId, address indexed requester, uint64 executeAfter, uint256 gasFeesPaid)`,
`FlapTriggerExecuted(uint256 requestId, bool success, bytes data)`, `FlapTriggerSkipped(uint256 requestId, string reason)`,
`FlapTriggerGasFeeUpdated(uint256 oldFee, uint256 newFee)`, `FlapTriggerMaxCallbackGasUpdated(uint256 oldLimit, uint256 newLimit)`.

Errors: `InsufficientGasFee(required, provided)`, `InvalidRequestStatus(requestId, currentStatus)`,
`TooEarly(requestId, executeAfter, currentTime)`, `InvalidRequestId(requestId)`, `OnlyTriggerRole()`, `InvalidGasFee()`,
`InvalidGasLimit()`, `InvalidFeeReceiver()`, `RetryFailed(requestId, data)`, `FeePaidOverflow(provided)`.
