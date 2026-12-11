// Draws the GitHub Stats, Top Languages and Activity Graph cards from live GitHub data.
// Run by .github/workflows/profile-cards.yml, which publishes the SVGs to the "output" branch.
//
//   GITHUB_TOKEN=... node tools/github_stats.mjs <out-dir> [username]
//
// No dependencies (Node 18+). A token with only public access counts public activity;
// add a METRICS_TOKEN secret (classic PAT, read:user + repo) to include private contributions.

import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const OUT = process.argv[2] || "dist";
const USER = process.argv[3] || process.env.GITHUB_USER || process.env.GITHUB_REPOSITORY_OWNER;
const TOKEN = process.env.GITHUB_TOKEN;
if (!USER || !TOKEN) throw new Error("Need a username and GITHUB_TOKEN");

const C = { bg: "#0D1117", border: "#30363D", title: "#E6EDF3", text: "#C9D1D9", muted: "#8B949E", accent: "#58A6FF", grid: "#21262D" };
const FONT = "'Segoe UI',-apple-system,BlinkMacSystemFont,Helvetica,Arial,sans-serif";
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const fmt = (n) => (n >= 1000 ? (n / 1000).toFixed(n >= 10000 ? 0 : 1).replace(/\.0$/, "") + "k" : String(n));

async function gql(query, variables) {
  const r = await fetch("https://api.github.com/graphql", {
    method: "POST",
    headers: { Authorization: `bearer ${TOKEN}`, "Content-Type": "application/json", "User-Agent": "profile-cards" },
    body: JSON.stringify({ query, variables }),
  });
  const j = await r.json();
  if (j.errors) throw new Error(JSON.stringify(j.errors));
  return j.data;
}

// ---------- fetch ----------
const base = await gql(
  `query($u:String!){ user(login:$u){
     name login createdAt followers{totalCount}
     pullRequests{totalCount} issues{totalCount}
     repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST,ISSUE,PULL_REQUEST_REVIEW]){totalCount}
     contributionsCollection{ contributionYears
       contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } } } } }`,
  { u: USER }
);
const u = base.user;

// commits across every contribution year
let commits = 0;
for (const y of u.contributionsCollection.contributionYears) {
  const d = await gql(
    `query($u:String!,$f:DateTime!,$t:DateTime!){ user(login:$u){ contributionsCollection(from:$f,to:$t){
       totalCommitContributions restrictedContributionsCount } } }`,
    { u: USER, f: `${y}-01-01T00:00:00Z`, t: `${y}-12-31T23:59:59Z` }
  );
  commits += d.user.contributionsCollection.totalCommitContributions;
}

// owned repos: stars + languages
let stars = 0, repoCount = 0, cursor = null;
const langs = new Map();
do {
  const d = await gql(
    `query($u:String!,$c:String){ user(login:$u){ repositories(first:100, after:$c, ownerAffiliations:OWNER, isFork:false){
       pageInfo{hasNextPage endCursor}
       nodes{ stargazerCount languages(first:10, orderBy:{field:SIZE,direction:DESC}){ edges{ size node{ name color } } } } } } }`,
    { u: USER, c: cursor }
  );
  const rp = d.user.repositories;
  for (const n of rp.nodes) {
    repoCount++;
    stars += n.stargazerCount;
    for (const e of n.languages.edges) {
      const cur = langs.get(e.node.name) || { size: 0, color: e.node.color || C.muted };
      cur.size += e.size;
      langs.set(e.node.name, cur);
    }
  }
  cursor = rp.pageInfo.hasNextPage ? rp.pageInfo.endCursor : null;
} while (cursor);

const days = u.contributionsCollection.contributionCalendar.weeks.flatMap((w) => w.contributionDays);
mkdirSync(OUT, { recursive: true });

// ---------- shared ----------
const card = (w, h, title, body) =>
  `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(title)}">` +
  `<title>${esc(title)}</title>` +
  `<style>text{font-family:${FONT}}.t{font-size:18px;font-weight:600;fill:${C.title}}.l{font-size:14px;fill:${C.text}}.v{font-size:14px;font-weight:700;fill:${C.title}}.s{font-size:11px;fill:${C.muted}}` +
  `.f{animation:f .5s ease-out backwards}@keyframes f{from{opacity:0}}@media (prefers-reduced-motion:reduce){.f{animation:none}}</style>` +
  `<rect x="0.5" y="0.5" width="${w - 1}" height="${h - 1}" rx="10" fill="${C.bg}" stroke="${C.border}"/>` +
  `<text x="25" y="36" class="t">${esc(title)}</text>${body}</svg>`;

