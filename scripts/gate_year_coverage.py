#!/usr/bin/env python3
"""gate_year_coverage — كل ورقة ليها سنة لازم تكون على صفحة سنة واحدة، وصفحتها هي سنتها.

بدل ما البوابة تقارن رقم ثابت (٥١٠) — رقم بيتغيّر مع المحتوى فبيبقى ختم مطاطي — الشرط هنا
تغطية:

  1. كل ورقة ليها سنة مقروءة على صفحتها → على صفحة سنة واحدة بالظبط.
  2. مفيش ورقة على صفحة سنة مش بتاعتها.
  3. مفيش ورقة على صفحتين.
  4. العدّاد = البطاقات = اللينكات الفريدة الصحيحة.

المصدر: صفحة الورقة نفسها (صف «العام الدراسي» أو الـchip). `mirror-list` مش مصدر — مش
متسق مع الصفحات.

    python3 scripts/gate_year_coverage.py
Exit 0 = التغطية مظبوطة. 1 = فيه ورقة ناقصة أو على صفحة غلط أو على صفحتين.
"""
import importlib.util, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
spec = importlib.util.spec_from_file_location('byp', os.path.join(HERE, 'build_year_pages.py'))
byp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(byp)


def year_pages():
    out = {}
    d = os.path.join(ROOT, 'year')
    for y in sorted(os.listdir(d)):
        p = os.path.join(d, y, 'index.html')
        if not os.path.isfile(p):
            continue
        s = open(p, encoding='utf-8').read()
        cards = re.findall(r'<li class="file"><a class="file-t" href="(/w/[^"]+/)"', s)
        ids = [c.strip('/').split('/')[-1] for c in cards]
        dim = re.search(r'<p class="dim"><strong>([٠-٩0-9]+) ورقة</strong> في ([٠-٩0-9]+) صف', s)
        def _int(x):
            return int(''.join(str(byp.AR.index(c)) if c in byp.AR else c for c in x))
        out[y] = {'ids': ids, 'unique': set(ids), 'count': _int(dim.group(1)) if dim else None,
                  'sections': re.findall(r'<h3>([^<]*)<span class="emt-badge">(\d+)</span>', s)}
    return out


def main():
    rows = [r for r in byp.papers() if not r.get('broken')]
    src = {}
    for r in rows:
        src.setdefault(r['id'], r['year'])
    pages = year_pages()
    on = {}
    for y, d in pages.items():
        for i in d['ids']:
            on.setdefault(i, []).append(y)
    missing = sorted(i for i in src if i not in on)
    wrong = sorted((i, src[i], on[i]) for i in on if i in src and src[i] not in on[i])
    twice = sorted((i, v) for i, v in on.items() if len(v) > 1)
    counts = []
    for y, d in pages.items():
        n = len(d['ids'])
        if d['count'] is not None and str(d['count']) != str(n):
            counts.append((y, d['count'], n))
        if len(d['unique']) != n:
            counts.append((y, 'لينكات فريدة %d' % len(d['unique']), n))
    for i in missing[:20]:
        print('  FAIL %s — سنتها %s ومش على أي صفحة سنة' % (i, src[i]), file=sys.stderr)
    for i, sy, py in wrong[:20]:
        print('  FAIL %s — سنتها %s ومحطوطة على %s' % (i, sy, ' و'.join(py)), file=sys.stderr)
    for i, v in twice[:20]:
        print('  FAIL %s — على أكتر من صفحة: %s' % (i, ' و'.join(v)), file=sys.stderr)
    for y, got, n in counts:
        print('  FAIL /year/%s/ — العدّاد %s والبطاقات %d' % (y, got, n), file=sys.stderr)
    if missing or wrong or twice or counts:
        print('FAIL: %d ناقصة · %d على صفحة غلط · %d مكررة · %d عدّاد غلط'
              % (len(missing), len(wrong), len(twice), len(counts)), file=sys.stderr)
        return 1
    print('OK: %d ورقة ليها سنة، كلها على صفحة سنة واحدة صح · %d صفحة سنة' % (len(src), len(pages)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
