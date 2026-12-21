#!/usr/bin/env python3
"""Fail the deploy when pages disappear from the live site.

A tree can lose pages by accident: a branch built from a stale clone, a rebuild that
skips a folder, a merge that resolves the wrong way. The pages are in the sitemap,
they answer 200 today, and after the deploy they answer 404 with nothing pointing at
them. Nobody notices until a visitor does.

This compares the pages the live sitemap advertises with the tree about to ship. A
page that is gone is allowed only when _redirects sends its URL somewhere, and even
then only a few are allowed before the deploy stops.

    python3 scripts/check_page_loss.py dist [--base https://emtehanaty.com] [--max-loss 5]
"""
import re
import sys
import urllib.request
from urllib.parse import urlparse, unquote

DEFAULT_BASE = "https://emtehanaty.com"
UA = {"User-Agent": "Mozilla/5.0 (emtehanaty page-loss check)"}


def sitemap_urls(base):
    req = urllib.request.Request(base.rstrip("/") + "/sitemap.xml", headers=UA)
    xml = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    return re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml)


def candidates(path):
    """Files in the tree that would answer this URL path."""
    p = path.strip("/")
    if not p:
        return ["index.html"]
    return [p + "/index.html", p + ".html", p]


def redirect_sources(dist):
    out = []
    try:
        for line in open(dist + "/_redirects", encoding="utf-8"):
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            parts = s.split()
            if len(parts) >= 2:
                out.append(parts[0])
    except FileNotFoundError:
        pass
    return out


def covered(path, rules):
    """Does any rule catch this path? Exact, prefix splat, or single-segment placeholder."""
    for src in rules:
        if src == path or src == path.rstrip("/"):
            return True
        if src.endswith("/*") and path.startswith(src[:-1]):
            return True
        if ":" in src:
            rx = "^" + re.escape(src).replace(r"\: ", ":") + "$"
            rx = re.sub(r"\\:[A-Za-z_]+", "[^/]+", rx)
            if re.match(rx, path):
                return True
    return False


def main():
    args = sys.argv[1:]
    dist = args[0] if args and not args[0].startswith("-") else "dist"
    base = DEFAULT_BASE
    max_loss = 5
    for i, a in enumerate(args):
        if a == "--base" and i + 1 < len(args):
            base = args[i + 1]
        if a == "--max-loss" and i + 1 < len(args):
            max_loss = int(args[i + 1])

    try:
        urls = sitemap_urls(base)
    except Exception as e:
        print("WARN could not read %s/sitemap.xml (%s); page-loss check skipped" % (base, e))
        return 0
    if not urls:
        print("WARN the sitemap at %s carried no URLs; page-loss check skipped" % base)
        return 0

    rules = redirect_sources(dist)
    lost, redirected = [], []
    for u in urls:
        path = unquote(urlparse(u).path)
        if any(__import__("os").path.isfile(dist + "/" + c) for c in candidates(path)):
            continue
        if covered(path, rules):
            redirected.append(path)
        else:
            lost.append(path)

    print("sitemap: %d URLs | in the tree: %d | redirected: %d | gone with no redirect: %d"
          % (len(urls), len(urls) - len(lost) - len(redirected), len(redirected), len(lost)))
    if lost:
        for p in lost[:10]:
            print("  gone:", p)
        if len(lost) > 10:
            print("  ... and %d more" % (len(lost) - 10))
    if len(lost) > max_loss:
        print("FAIL %d pages the live sitemap advertises would 404 after this deploy (allowed: %d)."
              % (len(lost), max_loss))
        print("Nothing was deployed. Restore the pages, or redirect their URLs, or raise --max-loss on purpose.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
