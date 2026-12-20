#!/usr/bin/env python3
"""يشغّل بوابة صف السنة (check_paper_years.py) على شجرة البناء: يجهّز مجلد مسطّح من صفحات /w/ ثم يفوّت."""
import os, sys, glob, shutil, subprocess, tempfile
root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
ids = []
for p in sorted(glob.glob(os.path.join(root, 'year', '*', 'index.html'))):
    t = open(p, encoding='utf-8').read()
    import re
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
sys.exit(r.returncode)
