# Flap IPFS gateway

Upstream: <https://docs.flap.sh/en/flap/v2/developers/flap-infrastructures/flap-ipfs-gateway>

## Upload token metadata + image

`POST https://funcs.flap.sh/api/upload` – `multipart/form-data` following the GraphQL multipart request spec.

| Part | Content |
|---|---|
| `operations` | JSON `{ query, variables }` with `variables.file = null` |
| `map` | `{"0": ["variables.file"]}` |
| `0` | the image file |

Mutation: `create(file: Upload!, meta: MetadataInput!): String` → the **metadata CID**.
`meta` fields: `description`, `website`, `twitter`, `telegram`, `creator` (use `null` for unused). Name and symbol are
not part of it – they are set on-chain at launch.

Response: `{ "data": { "create": "<metadata CID>" } }`.

Stored metadata JSON: `name`, `symbol`, `description`, `image` (image CID), `website`, `twitter`, `telegram`, `github`,
`youtube`, `debox`, `buy`, `sell`, `creator`.

Gateway: `https://flap.mypinata.cloud/ipfs/<CID>`.

```ts
// Node 22+: upload an image and metadata, return the metadata CID.
import { readFile } from "node:fs/promises";

export async function uploadTokenMeta(imagePath: string, meta: {
  description: string; website?: string | null; twitter?: string | null; telegram?: string | null;
  creator?: string; buy?: string | null; sell?: string | null;
}): Promise<string> {
  const query = `mutation Create($file: Upload!, $meta: MetadataInput!) { create(file: $file, meta: $meta) }`;
  const variables = {
    file: null,
    meta: {
      website: null, twitter: null, telegram: null, buy: null, sell: null,
      creator: "0x0000000000000000000000000000000000000000",
      ...meta,
    },
  };
  const form = new FormData();
  form.append("operations", JSON.stringify({ query, variables }));
  form.append("map", JSON.stringify({ 0: ["variables.file"] }));
  form.append("0", new Blob([await readFile(imagePath)], { type: "image/png" }), "image.png");

  const res = await fetch("https://funcs.flap.sh/api/upload", { method: "POST", body: form });
  if (res.status !== 200) throw new Error(`upload failed: ${res.status} ${await res.text()}`);
  const json = await res.json();
  return json.data.create as string;
}
```

## Pin existing IPFS content

`POST https://funcs.flap.sh/api/v1/ipfs/pins` – `application/json` body `{ "cid": "<CID>", "name": "<optional label>" }`.

- No API key. Call from a CLI/server – CORS is not open to browsers.
- CID formats: raw CIDv0 (`Qm…`) or base32 CIDv1 (`bafy…`). No `ipfs://` URIs, gateway URLs or sub-paths. For directories submit only the directory CID.
- `202 Accepted` new job · `200 OK` already pinned · in-flight CIDs return the existing job.
- Body: `data.cid`, `data.status`, `data.providerStatus`, `data.jobId`, `data.name`, top-level `requestId`.
- Status: `GET https://funcs.flap.sh/api/v1/ipfs/pins?cid=<CID>` → `queued`, `retrieving`, `processing`, `pinned`, `failed` (see `errorCode`), `not_found`.
- Verify via `https://flap.mypinata.cloud/ipfs/<CID>` or `…/ipfs/<DIR_CID>/<PATH>`. Keep your original pin until status is `pinned` and a file loads through the Flap gateway.

| Error | Fix |
|---|---|
| `400 INVALID_REQUEST` | Send the raw CID – no URL, prefix or path |
| `413 REQUEST_TOO_LARGE` | Send only the small JSON body; never file bytes |
| `502` / `503` / `504` | Upstream Pinata issue – retry later |
| HTML `404` | Endpoint not deployed yet – contact Flap |
