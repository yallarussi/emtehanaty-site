#!/usr/bin/env python3
"""الوصف بيتصلّح مع النوع والمادة من نفس الحزمة — قبل apply_batch.

`apply_batch.py` بيعدّل الخانة والشيب والعنوان والـh1 والمادة، ومش بيلمس
`<meta name="description">`. والوصف على الموقع بيبدأ بالنوع: «تقييم أسبوعي التربية
الدينية المسيحية — الأول الثانوي…». فلو النوع اتغيّر، الوصف بيفضل بيقول النوع القديم
في نتيجة جوجل.

الترتيب الصح: fix_desc_type.py ← apply_batch.py ← sync_desc_meta.py
(السكربت ده بيقرا النوع القديم من الوصف نفسه بمطابقة أطول نوع في kind-vocab،
فمش بيعتمد على خانة الصفحة، وبيصلّح og/twitter كمان.)

    python3 scripts/fix_desc_type.py <package-dir> [--dry]
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOCAB = os.path.join(ROOT, 'data', 'kind-vocab.json')


def cell(s, label):
    m = re.search(r'<th>' + label + r'</th>\s*<td>(.*?)</td>', s, re.S)
    return m.group(1).strip() if m else ''


def kinds():
    try:
        d = json.load(open(VOCAB, encoding='utf-8'))
        ks = d.get('kinds') or []
    except Exception:
        ks = []
    return sorted({k for k in ks if k}, key=len, reverse=True)


def main(pkg, dry):
    rows = json.load(open(os.path.join(pkg, 'pages.json'), encoding='utf-8'))
    KS = kinds()
    changed, clean, missing, warn = [], [], [], []
    for r in rows:
        p = os.path.join(ROOT, r['p'].strip('/'), 'index.html')
        if not os.path.exists(p):
            missing.append(r['p'])
            continue
        s = open(p, encoding='utf-8').read()
        o = s
        m = re.search(r'<meta name="description" content="([^"]*)"', s)
        if not m:
            warn.append((r['p'], 'مفيش description'))
            continue
        desc = m.group(1)
        new_type = html.escape(r.get('doc_type', '').strip(), quote=True)
        new_subj = html.escape(r.get('subject', '').strip(), quote=True)
        old_subj = cell(s, 'المادة')
        cur_type_cell = cell(s, 'نوع الملف')
        new_desc = desc
        # ١) النوع: أطول نوع في المفردات يبدأ الوصف
        hit = next((k for k in KS if new_desc.startswith(k)), '')
        if not hit and cur_type_cell and new_desc.startswith(cur_type_cell):
            hit = cur_type_cell
        if hit and new_type and hit != new_type:
            new_desc = new_type + new_desc[len(hit):]
        elif hit and hit == new_type and new_type != r.get('doc_type', '').strip():
            pass
        # ٢) المادة: من خانة الصفحة (يعني السكربت لازم يشتغل قبل apply_batch)
        if old_subj and new_subj and old_subj != new_subj and old_subj in new_desc:
            new_desc = new_desc.replace(old_subj, new_subj, 1)
        elif cur_type_cell == r.get('doc_type', '').strip() and old_subj != r.get('subject', '').strip():
            warn.append((r['p'], 'الخانة اتغيّرت قبل السكربت — المادة القديمة مش معروفة'))
        if new_desc != desc:
            s = s.replace('content="%s"' % desc, 'content="%s"' % new_desc, 1)
            for attr in ('og:description', 'twitter:description'):
                s = re.sub(r'(<meta (?:property|name)="%s" content=")[^"]*(")' % attr,
                           lambda mm: mm.group(1) + new_desc + mm.group(2), s, count=1)
            if not dry:
                open(p, 'w', encoding='utf-8').write(s)
            changed.append((r['p'], desc[:45], new_desc[:45]))
        else:
            clean.append(r['p'])
    print('حزمة: %s | صفحات: %d | وصف اتصلّح: %d | سليم: %d | ناقص: %d | تحذير: %d'
          % (os.path.basename(pkg.rstrip('/')), len(rows), len(changed), len(clean), len(missing), len(warn)))
    for c in changed[:6]:
        print('    %s | «%s…» ← «%s…»' % c)
    for w in warn:
        print('    تحذير', w)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], '--dry' in sys.argv))
