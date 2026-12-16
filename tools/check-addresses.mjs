#!/usr/bin/env node
// Validates deployments/addresses.json:
//  - every address is a valid 20-byte hex string
//  - every address is EIP-55 checksummed (use --write to normalize)
//  - addresses hard-coded in the contract packages agree with the registry
import { readFileSync, writeFileSync, readdirSync, statSync } from "node:fs";
import { join, relative, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { getAddress, isAddress } from "viem";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const FILE = join(ROOT, "deployments/addresses.json");
const write = process.argv.includes("--write");

const registry = JSON.parse(readFileSync(FILE, "utf8"));
const errors = [];
const warnings = [];
const known = new Map(); // lowercase -> [paths]

function visit(node, path) {
  if (node && typeof node === "object") {
    for (const [k, v] of Object.entries(node)) {
      if (k === "address" && typeof v === "string") check(node, path, v);
      else if (path[0] === "constants" && typeof v === "string") check(node, [...path, k], v, k);
      else visit(v, [...path, k]);
    }
  }
}

function check(holder, path, value, key = "address") {
  const where = path.join(".");
  if (!isAddress(value, { strict: false })) {
    errors.push(`${where}: not a valid address (${value})`);
    return;
  }
  const checksummed = getAddress(value);
  if (checksummed !== value) {
    if (write) holder[key] = checksummed;
    else warnings.push(`${where}: not EIP-55 checksummed (expected ${checksummed})`);
  }
  const list = known.get(value.toLowerCase()) ?? [];
  list.push(where);
  known.set(value.toLowerCase(), list);
}

for (const section of ["bondingCurve", "poolLaunch", "infrastructure", "external", "constants"]) {
  visit(registry[section], [section]);
}

// Cross-check: every address literal in Solidity sources must either be in the registry
// or be explicitly unknown (reported as info, not error).
function* walk(dir) {
  for (const name of readdirSync(dir)) {
    if (["lib", "out", "cache", "node_modules", ".git"].includes(name)) continue;
    const p = join(dir, name);
    if (statSync(p).isDirectory()) yield* walk(p);
    else if (p.endsWith(".sol")) yield p;
  }
}
const unknown = new Map();
for (const pkg of ["contracts/vault-example", "contracts/pool-launch-example"]) {
  for (const file of walk(join(ROOT, pkg))) {
    const src = readFileSync(file, "utf8");
    for (const m of src.matchAll(/0x[0-9a-fA-F]{40}(?![0-9a-fA-F])/g)) {
      const lc = m[0].toLowerCase();
      if (!known.has(lc) && !/^0x0{40}$/.test(lc)) {
        const set = unknown.get(lc) ?? new Set();
        set.add(relative(ROOT, file));
        unknown.set(lc, set);
      }
    }
  }
}

if (write) {
  writeFileSync(FILE, JSON.stringify(registry, null, 2) + "\n");
  console.log("addresses.json normalized to EIP-55 checksums.");
}
for (const w of warnings) console.warn("WARN ", w);
for (const e of errors) console.error("ERROR", e);
if (unknown.size) {
  console.log(`\nINFO  ${unknown.size} address literal(s) in contract sources are not in the registry (test fixtures, routers, vanity results…):`);
  for (const [a, files] of unknown) console.log(`      ${getAddress(a)}  ${[...files].join(", ")}`);
}
console.log(`\n${known.size} unique addresses checked, ${errors.length} error(s), ${warnings.length} warning(s).`);
process.exit(errors.length || warnings.length ? 1 : 0);
