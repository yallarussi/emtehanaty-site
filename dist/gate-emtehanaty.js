#!/usr/bin/env node
// Post-deploy gate for emtehanaty.com — run against the LIVE site.
// Self-contained: node built-ins only, no local files, no npm dependencies.
//   node gate-emtehanaty.js                 # run against https://emtehanaty.com
//   node gate-emtehanaty.js --base https://preview.example   # other host
// Exit code 0 = GATE PASS, 1 = GATE FAIL, 2 = error (could not measure).
//
// Baseline that shipped in deploy e357f337 (2026-12-21):
//   857 of 1720 sitemap entries carry <lastmod>; the other 863 are deliberately
//   without one because their source PDF returns 403 and no real date exists.
//   All 1720 sitemap URLs already end in "/" and match canonical. Nothing was
//   changed there and nothing should be.
//
// Hub-page model this gate encodes (measured live 2026-12-21, 197 /g/ pages):
//   A hub page is healthy if it links a paper directly, OR if it links child
//   hub pages that do (e.g. /g/p1/ -> /g/p1/arabic/ -> /w/emt-p1-116543/).
//   A hub with no paper links AND no child hub links is a dead end: FAIL.
//   The three pages the fix targets are enforced exactly, by count, in CHECK 4.

const https = require('https');

const argOf = (name, dflt) => {
  const i = process.argv.indexOf(name);
  return i > -1 && process.argv[i + 1] ? process.argv[i + 1] : dflt;
};
const BASE = argOf('--base', 'https://emtehanaty.com').replace(/\/+$/, '');

const EXPECT = {
  sitemap_urls: 1720,
  with_lastmod: 857,
  hub_pages: 197,
  // Exact paper-link counts these three hub pages must reach after the fix.
  exact_link_counts: [
    ['/g/g1s/', 289],
    ['/g/g2s/', 378],
    ['/g/g1s/integrated-science/', 112],
  ],
  sitemap_sample: 40,
};

const UA = 'yallarussi-seo/1.0 (+site-audit; contact@yallarussi.com)';
const HARD_CAP = 400;
let requests = 0;

function get(url, redirects = 0) {
  return new Promise((resolve, reject) => {
    if (requests++ >= HARD_CAP) return reject(new Error(`request cap ${HARD_CAP} reached`));
    const req = https.get(url, { headers: { 'user-agent': UA, accept: '*/*' } }, (res) => {
      if ([301, 302, 307, 308].includes(res.statusCode) && res.headers.location && redirects < 3) {
        res.resume();
        return get(new URL(res.headers.location, url).href, redirects + 1).then(resolve, reject);
      }
      let body = '';
      res.setEncoding('utf8');
      res.on('data', (c) => { body += c; });
      res.on('end', () => resolve({ status: res.statusCode, headers: res.headers, body }));
    });
    req.on('error', reject);
    req.setTimeout(20000, () => req.destroy(new Error('timeout ' + url)));
  });
}

async function pool(items, n, fn) {
  const out = new Array(items.length);
  let i = 0;
  await Promise.all(Array.from({ length: Math.min(n, items.length) }, async () => {
    while (i < items.length) {
      const k = i++;
      try { out[k] = await fn(items[k]); }
      catch (e) { out[k] = { url: items[k], err: String(e.message || e).slice(0, 60) }; }
    }
  }));
  return out;
}

