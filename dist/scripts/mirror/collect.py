#!/usr/bin/env python3
"""يبني قايمة الملفات اللي على هوست الوزارة من الصفحات نفسها.

كل مدخل: الصفحة، رابط الملف عند الوزارة، المفتاح اللي هيتخزن بيه على مخزننا،
ونوع الملف. القايمة هي اللي بتبني الميرور والتحقق، فبتتولد من الشجرة مش بتتكتب بإيد.

    python3 scripts/mirror/collect.py > data/mirror-list.json
"""
import glob, json, os, re, sys

MIRROR_HOST = 'emtehanaty.com'
MIRROR_PREFIX = '/files'

def cell(t, label):
    m = re.search(r'<tr><th>%s</th><td>(.*?)</td></tr>' % label, t, re.S)
    return re.sub(r'<[^>]+>', '', m.group(1)).strip() if m else None

out = []
for f in sorted(glob.glob('w/*/index.html')):
    t = open(f, encoding='utf-8').read()
    m = re.search(r'<a class="openbtn" href="([^"]*moe\.gov\.eg[^"]*)"', t)
    if not m:
        continue
    src = m.group(1).replace('&amp;', '&')
    pid = f.split('/')[1]
    # المسار على الوزارة هو اللي بيحدد المفتاح: /media/<id>/<name>
    mm = re.search(r'/media/([^/]+)/(.+)$', src)
    if not mm:
        continue
    key = 'moe/%s/%s' % (mm.group(1), mm.group(2))
    out.append(dict(
        page='/w/%s/' % pid,
        id=pid,
        source=src,
        key=key,
        mirror='https://%s%s/%s' % (MIRROR_HOST, MIRROR_PREFIX, key),
        type=cell(t, 'نوع الملف'),
        year=cell(t, 'العام الدراسي'),
    ))

print('files:', len(out), file=sys.stderr)
json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
