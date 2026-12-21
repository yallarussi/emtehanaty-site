# emtehanaty.com — build 2026-12-20

This folder is the whole site, ready to deploy as a static site (Cloudflare Pages, direct upload).
Deploy this directory as-is: `index.html` at the root, one folder per URL path, `sitemap.xml` at the root.

What changed versus the live site:

1. NEW: one page per file, at `/w/<id>/` — 1,292 new pages, 141 existing `/w/` pages kept and extended.
   Each page shows the paper's real title, subject, grade, year and type, then the file itself:
   - files on the ministry's Azure storage that are 25 MB or smaller: shown inside the page with
     Google's document viewer, plus a permanent direct link;
   - files on moe.gov.eg: an honest panel saying the ministry's site does not allow framing, plus the
     direct link (the ministry refuses to be framed site-wide — tested on PDFs and on the homepage);
   - files over 25 MB: a panel saying the viewer refuses files that size, plus the direct link.
   Every page also carries related papers from the same subject and a link back to the subject page.
2. CHANGED on 210 hub pages: each file row's title now links to its `/w/` page, and the row button
   reads "اعرض الملف" and goes to that page instead of straight off-site. The ministry link is on the
   `/w/` page, always visible.
3. NEW `sitemap.xml`: 1,676 URLs (384 old + 1,292 new).
4. `new-urls.txt` lists just the new URLs for IndexNow.

Nothing else on the site was touched: all other pages are byte-identical copies of the live site.
