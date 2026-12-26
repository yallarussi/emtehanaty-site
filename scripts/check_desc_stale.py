#!/usr/bin/env python3
"""الوصف بيفضل على القديم لما العنوان/النوع/المادة يتغيّروا من حزمة.

`scripts/apply_batch.py` بيعدّل الخانة والشيب والعنوان والـh1 والمادة — ومش بيلمس
`<meta name="description">`. والوصف هو اللي جوجل بتعرضه، فلو فيه النوع القديم أو
المادة القديمة، نتيجة البحث بتقول حاجة والصفحة بتقول حاجة تانية.

    python3 scripts/check_desc_stale.py <package-dir>
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cell(s, label):
    m = re.search(r'<th>' + label + r'</th>\s*<td>(.*?)</td>', s, re.S)
    return m.group(1).strip() if m else ''


def main(pkg):
    rows = json.load(open(os.path.join(pkg, 'pages.json'), encoding='utf-8'))
    stale, clean, missing = [], [], []
    for r in rows:
        p = os.path.join(ROOT, r['p'].strip('/'), 'index.html')
        if not os.path.exists(p):
            missing.append(r['p'])
            continue
        s = open(p, encoding='utf-8').read()
        m = re.search(r'<meta name="description" content="([^"]*)"', s)
        desc = m.group(1) if m else ''
        old_type, old_subj = cell(s, 'نوع الملف'), cell(s, 'المادة')
        new_type, new_subj = r.get('doc_type', '').strip(), r.get('subject', '').strip()
        hits = []
        if old_type and old_type != new_type and old_type in desc:
            hits.append('النوع القديم «%s»' % old_type)
        if old_subj and new_subj and old_subj != new_subj and old_subj in desc:
            hits.append('المادة القديمة «%s»' % old_subj)
        if hits:
            stale.append((r['p'], ' + '.join(hits), desc[:90]))
        else:
            clean.append(r['p'])
    print('حزمة: %s | صفحات: %d | وصفها هيبقى قديم: %d | نظيف: %d | صفحة مش موجودة: %d'
          % (os.path.basename(pkg.rstrip('/')), len(rows), len(stale), len(clean), len(missing)))
    for x in stale:
        print('   ', x[0], '|', x[1], '|', x[2])
    for x in missing:
        print('    MISSING', x)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
