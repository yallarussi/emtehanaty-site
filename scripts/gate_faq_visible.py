#!/usr/bin/env python3
"""بوابة FAQPage: بلوك واحد لكل صفحة، وكل سؤال وإجابة فيه ظاهرين على الصفحة بنصهم.

السبب (١ يناير ٢٠٢٧): `/dates/19jan/` كان فيه بلوكين متعارضين، والبلوك اللي جاي من
المكتب كان بيقول ٦ أسئلة والصفحة فيها ٢ — و٤ أسئلة مش موجودة على الصفحة خالص.

جوجل بياخد بلوك واحد لكل صفحة، وبيرفض بيانات منظمة مش مطابقة للمحتوى المرئي:
التعارض بيخلي جوجل يتجاهل، والكذب بيخلي جوجل يعاقب.

    python3 scripts/gate_faq_visible.py dist
"""
import glob
import html as H
import json
import os
import re
import sys

LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


def visible_text(s):
    b = re.sub(r'<script.*?</script>', '', s, flags=re.S)
    b = re.sub(r'<style.*?</style>', '', b, flags=re.S)
    t = H.unescape(re.sub(r'<[^>]+>', ' ', b))
    t = re.sub(r'[\u200e\u200f\u202a-\u202e]', '', t)
    return re.sub(r'\s+', ' ', t)


def main(root='dist'):
    pages = 0
    questions = 0
    problems = []
    for p in sorted(glob.glob(os.path.join(root, '**', '*.html'), recursive=True)):
        s = open(p, encoding='utf-8', errors='replace').read()
        if '"FAQPage"' not in s:
            continue
        blocks = []
        for m in LD.finditer(s):
            try:
                d = json.loads(m.group(1))
            except Exception:
                continue
            if d.get('@type') == 'FAQPage':
                blocks.append(d)
        rel = os.path.relpath(p, root)
        if not blocks:
            continue
        pages += 1
        if len(blocks) > 1:
            problems.append('%s — %d بلوك FAQPage (جوجل بياخد واحد)' % (rel, len(blocks)))
        vis = visible_text(s)
        for d in blocks:
            names = [re.sub(r'\s+', ' ', q.get('name', '')).strip() for q in d.get('mainEntity', [])]
            questions += len(names)
            if len(names) != len(set(names)):
                problems.append('%s — سؤال مكرر في البلوك' % rel)
            for q in d.get('mainEntity', []):
                n = re.sub(r'\s+', ' ', q.get('name', '')).strip()
                a = re.sub(r'\s+', ' ', q.get('acceptedAnswer', {}).get('text', '')).strip()
                if not n or n not in vis:
                    problems.append('%s — سؤال مش ظاهر على الصفحة: %s' % (rel, n[:60]))
                if not a or a not in vis:
                    problems.append('%s — إجابة مش ظاهرة على الصفحة: %s' % (rel, n[:40]))
    print('%s: صفحات فيها FAQPage %d · أسئلة %d · مشاكل %d'
          % ('FAIL' if problems else 'OK', pages, questions, len(problems)))
    for x in problems[:20]:
        print('   ', x)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
