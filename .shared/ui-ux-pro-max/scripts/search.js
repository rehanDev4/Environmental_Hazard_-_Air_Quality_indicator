#!/usr/bin/env node
/**
 * UI/UX Pro Max Search (Node) — BM25 over CSV design databases.
 * Usage: node search.js "<query>" [--domain <domain>] [--stack <stack>] [-n 3]
 */
const fs = require("fs");
const path = require("path");

const DATA_DIR = path.join(__dirname, "..", "data");
const MAX_RESULTS = 3;

const CSV_CONFIG = {
  style: {
    file: "styles.csv",
    searchCols: ["Style Category", "Keywords", "Best For", "Type"],
    outputCols: [
      "Style Category", "Type", "Keywords", "Primary Colors", "Effects & Animation",
      "Best For", "Performance", "Accessibility", "Framework Compatibility", "Complexity",
    ],
  },
  prompt: {
    file: "prompts.csv",
    searchCols: ["Style Category", "AI Prompt Keywords (Copy-Paste Ready)", "CSS/Technical Keywords"],
    outputCols: [
      "Style Category", "AI Prompt Keywords (Copy-Paste Ready)",
      "CSS/Technical Keywords", "Implementation Checklist",
    ],
  },
  color: {
    file: "colors.csv",
    searchCols: ["Product Type", "Keywords", "Notes"],
    outputCols: [
      "Product Type", "Keywords", "Primary (Hex)", "Secondary (Hex)", "CTA (Hex)",
      "Background (Hex)", "Text (Hex)", "Border (Hex)", "Notes",
    ],
  },
  chart: {
    file: "charts.csv",
    searchCols: ["Data Type", "Keywords", "Best Chart Type", "Accessibility Notes"],
    outputCols: [
      "Data Type", "Keywords", "Best Chart Type", "Secondary Options", "Color Guidance",
      "Accessibility Notes", "Library Recommendation", "Interactive Level",
    ],
  },
  landing: {
    file: "landing.csv",
    searchCols: ["Pattern Name", "Keywords", "Conversion Optimization", "Section Order"],
    outputCols: [
      "Pattern Name", "Keywords", "Section Order", "Primary CTA Placement",
      "Color Strategy", "Conversion Optimization",
    ],
  },
  product: {
    file: "products.csv",
    searchCols: ["Product Type", "Keywords", "Primary Style Recommendation", "Key Considerations"],
    outputCols: [
      "Product Type", "Keywords", "Primary Style Recommendation", "Secondary Styles",
      "Landing Page Pattern", "Dashboard Style (if applicable)", "Color Palette Focus",
    ],
  },
  ux: {
    file: "ux-guidelines.csv",
    searchCols: ["Category", "Issue", "Description", "Platform"],
    outputCols: [
      "Category", "Issue", "Platform", "Description", "Do", "Don't",
      "Code Example Good", "Code Example Bad", "Severity",
    ],
  },
  typography: {
    file: "typography.csv",
    searchCols: ["Font Pairing Name", "Category", "Mood/Style Keywords", "Best For", "Heading Font", "Body Font"],
    outputCols: [
      "Font Pairing Name", "Category", "Heading Font", "Body Font", "Mood/Style Keywords",
      "Best For", "Google Fonts URL", "CSS Import", "Tailwind Config", "Notes",
    ],
  },
};

const STACK_FILES = {
  "html-tailwind": "stacks/html-tailwind.csv",
  react: "stacks/react.csv",
  nextjs: "stacks/nextjs.csv",
  vue: "stacks/vue.csv",
  svelte: "stacks/svelte.csv",
  swiftui: "stacks/swiftui.csv",
  "react-native": "stacks/react-native.csv",
  flutter: "stacks/flutter.csv",
};

const STACK_SEARCH = ["Category", "Guideline", "Description", "Do", "Don't"];
const STACK_OUTPUT = [
  "Category", "Guideline", "Description", "Do", "Don't",
  "Code Good", "Code Bad", "Severity", "Docs URL",
];

function parseCsv(text) {
  const rows = [];
  let row = [];
  let field = "";
  let inQuotes = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    const next = text[i + 1];
    if (inQuotes) {
      if (c === '"' && next === '"') {
        field += '"';
        i++;
      } else if (c === '"') {
        inQuotes = false;
      } else {
        field += c;
      }
    } else if (c === '"') {
      inQuotes = true;
    } else if (c === ",") {
      row.push(field);
      field = "";
    } else if (c === "\n" || c === "\r") {
      if (c === "\r" && next === "\n") i++;
      row.push(field);
      if (row.some((v) => v.trim() !== "")) rows.push(row);
      row = [];
      field = "";
    } else {
      field += c;
    }
  }
  if (field.length || row.length) {
    row.push(field);
    if (row.some((v) => v.trim() !== "")) rows.push(row);
  }
  if (!rows.length) return [];
  const headers = rows[0].map((h) => h.trim());
  return rows.slice(1).map((cols) => {
    const obj = {};
    headers.forEach((h, idx) => {
      obj[h] = (cols[idx] ?? "").trim();
    });
    return obj;
  });
}

function tokenize(text) {
  return String(text)
    .toLowerCase()
    .replace(/[^\w\s]/g, " ")
    .split(/\s+/)
    .filter((w) => w.length > 2);
}

