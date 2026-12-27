#!/usr/bin/env python3
"""بوابة الميرور: الصفحة اللي بتحيل على /files/ لازم الملف يكون في الشجرة بنفس البايتات.

الخطر اللي البوابة دي بتمنعه: الملفات مش في الريبو، فأي clone نضيف بينشر موقع من
غيرها ويمسحها من الدومين. الصفحة بتفضل شغالة والملف بيرجع ٤٠٤ — وده بيفشل في صمت.

    python3 scripts/check_mirror_files.py dist
"""
import hashlib, json, os, re, sys

root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
MAP = 'data/mirror-map.json'
if not os.path.exists(MAP):
    print('no mirror map yet: nothing has been switched, nothing to check')
    sys.exit(0)

_map = json.load(open(MAP, encoding='utf-8'))
# الخريطة قاموس فيه files: كل عنصر له path (مسارنا) و sha256
manifest = {m['path']: m for m in _map.get('files', []) if m.get('path') and m.get('sha256')}
missing, wrong, referenced = [], [], set()

for dirpath, _, files in os.walk(os.path.join(root, 'w')):
    for name in files:
        if name != 'index.html':
            continue
        t = open(os.path.join(dirpath, name), encoding='utf-8', errors='replace').read()
        for ref in re.findall(r'href="(/files/[^"]+)"', t):
            referenced.add(ref)

for ref in sorted(referenced):
    path = os.path.join(root, ref.lstrip('/'))
    if not os.path.exists(path):
        missing.append(ref)
        continue
    m = manifest.get(ref)
    if m:
        h = hashlib.sha256(open(path, 'rb').read()).hexdigest()
        if h != m['sha256']:
            wrong.append('%s: sha256 %s, map says %s' % (ref, h[:12], m['sha256'][:12]))

print('pages pointing at /files/: %d | missing from the tree: %d | different bytes: %d'
      % (len(referenced), len(missing), len(wrong)))
for x in (missing + wrong)[:10]:
    print('  -', x)
if missing or wrong:
    print('FAIL: a page promises a file the deploy does not carry')
    sys.exit(1)
print('OK: every /files/ link resolves to the same bytes the mirror recorded')
