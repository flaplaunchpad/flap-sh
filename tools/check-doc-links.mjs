#!/usr/bin/env node
// Checks that every relative link in the root markdown files and docs/ points to an existing file
// (and, for #anchors into markdown files, to an existing heading).
import { readFileSync, readdirSync, statSync, existsSync } from "node:fs";
import { join, dirname, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");

function* markdownFiles() {
  for (const f of readdirSync(ROOT)) if (f.endsWith(".md")) yield join(ROOT, f);
  const stack = [join(ROOT, "docs")];
  while (stack.length) {
    const dir = stack.pop();
    for (const name of readdirSync(dir)) {
      const p = join(dir, name);
      if (statSync(p).isDirectory()) stack.push(p);
      else if (p.endsWith(".md")) yield p;
    }
  }
}

// GitHub-style heading slugs
function slugs(file) {
  const out = new Set();
  const counts = new Map();
  let inFence = false;
  for (const line of readFileSync(file, "utf8").split("\n")) {
    if (line.startsWith("```")) inFence = !inFence;
    if (inFence) continue;
    const m = /^#{1,6}\s+(.*)$/.exec(line);
    if (!m) continue;
    let s = m[1].trim().toLowerCase().replace(/[`*_]/g, "").replace(/[^\p{L}\p{N}\s-]/gu, "").replace(/\s/g, "-");
    const n = counts.get(s) ?? 0;
    counts.set(s, n + 1);
    out.add(n ? `${s}-${n}` : s);
  }
  return out;
}

let broken = 0;
let checked = 0;
for (const file of markdownFiles()) {
  const text = readFileSync(file, "utf8").replace(/```[\s\S]*?```/g, "");
  for (const m of text.matchAll(/\]\(([^)\s]+)\)/g)) {
    const href = m[1];
    if (/^(https?:|mailto:|#$)/.test(href)) continue;
    checked++;
    const [path, anchor] = href.split("#");
    const target = path ? resolve(dirname(file), decodeURIComponent(path)) : file;
    if (!existsSync(target)) {
      console.error(`${relative(ROOT, file)}: broken link ${href}`);
      broken++;
      continue;
    }
    if (anchor && target.endsWith(".md") && !slugs(target).has(anchor)) {
      console.error(`${relative(ROOT, file)}: missing anchor #${anchor} in ${relative(ROOT, target)}`);
      broken++;
    }
  }
}
console.log(`${checked} relative links checked, ${broken} broken.`);
process.exit(broken ? 1 : 0);
