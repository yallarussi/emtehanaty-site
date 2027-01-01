#!/usr/bin/env python3
"""يولّد بلوك FAQPage لكل صفحة في `/dates/` من أسئلتها الظاهرة هي.

صفحة ملهاش أسئلة ظاهرة (h2/h3 بشكل سؤال) → مفيش بلوك، ومش عيب: الحقيقة في النص
جزء من المحتوى، ومش لازم تبقى FAQ عشان تكون مفيدة.

    python3 scripts/gen_faq_all.py [--apply]
"""
import glob
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('g', os.path.join(HERE, 'gen_faq_from_page.py'))
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


def main(argv):
    apply_ = '--apply' in argv
    pages = sorted(glob.glob('dates/**/index.html', recursive=True))
    with_block = no_q = changed = removed = 0
    total_q = 0
    for p in pages:
        s = open(p, encoding='utf-8').read()
        qs = g.pairs(s)
        if not qs:
            no_q += 1
            # بلوك موجود من غير أسئلة ظاهرة على الصفحة = بلوك مش مدعوم بمحتوى: بيتشال
            old = [m for m in g.LD.finditer(s) if '"FAQPage"' in m.group(1)]
            if old:
                out, last = [], 0
                for m in old:
                    out.append(s[last:m.start()])
                    last = m.end()
                out.append(s[last:])
                new = ''.join(out)
                if new != s:
                    changed += 1
                    removed += 1
                    if apply_:
                        open(p, 'w', encoding='utf-8').write(new)
            continue
        blk, _ = g.build(s, '2026-12-31')
        out, last, first = [], 0, True
        for m in [m for m in g.LD.finditer(s) if '"FAQPage"' in m.group(1)]:
            out.append(s[last:m.start()])
            if first:
                out.append(blk)
                first = False
            last = m.end()
        out.append(s[last:])
        new = ''.join(out)
        if first:                       # مفيش بلوك قديم: بيتحط في <head>
            new = s.replace('</head>', blk + '\n</head>', 1)
        if new != s:
            changed += 1
            if apply_:
                open(p, 'w', encoding='utf-8').write(new)
        with_block += 1
        total_q += len(qs)
    print('صفحات /dates/: %d · بلوك: %d · من غير أسئلة ظاهرة: %d · اتغيّرت: %d · بلوكات اتشالت (مش مدعومة): %d · إجمالي الأسئلة: %d%s'
          % (len(pages), with_block, no_q, changed, removed, total_q, '' if apply_ else ' (dry)'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
