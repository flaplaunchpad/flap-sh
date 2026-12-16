# Flap Shared Indexer (FSI)

Upstream: <https://docs.flap.sh/en/flap/v2/developers/flap-infrastructures/flap-shared-indexer>

> Beta, spec `fsi-v1`. Rollout: BNB Testnet (97) → BNB Mainnet (56) → Robinhood Chain (4663).
> The endpoint is not public yet – contact Flap for access.

The backend layer of Flap Apps, usable by Vaults, factories or any contract. Emit one of four template events and FSI indexes
it and serves it over HTTP. No registration: any contract emitting a matching event is indexed.

## Rules

1. The event must be emitted by the contract itself (`emitter = log.address`).
2. FSI is an off-chain cache, **never** a settlement source. Fund logic reads chain state.

## Templates

No parameter is `indexed`; FSI filters on `topic0` and decodes the rest. Non-matching events are ignored.

| T | Event | topic0 | Primary key | Semantics |
|---|---|---|---|---|
| A | `FlapSharedIndexerAddrUint(bytes32 ns, address key, uint256 value, string data)` | `0x6d92bb4f14ee2a433bdba0d337dc697cf6017066878befb1a42edf326092dba3` | (emitter, ns, key) | latest value per address |
| B | `FlapSharedIndexerUintAddrUint(bytes32 ns, uint256 round, address account, uint256 value, string data)` | `0x9cdf0eeb5c96afc4a86997e5b946603d187dfc2f1119862ad053c413de36dd28` | (emitter, ns, round, account) | latest value per round × account |
| L | `FlapSharedIndexerFeed(bytes32 ns, uint256 id, uint256 seq, address actor, address related, uint256 value, string data)` | `0x262063c773bcbfa80d8648888e2f288454339e80d08c1c8f78aa6e55c2db75cb` | (emitter, ns, id, seq) | ordered, append-only records |
| G | `FlapSharedIndexerLog(bytes32 ns, uint256 id, address actor, address related, uint256 amount, uint256 extra)` | `0x0483a030f7f57a91177910ed00ae51f19170eb9db2129394c858e7e3bc188aed` | (emitter, txHash, logIndex) | activity log, no contract state |

| Field | Meaning |
|---|---|
| `ns` | namespace = logical table; `bytes32(0)` if you need only one |
| `key` (A) | row address |
| `round`, `account` (B) | round/epoch/id and user; `account = address(0)` for round-level stats |
| `id`, `seq` (L) | object id and sequence (contract-assigned, from 0) |
| `id` (G) | object/type code for filtering (e.g. 0 = claim, 1 = compound) |
| `actor`, `related` (L, G) | operator and another bound address; `address(0)` if unused |
| `value` | A/B: current **absolute** value (sortable). L: sort field, usually `block.timestamp` |
| `amount`, `extra` (G) | this action's values (not cumulative); `amount` sortable/filterable, `extra` returned as-is |
| `data` | optional, unsortable; truncated past 1024 bytes – keep < 256. For L usually a content-JSON CID |

## Base contract `FlapSharedIndexerV1`

Abstract, dependency-free, MIT, `pragma solidity ^0.8.20`; declares the four events.

```solidity
function flapSharedIndexerSpecVersion() public pure virtual returns (string memory); // "fsi-v1"
function _fsiSetAddr(bytes32 ns, address key, uint256 absoluteValue) internal;                  // A, empty data
function _fsiSetRound(bytes32 ns, uint256 round, address account, uint256 absoluteValue) internal; // B, empty data
function _fsiAppend(bytes32 ns, uint256 id, uint256 seq, address actor, address related, string memory data) internal; // L, value = block.timestamp
function _fsiLog(bytes32 ns, uint256 id, address actor, address related, uint256 amount, uint256 extra) internal;     // G
```

Check `GET /fsi/versions` that your chain supports the templates you need.

## Write semantics

**A / B – latest absolute value**
- Only the latest value per key is kept – no deltas, no history.
- Emit the value **after** updating storage (read it back).
- A value is overwritten only by a strictly later `(block, logIndex)`; late or duplicate deliveries don't roll back. Within a block, the greatest `logIndex` wins.
- Correct a value by re-emitting the right one. No delete event: `value = 0` clears a row (still counts toward quota) – filter with `minValue=1`.
- Anti-patterns: per-action deltas, re-emitting ERC-20 `Transfer`s, `Claimed(user, amount)` instead of cumulative `claimed[user]`.

