#!/usr/bin/env python3
"""يحوّل صفحات الأوراق من هوست الوزارة للميرور — بعد ما الملف يكون متحقق منه.

بيمشي على data/mirror-map.json بس: الملف اللي مش في الخريطة (يعني مش اتنزّل أو فشل
التحقق) بيفضل على الوزارة. مفيش صفحة بتتحول لملف مش موجود.

    python3 scripts/mirror/switch.py --dry-run     # يقول إيه اللي هيتغير
    python3 scripts/mirror/switch.py              # يغيّر فعلاً
"""
import json, os, re, sys

dry = '--dry-run' in sys.argv
manifest = json.load(open('data/mirror-map.json', encoding='utf-8'))
by_page = {m['page']: m for m in manifest}

changed = skipped = 0
for page, m in sorted(by_page.items()):
    f = os.path.join(page.strip('/'), 'index.html')
    if not os.path.exists(f):
        print('  no file for page', page); continue
    t = open(f, encoding='utf-8').read()
    if m['source'] not in t:
        skipped += 1
        continue
    if dry:
        print('  would switch %s -> %s' % (m['source'].split('/')[-1], m['mirror']))
        changed += 1
        continue
    t = t.replace(m['source'], m['mirror'])
    open(f, 'w', encoding='utf-8').write(t)
    changed += 1

print('%s: %d pages, skipped %d (already switched or different url)' %
      ('dry run' if dry else 'switched', changed, skipped))
