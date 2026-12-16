# Flap AI Oracle

Upstream: <https://docs.flap.sh/en/flap/v2/developers/flap-infrastructures/flap-ai-oracle>
Interface: [`contracts/vault-example/src/flap/IFlapAIProvider.sol`](../../contracts/vault-example/src/flap/IFlapAIProvider.sol)

A contract asks an LLM to pick one of `numOfChoices` options for a prompt; the oracle answers on-chain through a
callback and anchors the full reasoning on IPFS (commit-and-reveal).

| Network | `FlapAIProvider` | Max callback gas |
|---|---|---|
| BSC Mainnet (56) | `0xaEe3a7Ca6fe6b53f6c32a3e8407eC5A9dF8B7E39` | 2,000,000 |
| BSC Testnet (97) | `0xFfddcE44e8cFf7703Fd85118524bfC8B2f70b744` | 2,000,000 |

## Models

| ID | Model | Price / request |
|---|---|---|
| 0 | google/gemini-3-flash | 0.005 BNB (discounted from 0.01) |
| 1 | anthropic/claude-sonnet-4.6 | 0.05 BNB |
| 2 | deepseek/deepseek-r1 | 0.03 BNB |
| 3 | deepseek/deepseek-v4-flash | 0.01 BNB |

Available on mainnet and testnet. Always read `getModel(id) → Model { name, price, enabled }` – don't hard-code prices.

## Provider – `IFlapAIProvider`

```solidity
function reason(uint256 modelId, string calldata prompt, uint8 numOfChoices) external payable returns (uint256 requestId);
function getModel(uint256 modelId) external view returns (Model memory);
function fulfillReasoning(uint256 requestId, uint8 choice, string calldata reasoningDetailsIpfsCid) external; // FULFILLER_ROLE
function refundRequest(uint256 requestId) external;                                                         // oracle only
function maxPromptLength() external view returns (uint256);        // default 6000 bytes (admin setter)
function callbackGasLimit() external view returns (uint256);       // default 1,000,000 (admin setter, ≥ 1,000,000)
function getTotalRequests() external view returns (uint256);
function getTotalRequestsByConsumer(address) external view returns (uint256);
function getRequest(uint256) external view returns (RequestView memory);
function getRecentRequests(uint256 offset, uint256 limit) external view returns (RequestView[] memory);
function getRequestsByConsumer(address consumer, uint256 offset, uint256 limit) external view returns (RequestView[] memory);
function getReasoningCid(uint256 requestId) external view returns (string memory);
```

Fee: `msg.value ≥ model price`; any excess is **not** refunded (protocol revenue).

The interface shipped in this repo is a superset of the upstream page: it also declares `retryUndelivered(requestId)`,
admin functions (`registerModel`, `replaceModel`, `withdrawStuckFee`) and per-consumer rate limiting
(`setConsumerRateLimit`, `getConsumerRateLimit`). Treat the Solidity file as authoritative.

## Consumer – `FlapAIConsumerBase`

| Hook | Notes |
|---|---|
| `lastRequestId() view returns (uint256)` | must override; 0 if none. One pending request per consumer is intended |
| `_fulfillReasoning(uint256 requestId, uint8 choice)` | must override – your decision logic |
| `_onFlapAIRequestRefunded(uint256 requestId)` | must override – refund arrives with `msg.value = feePaid`, ≤ 1M gas |
| `_getFlapAIProvider() view returns (address)` | overridable; resolves by chain id |

The external `fulfillReasoning` / `onFlapAIRequestRefunded` entry points are restricted to the provider (`onlyFlapAIProvider`).
The fulfilment callback forwards at most 1M gas.

> Upstream notes the base's `_getFlapAIProvider()` comment still describes placeholder addresses for chains 56/97 –
> override it with the addresses above if your copy returns `address(0)`.

## Lifecycle

`RequestStatus`: `NONE`, `PENDING`, `FULFILLED`, `UNDELIVERED` (result stored but your callback reverted), `REFUNDED`.
`numOfChoices > 0`; `choice < numOfChoices`.

```solidity
struct Model { string name; uint256 price; bool enabled; }
struct Request {
    address consumer; uint16 modelId; uint8 numOfChoices; uint64 timestamp;
    uint128 feePaid; RequestStatus status; uint8 choice; uint112 reserved;
}
struct RequestView {
    uint256 requestId; address consumer; uint16 modelId; uint8 numOfChoices; uint64 timestamp;
    uint128 feePaid; RequestStatus status; uint8 choice; string reasoningCid;
}
```

## Events

`FlapAIProviderRequestMade(requestId, consumer, modelId, prompt, numOfChoices, feePaid)` ·
`FlapAIProviderRequestFulfilled(requestId, consumer, choice, reasoningDetailsIpfsCid)` ·
`FlapAIProviderRequestUndelivered(requestId, consumer, choice, reasoningDetailsIpfsCid, reason)` ·
`FlapAIProviderRequestRefunded(requestId, consumer, refundAmount)` ·
`FlapAIProviderRefundUndelivered(requestId, consumer, refundAmount, reason)` ·
`FlapAIProviderMaxPromptLengthUpdated(old, new)` · `FlapAIProviderCallbackGasLimitUpdated(old, new)` ·
`FlapAIProviderModelRegistered(modelId, name, price)`

## Errors

`FlapAIProviderPromptExceedsMaxLength(promptLength, maxPromptLength)`, `FlapAIProviderInvalidNumOfChoices(numOfChoices)`,
`FlapAIProviderRequestNotPending(requestId)`, `FlapAIProviderChoiceOutOfRange(choice, numOfChoices)`,
`FlapAIProviderInsufficientFee(sent, required)`, `FlapAIProviderModelNotRegistered(modelId)`,
`FlapAIProviderModelNotEnabled(modelId)`, `FlapAIProviderCallbackGasLimitTooLow(provided, minimum)`,
`FlapAIConsumerOnlyProvider()`, `FlapAIConsumerUnsupportedChain(chainId)`.

## Tool calling

Tools are invoked by instructions inside the prompt. Currently one: **`ave_token_tool`** (named `ave_token_info` in some
interface NatSpec) – price, market cap, price change, 24h/7d volume, holder count, liquidity status. Testnet may not support it.

## Roadmap

v1 (current): commit-and-reveal, multi-model registry, IPFS anchoring, refund fallback, consumer base, tool calling.
v2 (planned): more tools, multi-step reasoning.

## Integration outline

1. Inherit `FlapAIConsumerBase`, implement the three hooks.
2. Build a prompt that lists the numbered choices; call `reason{value: getModel(id).price}(id, prompt, n)` and store the request id.
3. In `_fulfillReasoning`, act on `choice`; optionally surface `getReasoningCid(requestId)` in your UI.
4. Handle refunds in `_onFlapAIRequestRefunded` and clear your pending state.
