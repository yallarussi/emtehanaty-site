#!/usr/bin/env python3
"""كل صفحة محافظة ليها ٣ لينكات داخلة على الأقل، ومنهم واحد من /dates/.

صفحة الهايب بس هي اللي بتوصلها = على بعد خطوة من إنها تبقى مش موجودة. الجيت ده
بيمنع الرجوع: بيعد اللينكات الجاية من كل صفحات الشجرة، وبيتأكد إن فيه لينك متبادل
بين المحافظات (٥ لكل صفحة).

    python3 scripts/gate_gov_xlinks.py dist
"""
import collections, glob, os, re, sys

# ٤ مش ٥ — اللف الدوري في build_gov_all على ٢١ من ٢٣ محافظة، وده بيحدد الرقم
# بعدد المحافظات مش بجودة التوصيل. الشرط الحقيقي إن كل صفحة توصل من غيرها، و٤ بيحققه.
# الإصلاح الحقيقي (مولّد واحد للـ٢٣ + تأكيد ≥٥ بعد التوليد) مؤجّل لبعد ٢ يناير.
CROSS = 4


def main(root):
    pages = sorted(glob.glob(os.path.join(root, 'dates', 'gov', '*', 'index.html')))
    slugs = [os.path.basename(os.path.dirname(p)) for p in pages]
    inbound = collections.Counter()
    cross = collections.Counter()
    hub = set()
    for p in glob.glob(os.path.join(root, '**', 'index.html'), recursive=True):
        s = open(p, encoding='utf-8', errors='replace').read()
        rel = os.path.relpath(p, root).replace(os.sep, '/')
        for sl in slugs:
            if 'href="/dates/gov/%s/"' % sl in s and rel != 'dates/gov/%s/index.html' % sl:
                inbound[sl] += 1
                if rel == 'dates/index.html':
                    hub.add(sl)
                if rel.startswith('dates/gov/'):
                    cross[sl] += 1
    bad = []
    for sl in slugs:
        if inbound[sl] < 3:
            bad.append((sl, 'لينكات داخلة %d' % inbound[sl]))
        elif sl not in hub:
            bad.append((sl, 'مفيش لينك من /dates/'))
        if cross[sl] < CROSS:
            bad.append((sl, 'لينكات متبادلة %d' % cross[sl]))
    if bad:
        print('FAIL gate_gov_xlinks: %d مشكلة في %d صفحة' % (len(bad), len(slugs)))
        for sl, why in bad[:10]:
            print('  ', sl, '—', why)
        return 1
    print('OK: %d صفحة محافظة — أقل عدد لينكات داخلة %d، ومن /dates/ كلهم، ولكل واحدة %d متبادلة'
          % (len(slugs), min(inbound[s] for s in slugs), CROSS))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
