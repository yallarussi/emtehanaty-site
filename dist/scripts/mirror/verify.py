#!/usr/bin/env python3
"""يتأكد إن اللي اتنزّل ملفات حقيقية، ويطلّع خريطة الميرور.

لكل ملف: البايتات الأولى لازم تكون %PDF، الحجم أكبر من صفر، والـsha256 يتسجل.
ولو الملف عنده Content-Length معروف من المصدر، الحجم لازم يطابقه بالظبط — الفرق
بينهم يعني تنزيل ناقص، وده أسوأ من ملف ناقص: صفحة بتوعد بورقة مش موجودة.

    python3 scripts/mirror/verify.py /tmp/mirror-out [--manifest data/mirror-map.json]
"""
import hashlib, json, os, sys

src_dir = sys.argv[1] if len(sys.argv) > 1 else '/tmp/mirror-out'
manifest_path = 'data/mirror-map.json'
if '--manifest' in sys.argv:
    manifest_path = sys.argv[sys.argv.index('--manifest') + 1]

listing = {e['key']: e for e in json.load(open('data/mirror-list.json', encoding='utf-8'))}
ok, bad, missing = [], [], []

for key, e in sorted(listing.items()):
    path = os.path.join(src_dir, key)
    if not os.path.exists(path):
        missing.append(key)
        continue
    data = open(path, 'rb').read()
    if len(data) < 5 or not data.startswith(b'%PDF'):
        bad.append('%s: not a pdf (%d bytes, starts %r)' % (key, len(data), data[:8]))
        continue
    expected = e.get('bytes')
    if expected and len(data) != expected:
        bad.append('%s: %d bytes, the source said %d' % (key, len(data), expected))
        continue
    ok.append(dict(key=key, page=e['page'], source=e['source'], mirror=e['mirror'],
                   bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                   type=e['type']))

print('listed: %d | verified: %d | missing: %d | bad: %d' % (len(listing), len(ok), len(missing), len(bad)))
for b in bad[:10]:
    print('  -', b)
if missing:
    print('  missing (first 5):', ', '.join(missing[:5]))
if bad:
    print('FAIL: a file that is not the file the page promises')
    sys.exit(1)
if ok:
    json.dump(ok, open(manifest_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('map written: %s (%d files)' % (manifest_path, len(ok)))
    total = sum(o['bytes'] for o in ok)
    print('total size: %.1f MB' % (total / 1e6))
