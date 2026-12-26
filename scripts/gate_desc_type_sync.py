#!/usr/bin/env python3
"""أول كلمة في الوصف لازم تكون نفس «نوع الملف» في الصفحة.

الوصف على الموقع بيبدأ بالنوع: «تقييم أسبوعي التربية الدينية المسيحية — …».
لما النوع يتغيّر في الخانة والوصف يفضل على القديم، جوجل بتعرض نوع والصفحة بتقول نوع
تاني. الحاجز ده بيمنع النشر في الحالة دي.

    python3 scripts/gate_desc_type_sync.py <site-dir>
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOCAB = os.path.join(ROOT, 'data', 'kind-vocab.json')


def main(root):
    try:
        ks = json.load(open(VOCAB, encoding='utf-8')).get('kinds') or []
    except Exception:
        ks = []
    ks = sorted({k for k in ks if k}, key=len, reverse=True)
    bad, checked = [], 0
    for p in glob.glob(os.path.join(root, 'w', '*', 'index.html')):
        s = open(p, encoding='utf-8', errors='replace').read()
        m = re.search(r'<th>نوع الملف</th>\s*<td>(.*?)</td>', s, re.S)
        d = re.search(r'<meta name="description" content="([^"]*)"', s)
        if not m or not d:
            continue
        kind, desc = m.group(1).strip(), d.group(1)
        if not kind or not desc:
            continue
        checked += 1
        lead = next((k for k in ks if desc.startswith(k)), '')
        if lead and lead != kind:
            bad.append((os.path.basename(os.path.dirname(p)), kind, lead))
    if bad:
        print('FAIL gate_desc_type_sync: %d صفحة من %d — الوصف بيبدأ بنوع غير الخانة' % (len(bad), checked))
        for b in bad[:6]:
            print('   %s | الخانة: %s | الوصف: %s' % b)
        return 1
    print('OK: %d صفحة — أول كلمة في الوصف هي نفس نوع الخانة' % checked)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
