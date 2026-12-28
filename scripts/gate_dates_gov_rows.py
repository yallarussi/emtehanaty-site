#!/usr/bin/env python3
"""صفوف المحافظة في /dates/ لازم تكون هي هي صفوف صفحتها.

العيب اللي بيمنعه: جدول بورسعيد في /dates/ كان فيه صفين مش موجودين على صفحة
المحافظة («الأول الإعدادي» ٣ يناير و«الثالث الإعدادي» ٤ يناير)، فالصفحتين كانوا
بيقولوا عددين مختلفين لنفس المحافظة.

المقارنة على (الصف · من · إلى) بعد توحيد الأرقام — الصياغة واللون مش جزء من الصف.
الاستثناءات في scripts/dates-gov-exceptions.txt بتاريخ انتهاء، وبعد التاريخ بترجع فشل.

    python3 scripts/gate_dates_gov_rows.py dist
"""
import glob, os, re, sys

MON = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
TBL = re.compile(r'<table class="tbl"[^>]*>.*?</table>', re.S)
EXC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dates-gov-exceptions.txt')


def norm(t):
    t = t.translate(AR)
    m = re.search(r'(\d{1,2})\s*(' + '|'.join(MON) + r')\s*(20\d\d)?', t)
    if m:
        return '%s-%02d-%02d' % (m.group(3) or 2027, MON.index(m.group(2)) + 1, int(m.group(1)))
    return t.strip()


def rows(s):
    out = set()
    for t in TBL.findall(s):
        hdr = re.sub(r'<[^>]+>', ' ', t.split('</tr>')[0])
        if not ('من' in hdr and 'إلى' in hdr):
            continue
        for r in re.findall(r'<tr>(.*?)</tr>', t, re.S)[1:]:
            c = [re.sub(r'<[^>]+>', '', x).strip() for x in re.findall(r'<td>(.*?)</td>', r, re.S)]
            if len(c) >= 3:
                out.add((c[0].translate(AR), norm(c[1]), norm(c[2])))
    return out


def load_exc():
    p = {}
    if os.path.exists(EXC):
        for line in open(EXC, encoding='utf-8'):
            line = line.strip()
            if line and not line.startswith('#'):
                c = line.split('\t')
                p[c[0]] = c[1] if len(c) > 1 else ''
    return p


def main(root):
    import datetime
    hub = open(os.path.join(root, 'dates', 'index.html'), encoding='utf-8').read()
    exc = load_exc()
    today = datetime.date.today().isoformat()
    live = {k: v for k, v in exc.items() if v >= today}
    bad, checked = [], 0
    for p in sorted(glob.glob(os.path.join(root, 'dates', 'gov', '*', 'index.html'))):
        slug = os.path.basename(os.path.dirname(p))
        m = re.search(r'<h2 id="%s"' % slug, hub)
        if not m:
            continue
        end = hub.find('<h2 id=', m.end())
        sec = hub[m.start():end if end > 0 else len(hub)]
        a, b = rows(sec), rows(open(p, encoding='utf-8').read())
        if a == b:
            checked += 1
            continue
        if slug in live:
            continue
        bad.append((slug, len(a), len(b), sorted(a - b)[:2], sorted(b - a)[:2]))
    if bad:
        print('FAIL gate_dates_gov_rows: %d محافظة صفوفها مختلفة بين الصفحتين' % len(bad), file=sys.stderr)
        for slug, na, nb, only_a, only_b in bad:
            print('   %s — /dates %d · صفحة %d' % (slug, na, nb), file=sys.stderr)
            for x in only_a:
                print('      في /dates بس: %s' % (x,), file=sys.stderr)
            for x in only_b:
                print('      في الصفحة بس: %s' % (x,), file=sys.stderr)
        return 1
    print('OK: %d محافظة مطابقة · %d مستثناة بتاريخ انتهاء' % (checked, len(live)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
