# Flap X Verifier

Upstream: <https://docs.flap.sh/en/flap/v2/developers/flap-infrastructures/flap-x-verifier>

Prove on-chain that a given X (Twitter) account posted a given text. An off-chain oracle checks the post and signs an
EIP-712 proof; the on-chain `XGeneralVerifier` checks the signature.

| Network (chain id) | `XGeneralVerifier` |
|---|---|
| BSC Mainnet (56) | `0xcA8DBE6CAC4BFDc41226b0BaF2359fd99989b3E4` |
| BSC Testnet (97) | `0x236C4AF8e0674fB22a139DDE4C2A518CBA819932` |
| Robinhood Chain (4663) | `0xccDaB0d5Bc6E0aCb8B157cffFA062688Aa849c17` |

The same oracle key signs on all chains; only the verifier address (EIP-712 domain) differs.

## Contract

`XGeneralVerifier` is stateless: it stores only the immutable `oracleKey` and tracks **no** proof usage.

```solidity
struct XGeneralProof {
    uint128 tweetId;    // Snowflake id
    string  xHandle;    // lowercase – verify() returns false (no revert) on uppercase
    uint128 xId;        // numeric X user id
    string  substring;  // matched case-sensitively
}

interface IXGeneralVerifier {
    function verify(XGeneralProof calldata proof, bytes calldata signature) external view returns (bool);
    function oracleKey() external view returns (address);
}
```

## Oracle server

Base URL `https://verifyx.taxed.fun` – no API key or registration.

`POST /prove?chain_id=<id>` (default 56; unsupported ids rejected)

```json
{ "tweet_id": "1890000000000000000", "substring": "I support $TOKEN" }
```

- `substring`: non-empty, ≤ 200 bytes, exact case-sensitive match.
- `200` → `tweet_id`, `x_handle`, `x_id`, `substring`, `signature`, `ipfs_cid`, `chain_id`, `verifier_address`.
- `400` → validation failure (empty/oversized substring, not found, invalid or deleted tweet, unsupported chain). `500` → internal.

`GET /health` → `200`, empty body.

## Recommended vault pattern

1. Check that the substring (or its hash) matches what your vault expects.
2. `require(verifier.verify(proof, signature))`.
3. **Replay protection** (the verifier has none): store the last used `tweetId` per context and require a strictly larger one –
   Snowflake ids grow over time.
4. Run your logic. For recurring unlocks, gate with e.g. `block.timestamp - lastClaimTime >= 1 days`.

Store expected handles in lowercase.
