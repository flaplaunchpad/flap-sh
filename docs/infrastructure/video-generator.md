# Flap Video Generator

Upstream: <https://docs.flap.sh/en/flap/v2/developers/flap-infrastructures/flap-video-generator>
> Upstream marks this page as an unreviewed preview.

Any contract can request AI video clips from `FlapAIProvider` (same contract as the AI Oracle) with a text prompt and a
flat BNB fee. The backend generates the clip, pins it to IPFS and writes the result on-chain. Each requester (`msg.sender`)
owns an **append-only session**; clips are MPEG-TS designed to play back-to-back as one stream.

| Network | Provider | Fee | Callback gas | Demo consumer |
|---|---|---|---|---|
| BNB Mainnet (56) | `0xaEe3a7Ca6fe6b53f6c32a3e8407eC5A9dF8B7E39` | 0.01 BNB | 2,000,000 | `0x8b527D3f104A1945BD68B391fBd6b4a00B7EA3a2` |
| BSC Testnet (97) | `0xFfddcE44e8cFf7703Fd85118524bfC8B2f70b744` | 0.01 BNB | 2,000,000 | `0xB7f4398BEECE5Ec0da06497e647107D697c55c66` |

The testnet backend has a limited budget and may stop fulfilling.

## Properties

- Fee: read `videoGenerateFee()` at request time; `msg.value` must match **exactly** (`FlapAIProviderWrongVideoFee`).
- One pending request per requester.
- Output per clip: MPEG-TS CID, last-frame JPEG CID, duration – stored in the session.
- Format: H.264 MPEG-TS, 1280×720 (16:9), 24 fps, ≈ 8 s, with audio, ≈ 2 MB. Latency ≈ 45–135 s.
- Callback optional and best-effort; it can't block fulfilment.
- `FAILED` is terminal, with a machine-readable reason; **no refund**.

## Functions

```solidity
function generateVideo(string calldata prompt) external payable returns (uint256 requestId); // legacy: type 0 first, then type 1
function generateVideo(string calldata prompt, uint8 referenceType, string[] calldata referenceCids)
    external payable returns (uint256 requestId);                                             // selector 0x1d095ca2
function videoGenerateFee() external view returns (uint256);
function isVideoReferenceTypeEnabled(uint8 referenceType) external view returns (bool);
function getVideoRequest(uint256 requestId) external view returns (VideoRequestView memory);
function getVideoReferenceCids(uint256 requestId) external view returns (uint8 referenceType, string[] memory referenceCids);
function getVideoSessionLength(address user) external view returns (uint256);
function getVideoClip(address user, uint256 index) external view returns (VideoClip memory);
function getVideoSessionSlice(address user, uint256 start, uint256 count) external view returns (VideoClip[] memory); // clamps, never reverts
function getLastVideoFrameCid(address user) external view returns (string memory);
function getLastVideoRequestId(address user) external view returns (uint256); // 0 = none
function videoCallbackGasLimit() external view returns (uint256);
```

## Reference types

| Code | Name | `referenceCids` | Count | Behaviour | Enabled |
|---|---|---|---|---|---|
| 0 | `VIDEO_REF_NONE` | `[]` | 0 | text only | ✔ |
| 1 | `VIDEO_REF_PREV_LAST_FRAME` | `[]` (filled by provider) | 0 | previous clip's last frame is the exact opening frame | ✔ |
| 2 | `VIDEO_REF_FIRST_FRAME` | `[start]` | 1 | image is the exact opening frame | ✔ |
| 3 | `VIDEO_REF_FIRST_AND_LAST_FRAME` | `[start, end]` | 2 | exact opening and closing frames | ✘ |
| 4 | `VIDEO_REF_CHARACTER` | `[ref1, …]` | 1–3 | soft references, no pinned frame | ✔ |
| 5 | `VIDEO_REF_START_FRAME_WITH_REFS` | `[start, ref1…ref6]` | 2–7 | exact opening frame + 1–6 references | ✔ |
| 6 | – | – | – | removed; reverts `FlapAIProviderUnsupportedReferenceType(6)` | ✘ |

- Check `isVideoReferenceTypeEnabled` first.
- Type 1 on an empty session ⇒ `FlapAIProviderNoPreviousClip`. Start a session with another type.
- Type 4 may jump-cut; name which image is which in the prompt. To continue, pass `getLastVideoFrameCid(you)` as a reference.
- **Type 5 (recommended for stories)**: `[0]` is the start frame (`getLastVideoFrameCid(you)` for a seamless join, or `""` for none);
  `[1..]` are references, referred to in the prompt as "Image 1, Image 2, …" (the start frame is not numbered). `""` allowed only at
  index 0; an empty start frame still counts (`[""]` alone ⇒ `BadReferenceCidCount`). The provider stores exactly what you pass.

