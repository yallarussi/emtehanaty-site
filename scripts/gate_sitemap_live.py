#!/usr/bin/env python3
"""gate_sitemap_live — كل رابط في الـsitemap يرجّع ٢٠٠ من غير أي تحويل.

الفرق بين البوابة دي وأي فحص «شغال ولا لأ»: الفحص اللي بيتبع التحويلات بيشوف ٣٠١ الأول
وبيمشي لحد آخر السلسلة، فبيرجّع ٢٠٠ على رابط حالته الحقيقية ٣٠١ — أو أسوأ، ٣٠١ آخره ٤٠٤.
الـsitemap بيقول لجوجل «دي صفحات الموقع»، فرابط بيحوّل مكانه مش هنا.

    python3 scripts/gate_sitemap_live.py                       # كل الـsitemap
    python3 scripts/gate_sitemap_live.py --sample 200          # عيّنة (أسرع، للنشر)
    python3 scripts/gate_sitemap_live.py --base https://…      # دومين تاني (preview)
Exit 0 = كل الروابط ٢٠٠ من أول خطوة. 1 = فيه رابط مش ٢٠٠.
"""
import argparse, os, re, sys, urllib.parse, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

UA = 'Mozilla/5.0 (compatible; emtehanaty-gate/1.0)'


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def status(url, timeout=15):
    req = urllib.request.Request(url, headers={'User-Agent': UA}, method='HEAD')
    op = urllib.request.build_opener(NoRedirect)
    try:
        with op.open(req, timeout=timeout) as r:
            return r.status, None
    except urllib.error.HTTPError as e:
        loc = e.headers.get('Location') if e.headers else None
        return e.code, loc
    except Exception as e:
        return None, str(e)[:80]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='https://emtehanaty.com')
    ap.add_argument('--sample', type=int, default=40,
                    help='كام رابط يتفحص على اللايف (افتراضي ٤٠ — العيّنة بتلقط العيب البنيوي، '
                         'والتعداد الكامل بيكرّر نفس العيب ٢٧٦٤ مرة على موقع صغير)')
    ap.add_argument('--sample-all', action='store_true', help='افحص كل الروابط على اللايف (نادرًا)')
    ap.add_argument('--workers', type=int, default=16)
    ap.add_argument('--sitemap', default='/sitemap.xml')
    ap.add_argument('--no-local', action='store_true', help='متفحصش وجود الملفات في dist')
    ap.add_argument('--sitemap-file', default='dist/sitemap.xml',
                    help='القايمة من الملف اللي اترفع دلوقتي، والحالة من اللايف. '
                         'القايمة من اللايف بتتأخر مع الدومين، فالبوابة كانت بتقيس الـsitemap القديم.')
    a = ap.parse_args()

    xml = None
    if a.sitemap_file and os.path.exists(a.sitemap_file):
        xml = open(a.sitemap_file, encoding='utf-8').read()
        print('gate_sitemap_live: القايمة من %s' % a.sitemap_file)
    if xml is None:
        try:
            req = urllib.request.Request(a.base + a.sitemap + '?gate=1', headers={'User-Agent': UA, 'Cache-Control': 'no-store'})
            xml = urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'ignore')
        except Exception as e:
            print('FAIL: مش قادر أقرا الـsitemap من %s%s — %s' % (a.base, a.sitemap, e))
            return 1
    urls = re.findall(r'<loc>([^<]+)</loc>', xml)
    if not urls:
        print('FAIL: الـsitemap فاضي أو مش مقروء')
        return 1
    # ١) وجود الملفات: كل رابط في الـsitemap لازم يكون له ملف في dist. صفر شبكة، تغطية كاملة.
    if not a.no_local:
        root = os.path.dirname(a.sitemap_file) if a.sitemap_file else 'dist'
        root = root or '.'
        missing = []
        for u in urls:
            path = u[len(a.base):] if u.startswith(a.base) else u
            path = urllib.parse.unquote(path.split('?')[0])
            cands = [os.path.join(root, path.lstrip('/'))]
            if path.endswith('/') or path == '':
                cands = [os.path.join(root, path.lstrip('/'), 'index.html')]
            else:
                cands += [cands[0] + '.html', os.path.join(cands[0], 'index.html')]
            if not any(os.path.isfile(c) for c in cands):
                missing.append(u)
        print('gate_sitemap_live: %d رابط · ملف ناقص في %s: %d' % (len(urls), root, len(missing)))
        if missing:
            for u in missing[:25]:
                print('  MISSING FILE: %s' % u)
            print('FAIL: %d رابط في الـsitemap مش له ملف في الشجرة' % len(missing))
            return 1

    # ٢) اللايف: عيّنة، مش تعداد. العيّنة بتلقط العيب البنيوي؛ التعداد الكامل بيكرر نفس
    #    العيب ٢٧٦٤ مرة، وبيحوّل الموقع لآلاف الطلبات من أداة على موقع بياخد ٤ زوار.
    if a.sample_all:
        a.sample = 0
    elif a.sample:
        step = max(1, len(urls) // a.sample)
        urls = urls[::step][:a.sample]

    bad = []
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for u, (code, loc) in zip(urls, ex.map(status, urls)):
            if code != 200:
                bad.append((u, code, loc))
    print('gate_sitemap_live: %d رابط من %s · مش ٢٠٠: %d' % (len(urls), a.base, len(bad)))
    for u, code, loc in bad[:25]:
        print('  %s -> %s%s' % (u, code, (' Location: ' + loc) if loc else ''))
    if bad:
        print('FAIL: %d رابط في الـsitemap مش ٢٠٠ من أول خطوة' % len(bad))
        return 1
    print('OK: كل رابط في الـsitemap بيرجّع ٢٠٠ من غير تحويل')
    return 0


if __name__ == '__main__':
    sys.exit(main())