const icon = {
  star: "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.75.75 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z",
  commit: "M11.93 8.5a4.002 4.002 0 0 1-7.86 0H.75a.75.75 0 0 1 0-1.5h3.32a4.002 4.002 0 0 1 7.86 0h3.32a.75.75 0 0 1 0 1.5Zm-1.43-.75a2.5 2.5 0 1 0-5 0 2.5 2.5 0 0 0 5 0Z",
  pr: "M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 0V5.372A2.25 2.25 0 0 1 1.5 3.25Zm5.677-.177L9.573.677A.25.25 0 0 1 10 .854V2.5h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5a1 1 0 0 0-1-1h-1v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354Z",
  issue: "M8 9.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3ZM8 0a8 8 0 1 1 0 16A8 8 0 0 1 8 0ZM1.5 8a6.5 6.5 0 1 0 13 0 6.5 6.5 0 0 0-13 0Z",
  repo: "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z",
  people: "M2 5.5a3.5 3.5 0 1 1 5.898 2.549 5.508 5.508 0 0 1 3.034 4.084.75.75 0 1 1-1.482.235 4 4 0 0 0-7.9 0 .75.75 0 0 1-1.482-.236A5.507 5.507 0 0 1 3.102 8.05 3.493 3.493 0 0 1 2 5.5ZM11 4a3.001 3.001 0 0 1 2.22 5.018 5.01 5.01 0 0 1 2.56 3.012.749.749 0 0 1-.885.954.752.752 0 0 1-.549-.514 3.507 3.507 0 0 0-2.522-2.372.75.75 0 0 1-.574-.73v-.352a.75.75 0 0 1 .416-.672A1.5 1.5 0 0 0 11 5.5.75.75 0 0 1 11 4Zm-5.5-.5a2 2 0 1 0-.001 3.999A2 2 0 0 0 5.5 3.5Z",
};

// ---------- stats card ----------
{
  const rows = [
    ["star", "Total Stars Earned", stars],
    ["commit", "Total Commits", commits],
    ["pr", "Total PRs", u.pullRequests.totalCount],
    ["issue", "Total Issues", u.issues.totalCount],
    ["repo", "Contributed to", u.repositoriesContributedTo.totalCount],
    ["people", "Followers", u.followers.totalCount],
  ];
  const total = u.contributionsCollection.contributionCalendar.totalContributions;
  let body = rows
    .map(([ic, label, val], i) => {
      const y = 68 + i * 25;
      return `<g class="f" style="animation-delay:${150 + i * 120}ms" transform="translate(25,${y})">` +
        `<svg x="0" y="-12" width="16" height="16" viewBox="0 0 16 16"><path d="${icon[ic]}" fill="${C.accent}"/></svg>` +
        `<text x="26" y="0" class="l">${label}:</text><text x="220" y="0" class="v">${fmt(val)}</text></g>`;
    })
    .join("");
  // ring with contributions in the last year
  const R = 44, cx = 380, cy = 110, circ = 2 * Math.PI * R;
  body += `<g class="f" style="animation-delay:200ms"><circle cx="${cx}" cy="${cy}" r="${R}" fill="none" stroke="${C.grid}" stroke-width="7"/>` +
    `<circle cx="${cx}" cy="${cy}" r="${R}" fill="none" stroke="${C.accent}" stroke-width="7" stroke-linecap="round" stroke-dasharray="${circ}" stroke-dashoffset="0" transform="rotate(-90 ${cx} ${cy})">` +
    `<animate attributeName="stroke-dashoffset" from="${circ}" to="0" dur="1s" fill="freeze"/></circle>` +
    `<text x="${cx}" y="${cy + 2}" text-anchor="middle" style="font-size:22px;font-weight:700;fill:${C.title}">${fmt(total)}</text>` +
    `<text x="${cx}" y="${cy + 20}" text-anchor="middle" class="s">contributions</text>` +
    `<text x="${cx}" y="${cy + 70}" text-anchor="middle" class="s">in the last year</text></g>`;
  writeFileSync(join(OUT, "github-stats.svg"), card(495, 225, "GitHub Stats", body));
}

