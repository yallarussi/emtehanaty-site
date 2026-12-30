#!/usr/bin/env python3
"""check_w_orphans.py — مقارنة الـsitemap والفهرس وصفحات الصفوف على emtehanaty.com

بيطلع الأربعة أرقام اللي بنتابعها كل يوم:
  total_urls            عدد روابط الـsitemap
  w_in_sitemap          عدد صفحات /w/ في الـsitemap
  w_in_index            عدد صفحات /w/ في search-index.json
  linked_not_in_sitemap /w/ موصولة من /g/<صف>/ ومش في الـsitemap   ← لازم ٠
  not_listed_on_hub     /w/ في الـsitemap ومش موصولة من صفحة صفّها (/g/)  ← معلومة مش بوابة
  orphan_any            /w/ مفيش أي لينك داخل جاي عليها من أي صفحة        ← لازم ٠ (في --full)

الرقمين مختلفين وكل واحد بيقيس حاجة تانية، متتلخبطش:
  not_listed_on_hub  بيعدّ اللينك من صفحات /g/ بس (صفحات الصفوف). الرقم ده مش عيب:
                     /g/g3s/ عندها ٥٣٢ ورقة، وعرضهم كلهم في صفحة واحدة بيعمل صفحة ٣٠٠ كيلو،
                     فالصفحة بتعرض الأحدث وبتوصل لصفحات المواد. معلومة، مش بوابة.
  orphan_any         بيعدّ اللينك من أي صفحة على الموقع (زحف كامل). ده الرقم اللي في
                     gate_internal_links ولازم يبقى ٠. اتسمى قبل كده orphan_w.
  (٢٥ ديسمبر ٢٠٢٦: orphan_any = ٠ · not_listed_on_hub = ١٤٧١ — الاتنين صح ومش متعارضين.)
  non200                روابط الـsitemap اللي مش ٢٠٠ من غير تحويل   ← لازم ٠

الاستخدام:
  python3 check_w_orphans.py                 # نص
  python3 check_w_orphans.py --json          # JSON
  python3 check_w_orphans.py --json --strict # exit 1 لو linked_not_in_sitemap>0 أو non200>0
"""
import argparse, json, os, re, sys, time, urllib.parse, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

UA = "Mozilla/5.0 (compatible; emtehanaty-audit/1.0)"


def get(url, timeout=20):
    url = enc(url)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8", "ignore")
    except Exception as e:
        # رابط ميت أو تحويل لـ٤٠٤ — مايوقفش الفحص، بيتسجل في non200
        return f"__ERR__{e}"


def enc(url):
    """المسار العربي لازم يتبعت مُرمّز. الرابط الخام بيرجع ٤٠٠ من الحافة،
    وده كان بيتسجل «مش ٢٠٠» على ٥ صفحات سليمة في عيّنة اللايف."""
    # safe="/%" ضروري: روابط الـsitemap مُرمّزة أصلًا، وquote بلا safe بترمّز الـ%
    # تاني (%D8 → %25D8) فالصفحة السليمة بترجع ٤٠٤. ده كان بيسجّل ٥ صفحات سليمة
    # «مش ٢٠٠» في كل فحص يومي.
    p = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit((p.scheme, p.netloc, urllib.parse.quote(p.path, safe="/%"), p.query, ''))


