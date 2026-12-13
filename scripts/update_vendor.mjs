// D-5: cytoscape (und seit W31 marked) aus node_modules (package.json, via npm/Dependabot gepflegt)
// ins vendor-Verzeichnis kopieren und den SHA-256-Hash in THIRD_PARTY.md eintragen.
// Aufruf: npm run update:vendor
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";

const repo = path.resolve(new URL("..", import.meta.url).pathname);
const thirdParty = path.join(repo, "THIRD_PARTY.md");

const VENDOR = [
  {
    name: "cytoscape",
    src: ["node_modules", "cytoscape", "dist", "cytoscape.min.js"],
    dst: ["app", "static", "vendor", "cytoscape.min.js"],
    label: "Cytoscape.js",
    license: "MIT, Copyright (c) 2016-2026 The Cytoscape Consortium",
    url: "https://github.com/cytoscape/cytoscape.js",
    rowRe: /\| Cytoscape\.js \|[^|]*\|[^|]*\|[^|]*\|[^|]*\|/,
  },
  {
    name: "marked",
    src: ["node_modules", "marked", "lib", "marked.umd.js"],
    dst: ["app", "static", "vendor", "marked.umd.js"],
    label: "marked",
    license: "MIT, Copyright (c) 2011-2026 Marked contributors",
    url: "https://github.com/markedjs/marked",
    rowRe: /\| marked \|[^|]*\|[^|]*\|[^|]*\|[^|]*\|/,
  },
];

if (!fs.existsSync(path.join(repo, "node_modules"))) {
  console.error("node_modules fehlt - zuerst `npm install` ausfuehren");
  process.exit(1);
}

let md = fs.readFileSync(thirdParty, "utf8");
for (const v of VENDOR) {
  const src = path.join(repo, ...v.src);
  const dst = path.join(repo, ...v.dst);
  if (!fs.existsSync(src)) {
    console.error(`${v.name} fehlt in node_modules - zuerst \`npm install\` ausfuehren`);
    process.exit(1);
  }
  const pkg = JSON.parse(fs.readFileSync(path.join(repo, "node_modules", v.name, "package.json"), "utf8"));
  const code = fs.readFileSync(src, "utf8");
  fs.writeFileSync(dst, code);
  const sha = crypto.createHash("sha256").update(code).digest("hex");
  const row = `| ${v.label} | ${pkg.version} (sha256:${sha.slice(0, 16)}…) | \`${v.dst.join("/")}\` | ${v.license} | <${v.url}> – Version und Hash per \`npm run update:vendor\` gepflegt |`;
  if (v.rowRe.test(md)) {
    md = md.replace(v.rowRe, row);
  } else {
    md = md.replace(/(\n\| Cytoscape\.js \|[^\n]*\|)/, `$1\n${row}`);
  }
  console.log(`${v.name} ${pkg.version} -> ${v.dst.join("/")} (sha256:${sha})`);
}
fs.writeFileSync(thirdParty, md);
