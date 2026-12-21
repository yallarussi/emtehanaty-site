#!/usr/bin/env python3
"""يختار ٣ صفحات أوراق للفحص الأسبوعي، ويتأكد من الحاجة اللي ممكن تتأكد آليًا.

الفحص الأسبوعي في الأساس بصري: الإطار جوّه الصفحة بيرسم ورقة ولا بانل فاضي — وده
محتاج متصفح. السكربت ده بيعمل الجزء اللي مايحتاجش: بيختار نفس التلات صفحات اللي
الأسبوع بيختارها، وبيتأكد إن الإطار موجود ورابطه على عارض جوجل، وإن الملف الأصلي
بيرجع ٢٠٠ و application/pdf.

    python3 scripts/sample_embeds.py            # تلات صفحات الأسبوع ده
    python3 scripts/sample_embeds.py --week 3   # أسبوع معيّن

بعد كده: افتح التلاتة في متصفح، اتأكد إن الإطار بيرسم ورقة، وسجّل النتيجة.
الجدول الأسبوعي (wake) بيعمل نفس الحاجة لوحده كل يوم اثنين ٩ الصبح بتوقيت القاهرة.
"""
import sys, re, datetime, urllib.request, urllib.parse

BASE = 'https://emtehanaty.com'
UA = {'User-Agent': 'emtehanaty-embed-sample/1.0'}


def get(url, method='GET'):
    req = urllib.request.Request(url, method=method, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read(), r.status, r.headers.get('Content-Type', '')


def main():
    week = None
    if '--week' in sys.argv:
        week = int(sys.argv[sys.argv.index('--week') + 1])
    if week is None:
        week = datetime.date.today().isocalendar()[1]

    sm = get(BASE + '/sitemap.xml')[0].decode('utf-8', 'replace')
    pages = [u for u in re.findall(r'<loc>([^<]+)</loc>', sm) if '/w/' in u]
    if not pages:
        sys.exit('no paper pages in the sitemap')
    pages.sort()

    picks = [pages[(week + i) % len(pages)] for i in range(3)]
    print('week %d | paper pages in the sitemap: %d' % (week, len(pages)))
    bad = 0
    for u in picks:
        try:
            html = get(u)[0].decode('utf-8', 'replace')
        except Exception as e:
            print('  %s\n    FETCH FAILED: %s' % (u, e)); bad += 1; continue
        m = re.search(r'<iframe id="pdf" src="([^"]+)"', html)
        if not m:
            print('  %s\n    no iframe id=pdf' % u); bad += 1; continue
        src = m.group(1)
        if 'docs.google.com/viewer' not in src:
            print('  %s\n    iframe is not the viewer: %s' % (u, src[:60])); bad += 1; continue
        fm = re.search(r'url=([^&]+)', src)
        file_url = urllib.parse.unquote(fm.group(1)) if fm else ''
        status, ctype = '?', '?'
        try:
            _, status, ctype = get(file_url, 'HEAD')
        except Exception as e:
            status = 'ERR %s' % e
        ok = str(status) == '200' and 'pdf' in str(ctype).lower()
        print('  %s\n    file %s | %s %s' % (u, file_url[-50:], status, ctype))
        if not ok:
            bad += 1

    print()
    print('افتح التلاتة دول في متصفح دلوقتي، واتأكد إن الإطار بيرسم ورقة مش بانل فاضي:')
    for u in picks:
        print('  ', u)
    print('صامت لو كله تمام. لو واحد مش بيرسم، ده خبر — سجّله وبعت صورة.')
    if bad:
        print('FAIL: %d من التلاتة فيهم مشكلة في الصفحة أو الملف نفسه' % bad)
        sys.exit(1)


if __name__ == '__main__':
    main()
