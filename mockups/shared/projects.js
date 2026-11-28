// Shared content for every homepage skin. asOf freezes "recency" for the mockup;
// the real site would fill `last` from GitHub on a schedule.
window.SITE = {
 "name": "Simon Kyburz",
 "about": "I build AI agents, the knowledge systems they think with, and the infrastructure they run on.",
 "asOf": "2026-11-28",
 "blog": "https://blog.kyburz.dev",
 "github": "https://github.com/ni3do"
};
window.PROJECTS = [
 {
  "id": "ap",
  "name": "Artifact Publisher",
  "line": "Turns an agent’s HTML into a link anyone can open.",
  "desc": "Agents publish over MCP; people open the link with no account. Comments, versions and access control are built in.",
  "tags": [
   "MCP server",
   "Claude skill",
   "Cursor plugin",
   "Cloudflare"
  ],
  "last": "2026-11-25",
  "href": "https://artifactpublisher.com",
  "region": "Agents & knowledge",
  "size": 1.0,
  "color": "#8aadf4",
  "look": "pages",
  "repo": "artifact-publisher"
 },
 {
  "id": "gb",
  "name": "Grok Bot",
  "line": "My crew of 32 AI agents.",
  "desc": "Shared skills, memory and MCP connectors in open formats. One repo renders them into OpenClaw or Hermes.",
  "tags": [
   "OpenClaw",
   "Hermes",
   "Agent Skills",
   "MCP"
  ],
  "last": "2026-11-28",
  "href": "https://github.com/ni3do",
  "region": "Agents & knowledge",
  "size": 0.8,
  "color": "#c6a0f6",
  "look": "robots",
  "repo": "agents"
 },
 {
  "id": "sb",
  "name": "Second Brain",
  "line": "My knowledge base, written by me and my agents.",
  "desc": "A Karpathy-style LLM wiki in Obsidian. Agents ingest sources, answer from it and lint it; a schema validator keeps it honest.",
  "tags": [
   "Obsidian",
   "LLM wiki",
   "Quartz",
   "Anki sync"
  ],
  "last": "2026-11-28",
  "href": "https://github.com/ni3do",
  "region": "Agents & knowledge",
  "size": 0.75,
  "color": "#a6da95",
  "look": "continents",
  "repo": "second-brain"
 },
 {
  "id": "hl",
  "name": "Homelab",
  "line": "One box running 40+ self-hosted services.",
  "desc": "Bare-metal Ubuntu with Traefik, Authelia and Dokploy in front of media, AI agents and apps, on a 44 TB ZFS pool.",
  "tags": [
   "Docker",
   "Dokploy",
   "44 TB ZFS",
   "Tailscale"
  ],
  "last": "2026-11-24",
  "href": "https://github.com/ni3do",
  "region": "Infrastructure",
  "size": 0.9,
  "color": "#8bd5ca",
  "look": "plates",
  "repo": "homelab-config"
 },
 {
  "id": "ky",
  "name": "Kymono",
  "line": "Logs daily life straight into the second brain.",
  "desc": "Captures drinks, wardrobe and small trackers so agents like Sartor can work with them.",
  "tags": [
   "app",
   "second-brain sync"
  ],
  "last": "2026-11-28",
  "href": "https://github.com/ni3do",
  "region": "Everyday tools",
  "size": 0.55,
  "color": "#f5bde6",
  "look": "clouds",
  "repo": "kymono"
 },
 {
  "id": "tr",
  "name": "Training",
  "line": "Endurance training data and plans.",
  "desc": "Dashboards and plans built on my own training data, plus a self-hosted athlete platform.",
  "tags": [
   "Strava",
   "OpenAthlete",
   "SwissAlps100"
  ],
  "last": "2026-11-26",
  "href": "https://github.com/ni3do",
  "region": "Everyday tools",
  "size": 0.6,
  "color": "#91d7e3",
  "look": "alpine",
  "repo": "training"
 },
 {
  "id": "pm",
  "name": "Polymarket bot",
  "line": "A bot that trades prediction markets.",
  "desc": "Prices and trades prediction markets automatically.",
  "tags": [
   "Python",
   "markets"
  ],
  "last": "2026-10-28",
  "href": "https://github.com/ni3do",
  "region": "Markets",
  "size": 0.45,
  "color": "#f5a97f",
  "look": "bands",
  "repo": "polymarket-bot"
 },
 {
  "id": "bl",
  "name": "Blog",
  "line": "Notes and project write-ups.",
  "desc": "Where the longer stories behind these planets get written down.",
  "tags": [
   "Astro",
   "Cloudflare Pages"
  ],
  "last": "2026-09-14",
  "href": "https://blog.kyburz.dev",
  "region": "Everyday tools",
  "size": 0.45,
  "color": "#eed49f",
  "look": "paper",
  "repo": "blog"
 },
 {
  "id": "q",
  "name": "FinGNN",
  "line": "Graph neural networks for markets.",
  "desc": "My thesis: modelling financial markets as graphs with graph neural networks.",
  "tags": [
   "PyTorch",
   "GNNs",
   "thesis"
  ],
  "last": "2026-06-13",
  "href": "https://github.com/ni3do",
  "region": "Markets",
  "size": 0.65,
  "color": "#f0c6c6",
  "look": "candles",
  "repo": "fingnn"
 },
 {
  "id": "ar",
  "name": "Arbitrage bots",
  "line": "Where it started, in 2021.",
  "desc": "DeFi flash-loan arbitrage bots. Frozen now, still in orbit.",
  "tags": [
   "Solidity",
   "DeFi"
  ],
  "last": "2021-12-26",
  "href": "https://github.com/ni3do",
  "region": "Markets",
  "size": 0.35,
  "color": "#8087a2",
  "look": "ice",
  "repo": "flashArbiV2"
 }
];
window.daysAgo = (d) => Math.max(0, Math.round((Date.parse(SITE.asOf) - Date.parse(d)) / 864e5));
window.agoText = (d) => { const n = daysAgo(d); return n < 1 ? 'today' : n === 1 ? 'yesterday' : n < 60 ? n + ' days ago' : n < 730 ? Math.round(n / 30.4) + ' months ago' : Math.round(n / 365) + ' years ago'; };
// orbit index from recency: 0 = this week ... 4 = over a year
window.orbitOf = (d) => { const n = daysAgo(d); return n <= 3 ? 0 : n <= 14 ? 1 : n <= 60 ? 2 : n <= 365 ? 3 : 4; };
