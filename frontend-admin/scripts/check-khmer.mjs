// Lists English interface strings that have no Khmer entry in src/lib/locales/km.json.
// Run: node scripts/check-khmer.mjs   (exit code 1 when something is missing)
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";

const walk = (d) => readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(join(d, e.name)) : /\.tsx?$/.test(e.name) ? [join(d, e.name)] : []));
const km = JSON.parse(readFileSync("src/lib/locales/km.json", "utf8"));
const humanize = (c) => { const s = c.replaceAll("_", " ").toLowerCase(); return s[0].toUpperCase() + s.slice(1); };
const str = String.raw`"((?:[^"\\]|\\.)+)"`;
const used = new Set();
for (const f of walk("src")) {
  const src = readFileSync(f, "utf8");
  for (const re of [String.raw`\btr\(\s*${str}`, String.raw`\b(?:label|title|purpose|hint|note|text|role):\s*${str}`, String.raw`\b(?:title|subtitle|label|note|submitLabel|description|empty|placeholder)=${str}`])
    for (const m of src.matchAll(new RegExp(re, "g"))) used.add(m[1]);
  for (const m of src.matchAll(/(?:opts|status)\(((?:"[A-Z_]+",?\s*)+)\)/g)) for (const c of m[1].matchAll(/"([A-Z_]+)"/g)) { used.add(humanize(c[1])); used.add(c[1]); }
  const provinces = src.match(/PROVINCES = \[([\s\S]*?)\]/);
  if (provinces) for (const m of provinces[1].matchAll(/"([^"]+)"/g)) used.add(m[1]);
}
const has = (s) => s in km || s.trim().toUpperCase().replace(/\s+/g, "_") in km;
const missing = [...used].filter((s) => /[A-Za-z]{2}/.test(s) && !has(s)).sort();
console.log(missing.join("\n"));
console.error(`${missing.length} of ${used.size} strings have no Khmer entry`);
process.exit(missing.length ? 1 : 0);