Limits: `MAX_VIDEO_REFERENCE_CIDS = 7`, `MAX_VIDEO_START_FRAME_REFERENCES = 6`, `MAX_VIDEO_CHARACTER_REFERENCES = 3`,
`MAX_VIDEO_REFERENCE_CID_LENGTH = 128` bytes.

Assets (enforced by the backend): JPEG/PNG/WebP fetchable from the Flap IPFS gateway (a metadata-JSON CID fails with `OTHER`);
images < 256 px per side are upscaled; 16:9 start frames work best; photorealistic real people and copyrighted characters may be
refused with `CONTENT_POLICY`.

## Types

```solidity
enum VideoRequestStatus { NONE, PENDING, FULFILLED, FAILED }
enum VideoFailureReason { NONE, CONTENT_POLICY, PROVIDER_ERROR, PIPELINE_ERROR, TIMEOUT, OTHER }

struct VideoClip {
    uint256 requestId; string videoCid; string lastFrameCid;
    uint32 durationMs; uint64 startPtsMs; uint64 createdAt; uint8 referenceType;
}
struct VideoRequestView {
    uint256 requestId; address requester; VideoRequestStatus status; uint8 referenceType;
    uint64 timestamp; uint128 feePaid; VideoFailureReason failureReason;
}
```

## Callback – `IFlapVideoReceiver`

```solidity
struct VideoRequestResult {
    uint256 requestId; VideoRequestStatus status; string videoCid; string lastFrameCid;
    uint32 durationMs; VideoFailureReason failureReason; string failureDetail;
}
function onVideoRequestSettled(VideoRequestResult calldata result) external;
```

Runs after the clip is appended, with ≤ `videoCallbackGasLimit()` gas. Reverts, OOG or a missing implementation are tolerated and
logged in `FlapAIProviderVideoCallbackAttempted`. EOAs are never called back.
Retry guidance: `CONTENT_POLICY` → change the prompt; `PROVIDER_ERROR` / `TIMEOUT` → a fresh request may succeed. Failed requests never add clips.

## Events

```solidity
event FlapAIProviderVideoRequested(uint256 indexed requestId, address indexed requester, string prompt, uint8 referenceType, string[] referenceCids, uint256 feePaid);
event FlapAIProviderVideoFulfilled(uint256 indexed requestId, address indexed requester, string videoCid, string lastFrameCid, uint32 durationMs, uint64 startPtsMs, uint256 sessionIndex);
event FlapAIProviderVideoFailed(uint256 indexed requestId, address indexed requester, VideoFailureReason reason, string failureDetail);
event FlapAIProviderVideoCallbackAttempted(uint256 indexed requestId, address indexed requester, bool success);
event FlapAIProviderVideoReferenceTypeUpdated(uint8 indexed referenceType, bool enabled);
```

## Errors

| Error | Selector | Trigger |
|---|---|---|
| `FlapAIProviderWrongVideoFee(sent, required)` | `0x8931e73c` | `msg.value != videoGenerateFee()` |
| `FlapAIProviderEmptyVideoPrompt()` | `0x9714cd62` | empty prompt |
| `FlapAIProviderVideoRequestAlreadyPending(requester, pendingRequestId)` | `0xe7e4f422` | request already pending |
| `FlapAIProviderUnsupportedReferenceType(referenceType)` | `0x866b1f09` | unknown/disabled type |
| `FlapAIProviderBadReferenceCidCount(referenceType, count)` | `0xa45ea42c` | wrong CID count |
| `FlapAIProviderInvalidReferenceCid(index)` | `0x167c425b` | empty CID not at index 0 of type 5, or CID > 128 bytes |
| `FlapAIProviderNoPreviousClip(requester)` | `0x86a72ebb` | type 1 on an empty session |

## Polling

1. `id = getLastVideoRequestId(you)`
2. Poll `getVideoRequest(id).status` until `2` (FULFILLED) or `3` (FAILED).
3. If fulfilled: `getVideoClip(you, getVideoSessionLength(you) - 1)`.

## Playback

`durationMs`/`startPtsMs` are milliseconds (mpegts.js segment durations are seconds – divide by 1000); `startPtsMs` is the clip's
position on the session timeline. Clips are content-addressed and immutable – cache `/ipfs/<cid>` forever. mpegts.js needs Media
Source Extensions and a CORS-enabled gateway. Concatenating clip bytes in order yields a valid `.ts` file.