**L – append only**
- Each `(emitter, ns, id, seq)` is its own record; originals and updates are kept.
- Duplicate keys: earliest on-chain occurrence wins – always use a new `seq`.
- No delete; hide objects with a B flag (e.g. `ns = "hidden"`, `round = id`, `account = 0`, `value = 1`). Permissions are the contract's job.

**G – append only, no sequence**
- Stored once per `(txHash, logIndex)`; several per tx allowed. No storage writes, ≈ 2,000–3,000 gas.
- Immutable – correct with a compensating record under your own convention.
- Reorgs are handled by FSI. Use A/B for cumulative totals, G for per-action values.

Example namespaces (upstream MiniGame): `"points"` (A, lifetime points), `"score"` (B, per-round), `"roundTotal"` (B, `account = 0`),
`"post"` (L, seq 0 + author-only updates), `"claim"` (G).

## REST API

One FSI instance per chain (no chain id in paths – see `GET /fsi/versions`). Addresses lowercase hex.

```
GET /fsi/versions
GET /fsi/v1/{emitter}/A/{ns}?sort=value_desc&limit=100&cursor=&minValue=&maxValue=
GET /fsi/v1/{emitter}/A/{ns}/{key}
GET /fsi/v1/{emitter}/B/{ns}?round=7&sort=value_desc&limit=100&cursor=
GET /fsi/v1/{emitter}/B/{ns}/{round}/{account}
GET /fsi/v1/{emitter}/L/{ns}?seq=0&actor=&related=&sort=value_desc&limit=100&cursor=
GET /fsi/v1/{emitter}/L/{ns}/{id}?limit=100&cursor=
GET /fsi/v1/{emitter}/G/{ns}?id=&actor=&related=&minValue=&maxValue=&sort=time_desc&limit=100&cursor=
GET /fsi/v1/{emitter}/G/{ns}/{id}?limit=100&cursor=
GET /fsi/v1/{emitter}/G?ns=&id=&actor=&related=&sort=time_desc&limit=100&cursor=
GET /fsi/v1/by-key/{address}?templateId=A|B|L|G
```

- `ns`: readable string (left-aligned, zero-padded) or `0x` + 64 hex.
- Paging: `limit` default 100, max 1000; follow `nextCursor`. Lists may be cached a few seconds.
- A/B sort: `value_desc` (default), `value_asc`, `updated_desc`, `key`. `rank` only on value-sorted lists (B requires `round`); ties share a rank.
- Single-key miss → `404 {"error":"not_found"}`.
- L: `seq=0` returns only the first record per object (e.g. post lists); the detail endpoint returns all records in ascending `seq`.
- G: filters `id`, `actor`, `related`, `minValue`/`maxValue` (on `amount`); sort `time_desc` (default), `time_asc`, `value_desc`, `value_asc`. `/G` without ns merges all namespaces.
- `by-key`: one address across all emitters; for L/G add `role=actor|related|both`.
- Big numbers (`value`, `amount`, `extra`, `id`, `round`) are decimal strings.
- Row fields: `emitter`, `ns`, key fields, `value`, `data`, `blockNumber`, `logIndex`, `txHash`, `updatedAt`, `confirmed`, `trusted`, `rank`.
- Only confirmed data is returned; during a short reorg a pre-fork value may briefly appear.
- `trusted: true` when the emitter is a Vault registered on VaultPortal (informational; applies retroactively).

## Quotas (draft)

`data` truncated past 1024 bytes · 32 namespaces per emitter · 1,000,000 rows per (emitter, ns). Over-limit events are dropped; a full
namespace still accepts updates to existing A/B keys. L and G only grow – split hot data across namespaces.

## Versioning

FSI versions as a whole (`fsi-v1`, `fsi-v2`, …), each a superset. Published templates are frozen; `/fsi/v1/...` stays available,
contracts never migrate. Reserved for later: composite keys, address-to-address relations, two-metric rows, explicit delete.