const pathOf = (u) => { try { return new URL(u).pathname; } catch { return u; } };
const links = (html, selfPath) => {
  const papers = new Set((html.match(/href="[^"]*\/w\/[^"#?]*/g) || []).map((h) => h.slice(6)));
  // Child hub links, excluding the page's own canonical/self link (every hub emits one).
  const children = new Set((html.match(/href="[^"#?]*\/g\/[^"#?]*/g) || [])
    .map((h) => h.slice(6))
    .map((h) => (h.startsWith('http') ? pathOf(h) : h))
    .filter((h) => h.length > 3 && h !== selfPath));
  return { papers: papers.size, children: children.size };
};

(async () => {
  const results = [];
  const record = (n, name, ok, detail) => {
    results.push({ n, name, ok });
    console.log(`${ok ? 'PASS' : 'FAIL'}  CHECK ${n}  ${name}`);
    console.log(`      ${detail}`);
  };
  const warn = (msg) => console.log(`WARN  ${msg}`);

  // ---- CHECK 1: sitemap <lastmod> coverage ---------------------------------
  const sm = await get(BASE + '/sitemap.xml');
  const entries = [...(sm.body || '').matchAll(/<url>([\s\S]*?)<\/url>/g)].map((m) => m[1]);
  const locs = entries.map((e) => (e.match(/<loc>([^<]+)</) || [])[1]).filter(Boolean);
  const withLm = entries.filter((e) => /<lastmod>/.test(e)).length;
  record(1, 'sitemap lastmod coverage',
    sm.status === 200 && locs.length === EXPECT.sitemap_urls && withLm === EXPECT.with_lastmod,
    `sitemap HTTP ${sm.status}; ${locs.length} urls (want ${EXPECT.sitemap_urls}); ` +
    `${withLm} with <lastmod>, ${locs.length - withLm} without ` +
    `(want ${EXPECT.with_lastmod} / ${EXPECT.sitemap_urls - EXPECT.with_lastmod})`);

  // ---- CHECK 2: sitemap URLs resolve 200 + trailing-slash shape -------------
  const step = Math.max(1, Math.floor(locs.length / EXPECT.sitemap_sample));
  const sample = locs.filter((_, i) => i % step === 0).slice(0, EXPECT.sitemap_sample);
  const resolved = await pool(sample, 5, async (u) => ({ url: pathOf(u), status: (await get(u)).status }));
  const bad = resolved.filter((r) => r.status !== 200);
  const noSlash = locs.filter((u) => !pathOf(u).endsWith('/'));
  record(2, 'sitemap urls resolve 200 + trailing-slash shape',
    bad.length === 0 && noSlash.length === 0,
    `${resolved.length - bad.length}/${resolved.length} sampled urls return 200` +
    (bad.length ? ' — ' + bad.slice(0, 6).map((b) => `${b.url} ${b.status}`).join(', ') : '') +
    `; urls not ending in "/": ${noSlash.length}/${locs.length}`);

  // ---- CHECK 3: no dead-end hub page ---------------------------------------
  const hubs = [...new Set(locs.filter((u) => /\/g\/[^/]+\/([^/]+\/)?$/.test(pathOf(u))))];
  const scanned = await pool(hubs, 5, async (u) => {
    const r = await get(u);
    return { url: pathOf(u), status: r.status, ...links(r.body || '', pathOf(u)) };
  });
  const errored = scanned.filter((h) => h.err);
  const deadEnds = scanned.filter((h) => !h.err && h.papers === 0 && h.children === 0).map((h) => h.url);
  const noPapers = scanned.filter((h) => !h.err && h.papers === 0).map((h) => h.url);
  const withPapers = scanned.filter((h) => h.papers > 0).length;
  record(3, 'no dead-end hub page (no paper link and no child hub link)',
    deadEnds.length === 0 && errored.length === 0 && hubs.length === EXPECT.hub_pages,
    `${hubs.length} hub pages (want ${EXPECT.hub_pages}); ${withPapers} link a paper directly; ` +
    `${noPapers.length} link none; dead ends: ${deadEnds.length ? deadEnds.join(' ') : 'none'}` +
    (errored.length ? `; COULD NOT READ: ${errored.map((e) => e.url + ' ' + e.err).join(', ')}` : ''));
  if (noPapers.length) {
    warn(`hub pages with no direct paper link (${noPapers.length}): ${noPapers.join(' ')}`);
    warn('a hub is only a defect if it also has no child hub links — see CHECK 3 detail');
  }

  // ---- CHECK 4: exact paper-link counts on the three repaired hubs ---------
  const targets = EXPECT.exact_link_counts;
  const got = await pool(targets.map((t) => t[0]), 3, async (p) => {
    const r = await get(BASE + p);
    return { url: p, status: r.status, ...links(r.body || '', p) };
  });
  const wrong = got.filter((g, i) => g.err || g.papers !== targets[i][1]);
  record(4, 'exact paper-link counts on repaired hubs', wrong.length === 0,
    got.map((g, i) => g.err ? `${g.url} ERROR ${g.err}`
      : `${g.url} papers=${g.papers} (want ${targets[i][1]}, HTTP ${g.status})`).join('; '));

  // ---- summary -------------------------------------------------------------
  const failed = results.filter((r) => !r.ok);
  console.log('\n' + results.map((r) => `CHECK ${r.n}: ${r.ok ? 'PASS' : 'FAIL'}`).join('  ·  '));
  console.log(`${failed.length ? 'GATE: FAIL' : 'GATE: PASS'}  ` +
    `(${results.length - failed.length}/${results.length} checks, ${requests} requests to ${BASE})`);
  process.exit(failed.length ? 1 : 0);
})().catch((e) => { console.error('GATE: ERROR ' + (e.message || e)); process.exit(2); });
