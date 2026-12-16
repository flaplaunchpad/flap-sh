# Flap VaultEX

Upstream: <https://docs.flap.sh/en/flap/v2/developers/flap-infrastructures/flap-vault-ex>
Interface: [`contracts/vault-example/src/flap/IFlapVaultEx.sol`](../../contracts/vault-example/src/flap/IFlapVaultEx.sol)

Lets a vault swap any ERC-20 into another without routing logic. The vault escrows input; an off-chain executor quotes
across DEX aggregators and settles. The executor can settle but cannot redirect funds; no signatures are needed.

| Network | `FlapVaultEx` | Callback gas |
|---|---|---|
| BNB Chain (proxy) | `0x000048Df69f3d2af22Df6DC2d3B01FB592b90000` | 200,000 |
| BNB Testnet | `0xa35AE5b62bA52d91F4952EbD3eC015B87BceEF00` | 200,000 |

Testnet settles at admin-set mock prices via a mock router. Supported testnet tokens: WBNB `0xae13d989daC2f0dEbFf460aC112a837C89BAa7cd`
and a freely mintable USD stablecoin `0x190C989D5665a0e404B444b53CAE9AbCfb600157`; other tokens are refunded.
Mainnet WBNB: `0xbb4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c`.

## Flow

1. Vault calls `requestSwap(ExactInputParams)`; input is pulled via allowance; status `PENDING`; `FlapVaultExRequested`.
2. Executor reads `getRequest`, quotes routes.
3. Executor calls `fulfillSwap(requestId, target, allowanceTarget, minOutputAmount, data)`.
4. VaultEX approves exactly the input to `allowanceTarget`, calls `target` with `data`, resets the approval and measures output by balance delta.
5. If output ≥ `minOutputAmount`: fee taken, net output sent to the vault, `onFlapVaultExSettled` called. Otherwise everything reverts.

Requests never expire.

## Types

```solidity
struct ExactInputParams { address inputToken; address outputToken; uint256 inputAmount; }
struct FulfillItem { uint256 requestId; address target; address allowanceTarget; uint256 minOutputAmount; bytes data; }
struct SwapRequestView {
    uint256 requestId; address consumer; address inputToken; address outputToken;
    uint256 inputAmount; uint256 swapInputAmount; // net input actually swapped (quote on this)
    bool feeInInput; uint64 feeBps; uint64 createdAt; RequestStatus status;
}
enum RequestStatus { NONE, PENDING, FULFILLED, REFUNDED, FAILED } // FAILED = batch refund failed; retry with refundSwap
```

## Fees

- Protocol fee 0.5% (50 bps), admin-configurable; `feeBps` is snapshotted at `requestSwap`.
- Side: input is a quote token and output isn't → fee on input; output is the quote token → fee on output; both/neither → admin-configured side.
- Refunds always take the snapshotted fee on the input side, so a request→refund round trip costs the fee.

## Functions

| Function | Access |
|---|---|
| `requestSwap(ExactInputParams) payable returns (uint256 requestId)` | consumer (**contract only**; EOAs and EIP-7702 accounts rejected) |
| `fulfillSwap(requestId, target, allowanceTarget, minOutputAmount, data) returns (uint256 netOutputAmount)` | `FULFILLER_ROLE` |
| `batchFulfillSwap(FulfillItem[]) returns (uint256 successCount)` | `FULFILLER_ROLE` |
| `refundSwap(uint256 requestId)` | `FULFILLER_ROLE` |
| `getRequest`, `getRequestsPaginated(offset, limit)`, `getRequestsByRequesterPaginated(requester, offset, limit)`, `nextRequestId()`, `feeConfig() → (feeBps, feeReceiver)`, `maxCallbackGas()`, `isQuoteToken(address)`, `isTokenBlocked(address)`, `routerWhitelistEnabled()` | view |

## Events

`FlapVaultExRequested(uint256 indexed requestId, address indexed consumer, address inputToken, uint256 inputAmount, address outputToken, uint256 swapInputAmount, bool feeInInput, uint64 feeBps, uint64 createdAt)` ·
`FlapVaultExFulfilled(uint256 indexed requestId, address indexed consumer, address outputToken, uint256 netOutputAmount, uint256 feeAmount)` ·
`FlapVaultExRefunded(uint256 indexed requestId, address indexed consumer, address inputToken, uint256 refundAmount, uint256 feeAmount)` ·
`FlapVaultExUnspentInput(uint256 indexed requestId, address indexed consumer, address inputToken, uint256 swapInput, uint256 consumed, uint256 leftover)` ·
`FlapVaultExBatchItemFailed(uint256 indexed requestId, bytes reason)` · `FlapVaultExBatchItemRefunded(uint256 indexed requestId)` ·
`FlapVaultExBatchRefundFailed(uint256 indexed requestId, bytes reason)` · `FlapVaultExRequestFailed(uint256 indexed requestId, bytes reason)`

## Consumer callback

```solidity
interface IFlapVaultExConsumer {
    function onFlapVaultExSettled(uint256 requestId, uint8 status, address token, uint256 amount) external;
}
```

- Called on `FULFILLED` (status 2; `token` = output, `amount` net of fee) and `REFUNDED` (status 3; `token` = input, net of input-side fee).
- Funds are already in the vault when it runs. Gas cap 200,000 – keep it cheap.
- Atomic with settlement: if it reverts, `fulfillSwap` reverts and the request stays `PENDING`.
- Check `msg.sender == flapVaultEx` and track your own request ids.

## Restrictions

- ERC-20 only – native is disabled. Wrap with `WBNB.deposit{value}()`; unwrap the net output with `withdraw(amount)` in the callback.
- Fee-on-transfer and rebasing tokens are unsupported; denylisted tokens revert.

## Minimal consumer (from the upstream example)

- Constructor `(flapVaultEx, inputToken, outputToken, minSwapAmount)` – reverts `BadConfig` on zero addresses or identical tokens.
- `swap()`: take `balanceOf(this)`, revert `NothingToSwap` below the minimum, approve exactly that, `requestSwap`, reset the approval to 0.
- Errors `BadConfig`, `NotFlapVaultEx`, `UnknownRequest`, `NothingToSwap`; events `SwapRequested(uint256 indexed requestId, uint256 amountIn)`,
  `SwapSettled(uint256 indexed requestId, uint8 status, address token, uint256 amount)`.
