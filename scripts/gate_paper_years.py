#!/usr/bin/env python3
"""بوابات صفحات الورق قبل النشر:
  ١. بوابة المكتب check_paper_years.py (صف السنة: القيمة من الـchip، ولينك على نفس السنة).
  ٢. بلوك «ورق تاني من نفس المادة» مش فاضي: كل بلوك فيه لينكات /w/، ومفيش فيه لينك سنة.
"""
import os, sys, glob, shutil, subprocess, tempfile, re
root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
ids = []
for p in sorted(glob.glob(os.path.join(root, 'year', '*', 'index.html'))):
    t = open(p, encoding='utf-8').read()
    for m in re.finditer(r'<li class="file"><a class="file-t" href="(/w/[^"]+)"', t):
        ids.append(m.group(1).strip('/').split('/')[-1])
ids = list(dict.fromkeys(ids))
tmp = tempfile.mkdtemp()
for i in ids:
    src = os.path.join(root, 'w', i, 'index.html')
    if os.path.exists(src):
        shutil.copy(src, os.path.join(tmp, i + '.html'))
here = os.path.dirname(os.path.abspath(__file__))
r = subprocess.run([sys.executable, os.path.join(here, 'check_paper_years.py'), tmp])
shutil.rmtree(tmp, ignore_errors=True)
if r.returncode != 0:
    sys.exit(r.returncode)

bad = []
blocks = 0
for f in sorted(glob.glob(os.path.join(root, 'w', '*', 'index.html'))):
    t = open(f, encoding='utf-8').read()
    m = re.search(r'<ul class="rel">(.*?)</ul>', t, re.S)
    if not m:
        continue
    blocks += 1
    body = m.group(1)
    name = os.path.basename(os.path.dirname(f))
    items = len(re.findall(r'<li>', body))
    wl = len(re.findall(r'href="/w/', body))
    yl = len(re.findall(r'href="/year/', body))
    if items and wl == 0:
        bad.append('%s: related block has %d items and no paper link' % (name, items))
    elif items and wl < items:
        bad.append('%s: related block has %d items but %d paper links' % (name, items, wl))
    if yl:
        bad.append('%s: related block has %d year links (it must stay plain text)' % (name, yl))
print('related blocks checked: %d' % blocks)
if bad:
    print('FAIL:')
    for b in bad[:40]:
        print('  -', b)
    if len(bad) > 40:
        print('  ... and %d more' % (len(bad) - 40))
    sys.exit(1)
print('OK: every related-papers block still links its papers and carries no year link')