def head_status(url, timeout=12):
    """الحالة من غير تتبع تحويلات — ٣٠١ مش ٢٠٠."""
    url = enc(url)
    req = urllib.request.Request(url, headers={"User-Agent": UA}, method="HEAD")

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None

    op = urllib.request.build_opener(NoRedirect)
    try:
        with op.open(req, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return 0


# ── الوضع المحلي ─────────────────────────────────────────────────────────────
# الحقيقة اللي بنقيسها موجودة في الشجرة اللي اترفعت: نفس الـsitemap، نفس الفهرس،
# نفس اللينكات. الزحف على الدومين كان بيعيد قراءة اللي عندنا ٢٧٦٤ مرة في اللفة —
# ١٢٣ ألف طلب في اليوم على موقع بياخد ٤ زوار، وده بيخلي التحليلات عمياء.
# فالتعداد بقى محلي، واللايف بيتقاس بعيّنة ٤٠ صفحة (العيّنة بتلقط العيب البنيوي).

def url_to_file(root, url, base):
    path = url[len(base):] if url.startswith(base) else url
    path = urllib.parse.unquote(path.split('?')[0].split('#')[0])
    cand = [os.path.join(root, path.lstrip('/'))]
    if path.endswith('/') or path == '':
        cand = [os.path.join(root, path.lstrip('/'), 'index.html')]
    else:
        cand += [cand[0] + '.html', os.path.join(cand[0], 'index.html')]
    for c in cand:
        if os.path.isfile(c):
            return c
    return None


def local_audit(root, base, sample_live=40, threads=12, timeout=12):
    sm = open(os.path.join(root, 'sitemap.xml'), encoding='utf-8').read()
    urls = re.findall(r'<loc>(.*?)</loc>', sm)
    idx = json.load(open(os.path.join(root, 'assets/data/search-index.json'), encoding='utf-8'))
    smw = set(re.findall(rf'<loc>{re.escape(base)}(/w/[^<]+)</loc>', sm))
    idxw = set()
    for e in idx:
        m = re.match(r'^(/w/[^/]+/?)$', (e.get('p') or ''))
        if m:
            idxw.add(m.group(1))
    hubs = [u for u in urls if re.search(r'/g/[^/]+(/[^/]+)?/?$', u)]

    linked = set()
    incoming = {}
    files = []
    for dp, _, fn in os.walk(root):
        for f in fn:
            if f.endswith('.html'):
                files.append(os.path.join(dp, f))
    for f in files:
        try:
            h = open(f, encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        outs = set(re.findall(r'href="(/w/[^"]+)"', h))
        rel = '/' + os.path.relpath(f, root).replace(os.sep, '/')
        rel = rel[:-len('index.html')] if rel.endswith('index.html') else rel[:-len('.html')]
        for o in outs:
            incoming.setdefault(o, set()).add(rel)
        if re.search(r'^/g/[^/]+(/[^/]+)?/?$', rel):
            linked |= outs

    missing_files = [u for u in urls if url_to_file(root, u, base) is None]
    wurls = [u for u in urls if '/w/' in u]
    orphan = sorted(u[len(base):] for u in wurls
                    if not incoming.get(u[len(base):]) and not incoming.get(u[len(base):].rstrip('/') + '/'))

    live = {'sampled': 0, 'non200': []}
    if sample_live:
        step = max(1, len(urls) // sample_live)
        pick = urls[::step][:sample_live]
        with ThreadPoolExecutor(max_workers=threads) as ex:
            res = list(ex.map(lambda u: (u, head_status(u, timeout=timeout)), pick))
        live = {'sampled': len(pick), 'non200': [{'url': u, 'status': s} for u, s in res if s != 200]}

    return {
        'measured_at': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
        'mode': 'local',
        'base': base,
        'total_urls': len(urls),
        'w_in_sitemap': len(smw),
        'w_in_index': len(idxw),
        'hubs': len(hubs),
        'linked_not_in_sitemap': len(sorted(linked - smw)),
        'linked_not_in_sitemap_list': sorted(linked - smw),
        'not_listed_on_hub': len(sorted(smw - linked)),
        'non200': len(missing_files),
        'non200_list': [{'url': u, 'status': 'no file in dist'} for u in missing_files[:50]],
        'full': {'crawled': len(files), 'crawled_w': len(wurls), 'orphan_any': len(orphan),
                 'orphan_any_list': [base + o for o in orphan[:50]]},
        'live_sample': live,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://emtehanaty.com")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--skip-status", action="store_true", help="متفحصش حالات الروابط (أسرع)")
    ap.add_argument("--full", action="store_true", help="ازحف كل الصفحات وابنِ جراف اللينكات (دقايق)")
    ap.add_argument("--limit", type=int, default=0, help="اختبر على أول N صفحة بس (للتجربة)")
    ap.add_argument("--threads", type=int, default=12)
    ap.add_argument("--live", action="store_true",
                    help="الوضع القديم: ازحف الدومين كله. ممنوع من ٣٠ ديسمبر — بيضيف عشرين ألف طلب في اليوم على الموقع")

    ap.add_argument("--dist", default="dist", help="الشجرة اللي بتتقاس (الوضع المحلي)")
    ap.add_argument("--sample-live", type=int, default=40, help="عدد صفحات اللايف في العيّنة (0 = بدون)")
    ap.add_argument("--sitemap-file", default="", help="قايمة الـsitemap من ملف محلي (اللي اترفع دلوقتي) بدل اللايف — الدومين بيتأخر عن الـpreview")
    args = ap.parse_args()

    cb = int(time.time())
    base = args.base.rstrip("/")
    if args.live and os.environ.get("ALLOW_LIVE_CRAWL") != "1":
        print("FAIL: الزحف الكامل للدومين ممنوع (٣٠ ديسمبر ٢٠٢٦).\n"
              "  السبب: emtehanaty-audit عمل ٢٠٬٦٩٠ طلب في يوم ٢٩ ديسمبر — ٨٠٪ من طلبات الموقع.\n"
              "  البديل: شغّل من غير --live — بيفحص dist محليًا وبيسأل ٤٠ صفحة لايف بس.\n"
              "  لو محتاج الزحف فعلًا: ALLOW_LIVE_CRAWL=1 وقول ليه في التقرير.")
        return 2
    if not args.live:
        out = local_audit(args.dist, base, sample_live=args.sample_live, threads=args.threads)
        if args.json:
            print(json.dumps(out, ensure_ascii=False, indent=1))
        else:
            print(f"قياس محلي {out['measured_at']} — {args.dist} (شبكة: {out['live_sample']['sampled']} صفحة عيّنة)")
            print(f"  sitemap: {out['total_urls']} · /w/ في الـsitemap: {out['w_in_sitemap']} · /w/ في الفهرس: {out['w_in_index']}")
            print(f"  موصولة-ومش-في-الـsitemap: {out['linked_not_in_sitemap']}   ← لازم ٠")
            print(f"  مش-موصولة-من-صفحة-الصف: {out['not_listed_on_hub']}")
            print(f"  روابط مش ٢٠٠ (ملف ناقص في dist): {out['non200']}")
            print(f"  [full] اتحفروا {out['full']['crawled']} صفحة · /w/ منهم {out['full']['crawled_w']} · بلا أي لينك داخل (orphan_any) {out['full']['orphan_any']}")
            print(f"  عيّنة اللايف: {out['live_sample']['sampled']} صفحة · مش ٢٠٠: {len(out['live_sample']['non200'])}")
        bad = out['linked_not_in_sitemap'] or out['non200'] or len(out['live_sample']['non200'])
        return 1 if (args.strict and bad) else 0
    if args.sitemap_file:
        try:
            sm = open(args.sitemap_file, encoding="utf-8").read()
        except OSError as e:
            print("sitemap file unreadable:", e, file=sys.stderr); return 2
    else:
        sm = get(f"{base}/sitemap.xml?cb={cb}")
        if sm.startswith("__ERR__"):
            print("sitemap fetch failed:", sm, file=sys.stderr); return 2
    raw = get(f"{base}/assets/data/search-index.json?cb={cb}")
    if raw.startswith("__ERR__"):
        print("index fetch failed:", raw, file=sys.stderr); return 2
    idx = json.loads(raw)

    urls = re.findall(r"<loc>(.*?)</loc>", sm)
    smw = set(re.findall(rf"<loc>{re.escape(base)}(/w/[^<]+)</loc>", sm))
    idxw = set()
    for e in idx:
        m = re.match(r"^(/w/[^/]+/?)$", (e.get("p") or ""))
        if m:
            idxw.add(m.group(1))

    # hubs: كل /g/<x>/ اللي في الـsitemap
    hubs = [u for u in urls if re.search(r"/g/[^/]+(/[^/]+)?/?$", u)]
    linked = set()
    with ThreadPoolExecutor(max_workers=8) as ex:
        for html in ex.map(lambda u: get(u + ("&" if "?" in u else "?") + f"cb={cb}"), hubs):
            linked |= set(re.findall(r'href="(/w/[^"]+)"', html))

    linked_not_in_sitemap = sorted(linked - smw)
    not_listed_on_hub = sorted(smw - linked)

    full_stats = None
    if args.full:
        wurls = [u for u in urls if "/w/" in u]
        # --full بيزحف صفحات /w/ (هي اللي بتستقبل اللينكات) + صفحات الصفوف
        targets = (wurls[: args.limit] if args.limit else wurls) + hubs
        incoming = {}

        def scan(u):
            h = get(u + ("&" if "?" in u else "?") + f"cb={cb}")
            return u, set(re.findall(r'href="(/w/[^"]+)"', h))

        with ThreadPoolExecutor(max_workers=args.threads) as ex:
            for src, outs in ex.map(scan, targets):
                for o in outs:
                    if not o.startswith("/w/"):
                        continue
                    incoming.setdefault(o, set()).add(src)
        crawled_w = [u for u in targets if "/w/" in u]
        orphan = sorted(u for u in crawled_w
                        if not incoming.get(u.replace(base, ""), set())
                        and not incoming.get(u.replace(base, "").rstrip("/") + "/", set()))
        full_stats = {
            "crawled": len(targets),
            "crawled_w": len(crawled_w),
            "orphan_any": len(orphan),
            "orphan_any_list": orphan[:50],
        }

    non200 = []
    if not args.skip_status:
        with ThreadPoolExecutor(max_workers=12) as ex:
            res = list(ex.map(lambda u: (u, head_status(u)), urls))
        non200 = [{"url": u, "status": s} for u, s in res if s != 200]

    out = {
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "base": base,
        "total_urls": len(urls),
        "w_in_sitemap": len(smw),
        "w_in_index": len(idxw),
        "hubs": len(hubs),
        "linked_not_in_sitemap": len(linked_not_in_sitemap),
        "linked_not_in_sitemap_list": linked_not_in_sitemap,
        "not_listed_on_hub": len(not_listed_on_hub),
        "non200": len(non200),
        "non200_list": non200[:50],
        "full": full_stats,
    }

    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        print(f"قياس {out['measured_at']} — {base}")
        print(f"  sitemap: {out['total_urls']} · /w/ في الـsitemap: {out['w_in_sitemap']} · /w/ في الفهرس: {out['w_in_index']}")
        print(f"  موصولة-ومش-في-الـsitemap: {out['linked_not_in_sitemap']}   ← لازم ٠")
        print(f"  مش-موصولة-من-صفحة-الصف (not_listed_on_hub): {out['not_listed_on_hub']}")
        print(f"  روابط مش ٢٠٠: {out['non200']}")
        for x in linked_not_in_sitemap[:10]:
            print("    MISSING:", x)
        for x in non200[:10]:
            print("    BAD:", x["status"], x["url"])
        if full_stats:
            print(f"  [full] اتحفروا {full_stats['crawled']} · /w/ منهم {full_stats['crawled_w']} · بلا أي لينك داخل (orphan_any) {full_stats['orphan_any']}")
            for x in full_stats["orphan_any_list"][:10]:
                print("    ORPHAN:", x)

    if args.strict and (out["linked_not_in_sitemap"] or out["non200"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
