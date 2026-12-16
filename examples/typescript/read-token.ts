/**
 * Read the live state of any Flap bonding-curve token on BNB Chain.
 *
 *   npm install && npm run read-token -- 0xYourToken7777
 *
 * Uses BSC_RPC_URL if set, otherwise viem's default public BNB Chain RPC.
 */
import { createPublicClient, formatEther, http, isAddress, parseAbi, zeroAddress } from "viem";
import { bsc } from "viem/chains";
import { addresses } from "../../deployments/generated/addresses";

const portalAbi = parseAbi([
  "function getTokenV8Safe(address token) view returns ((uint8 status, uint256 reserve, uint256 circulatingSupply, uint256 price, uint8 tokenVersion, uint256 r, uint256 h, uint256 k, uint256 dexSupplyThresh, address quoteTokenAddress, bool nativeToQuoteSwapEnabled, bytes32 extensionID, uint256 buyTaxRate, uint256 sellTaxRate, address pool, uint256 progress, uint8 lpFeeProfile, uint8 dexId))",
  "function nftGate(address token) view returns (address)",
]);

const STATUS = { 0: "Invalid", 1: "Tradable (on curve)", 4: "Migrated to DEX", 5: "Staged" } as Record<number, string>;
const VERSION = { 2: "Standard (V2 permit)", 6: "Tax Token V3", 7: "Standard (V3 permit)" } as Record<number, string>;

const token = process.argv[2];
if (!token || !isAddress(token)) {
  console.error("usage: npm run read-token -- <token address>");
  process.exit(1);
}

const client = createPublicClient({ chain: bsc, transport: http(process.env.BSC_RPC_URL) });
const portal = addresses.bondingCurve.bsc.Portal;

const s = await client.readContract({ address: portal, abi: portalAbi, functionName: "getTokenV8Safe", args: [token] });
if (s.status === 0) {
  console.error(`${token} is not a Flap bonding-curve token`);
  process.exit(1);
}

// Agent ID gate: Portals older than v5.27.0 don't have nftGate(), so treat a revert as "not gated".
const gate = await client
  .readContract({ address: portal, abi: portalAbi, functionName: "nftGate", args: [token] })
  .catch(() => zeroAddress);

const pct = (wad: bigint) => `${(Number(wad) / 1e16).toFixed(2)}%`;
const bps = (v: bigint) => `${(Number(v) / 100).toFixed(2)}%`;
const quote = s.quoteTokenAddress === zeroAddress ? "BNB" : s.quoteTokenAddress;

console.table({
  status: STATUS[s.status] ?? `unknown (${s.status})`,
  version: VERSION[s.tokenVersion] ?? `version ${s.tokenVersion}`,
  quote,
  price: `${formatEther(s.price)} ${quote === "BNB" ? "BNB" : "quote"} / token`,
  fdv: `${formatEther(s.price * 1_000_000_000n)} ${quote === "BNB" ? "BNB" : "quote"}`,
  progress: pct(s.progress),
  reserve: formatEther(s.reserve),
  circulating: formatEther(s.circulatingSupply),
  tax: s.buyTaxRate + s.sellTaxRate === 0n ? "none" : `buy ${bps(s.buyTaxRate)} / sell ${bps(s.sellTaxRate)}`,
  agentIdGate: gate === zeroAddress ? "no" : gate,
  pool: s.pool === zeroAddress ? "not migrated yet" : s.pool,
});