// ---------- top languages card ----------
{
  const top = [...langs.entries()].sort((a, b) => b[1].size - a[1].size).slice(0, 8);
  const sum = top.reduce((s, [, v]) => s + v.size, 0) || 1;
  const W = 360, barW = W - 50;
  let x = 25, bar = "";
  top.forEach(([, v], i) => {
    const w = (v.size / sum) * barW;
    bar += `<rect x="${x}" y="0" width="${w}" height="8" fill="${v.color}"/>`;
    x += w;
  });
  let body = `<mask id="m"><rect x="25" y="0" width="${barW}" height="8" rx="4" fill="#fff"/></mask><g transform="translate(0,55)"><g mask="url(#m)">${bar || `<rect x="25" width="${barW}" height="8" fill="${C.grid}"/>`}</g></g>`;
  top.forEach(([name, v], i) => {
    const col = i % 2, row = Math.floor(i / 2);
    const lx = 25 + col * 165, ly = 92 + row * 25;
    body += `<g class="f" style="animation-delay:${150 + i * 100}ms"><circle cx="${lx + 5}" cy="${ly - 4}" r="5" fill="${v.color}"/>` +
      `<text x="${lx + 16}" y="${ly}" style="font-size:11px;fill:${C.text}">${esc(name)} ${((v.size / sum) * 100).toFixed(1)}%</text></g>`;
  });
  if (!top.length) body += `<text x="25" y="100" class="s">No language data yet</text>`;
  writeFileSync(join(OUT, "top-langs.svg"), card(W, 225, "Most Used Languages", body));
}

// ---------- activity graph (last 31 days) ----------
{
  const last = days.slice(-31);
  const W = 1000, H = 320, L = 60, R = 30, T = 70, B = 60;
  const pw = W - L - R, ph = H - T - B;
  const max = Math.max(4, ...last.map((d) => d.contributionCount));
  const step = Math.ceil(max / 4);
  const top = step * 4;
  const X = (i) => L + (i / (last.length - 1)) * pw;
  const Y = (v) => T + ph - (v / top) * ph;
  let body = "";
  for (let k = 0; k <= 4; k++) {
    const v = k * step, y = Y(v);
    body += `<line x1="${L}" x2="${W - R}" y1="${y}" y2="${y}" stroke="${C.grid}"/><text x="${L - 12}" y="${y + 4}" text-anchor="end" class="s">${v}</text>`;
  }
  last.forEach((d, i) => {
    if (i % 2 === 0) body += `<text x="${X(i)}" y="${H - B + 20}" text-anchor="middle" class="s">${Number(d.date.slice(8))}</text>`;
  });
  const pts = last.map((d, i) => [X(i), Y(d.contributionCount)]);
  const line = pts.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)} ${y.toFixed(1)}`).join("");
  const area = `${line}L${X(last.length - 1)} ${Y(0)}L${X(0)} ${Y(0)}Z`;
  body += `<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${C.accent}" stop-opacity=".35"/><stop offset="1" stop-color="${C.accent}" stop-opacity="0"/></linearGradient>` +
    `<clipPath id="c"><rect x="${L - 6}" y="0" width="${pw + 12}" height="${H}"><animate attributeName="width" from="0" to="${pw + 12}" dur="1.4s" fill="freeze"/></rect></clipPath></defs>` +
    `<g clip-path="url(#c)"><path d="${area}" fill="url(#g)"/><path d="${line}" fill="none" stroke="${C.accent}" stroke-width="2.5" stroke-linejoin="round"/>` +
    pts.map(([x, y], i) => `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="4" fill="${C.title}"><title>${last[i].date}: ${last[i].contributionCount}</title></circle>`).join("") +
    `</g><text x="${L + pw / 2}" y="${H - 14}" text-anchor="middle" class="s">Days</text>` +
    `<text x="18" y="${T + ph / 2}" text-anchor="middle" class="s" transform="rotate(-90 18 ${T + ph / 2})">Contributions</text>`;
  writeFileSync(join(OUT, "activity-graph.svg"), card(W, H, "Contribution Activity · last 31 days", body));
}

console.log(`cards written to ${OUT} for ${USER}: stars=${stars} commits=${commits} repos=${repoCount} langs=${langs.size}`);