class BM25 {
  constructor(k1 = 1.5, b = 0.75) {
    this.k1 = k1;
    this.b = b;
    this.corpus = [];
    this.docLengths = [];
    this.avgdl = 0;
    this.idf = {};
    this.docFreqs = {};
    this.N = 0;
  }

  fit(documents) {
    this.corpus = documents.map(tokenize);
    this.N = this.corpus.length;
    if (!this.N) return;
    this.docLengths = this.corpus.map((d) => d.length);
    this.avgdl = this.docLengths.reduce((a, b) => a + b, 0) / this.N;
    this.docFreqs = {};
    for (const doc of this.corpus) {
      const seen = new Set();
      for (const word of doc) {
        if (!seen.has(word)) {
          this.docFreqs[word] = (this.docFreqs[word] || 0) + 1;
          seen.add(word);
        }
      }
    }
    this.idf = {};
    for (const [word, freq] of Object.entries(this.docFreqs)) {
      this.idf[word] = Math.log((this.N - freq + 0.5) / (freq + 0.5) + 1);
    }
  }

  score(query) {
    const q = tokenize(query);
    return this.corpus.map((doc, i) => {
      let s = 0;
      const dl = this.docLengths[i];
      const tfMap = {};
      for (const w of doc) tfMap[w] = (tfMap[w] || 0) + 1;
      for (const term of q) {
        const tf = tfMap[term] || 0;
        if (!tf) continue;
        const idf = this.idf[term] || 0;
        const denom = tf + this.k1 * (1 - this.b + (this.b * dl) / this.avgdl);
        s += (idf * (tf * (this.k1 + 1))) / denom;
      }
      return s;
    });
  }
}

function searchRows(rows, query, searchCols, outputCols, maxResults) {
  const docs = rows.map((r) => searchCols.map((c) => r[c] || "").join(" "));
  const bm25 = new BM25();
  bm25.fit(docs);
  const scores = bm25.score(query);
  return scores
    .map((score, i) => ({ score, row: rows[i] }))
    .filter((x) => x.score > 0)
    .sort((a, b) => b.score - a.score)
    .slice(0, maxResults)
    .map(({ row }) => {
      const out = {};
      for (const col of outputCols) {
        if (row[col] !== undefined) out[col] = row[col];
      }
      return out;
    });
}

function loadCsv(rel) {
  const file = path.join(DATA_DIR, rel);
  if (!fs.existsSync(file)) throw new Error(`Missing data file: ${rel}`);
  return parseCsv(fs.readFileSync(file, "utf8"));
}

function formatOutput({ domain, stack, query, file, results }) {
  const lines = [];
  if (stack) {
    lines.push("## UI Pro Max Stack Guidelines");
    lines.push(`**Stack:** ${stack} | **Query:** ${query}`);
  } else {
    lines.push("## UI Pro Max Search Results");
    lines.push(`**Domain:** ${domain} | **Query:** ${query}`);
  }
  lines.push(`**Source:** ${file} | **Found:** ${results.length} results\n`);
  results.forEach((row, i) => {
    lines.push(`### Result ${i + 1}`);
    for (const [k, v] of Object.entries(row)) {
      let s = String(v);
      if (s.length > 300) s = s.slice(0, 300) + "...";
      lines.push(`- **${k}:** ${s}`);
    }
    lines.push("");
  });
  return lines.join("\n");
}

function parseArgs(argv) {
  const args = { query: null, domain: null, stack: null, maxResults: MAX_RESULTS, json: false };
  const rest = [...argv];
  while (rest.length) {
    const a = rest.shift();
    if (a === "--domain" || a === "-d") args.domain = rest.shift();
    else if (a === "--stack" || a === "-s") args.stack = rest.shift();
    else if (a === "--max-results" || a === "-n") args.maxResults = Number(rest.shift());
    else if (a === "--json") args.json = true;
    else if (!a.startsWith("-") && args.query == null) args.query = a;
  }
  return args;
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  if (!args.query) {
    console.error('Usage: node search.js "<query>" [--domain <domain>] [--stack <stack>] [-n 3]');
    process.exit(1);
  }

  let payload;
  if (args.stack) {
    const file = STACK_FILES[args.stack];
    if (!file) {
      console.error(`Unknown stack. Choose: ${Object.keys(STACK_FILES).join(", ")}`);
      process.exit(1);
    }
    const rows = loadCsv(file);
    payload = {
      stack: args.stack,
      query: args.query,
      file,
      results: searchRows(rows, args.query, STACK_SEARCH, STACK_OUTPUT, args.maxResults),
      count: 0,
    };
    payload.count = payload.results.length;
  } else {
    const domain = args.domain || "style";
    const cfg = CSV_CONFIG[domain];
    if (!cfg) {
      console.error(`Unknown domain. Choose: ${Object.keys(CSV_CONFIG).join(", ")}`);
      process.exit(1);
    }
    const rows = loadCsv(cfg.file);
    payload = {
      domain,
      query: args.query,
      file: cfg.file,
      results: searchRows(rows, args.query, cfg.searchCols, cfg.outputCols, args.maxResults),
      count: 0,
    };
    payload.count = payload.results.length;
  }

  if (args.json) console.log(JSON.stringify(payload, null, 2));
  else console.log(formatOutput(payload));
}

main();
