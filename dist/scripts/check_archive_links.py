# -*- coding: utf-8 -*-
"""بوابة اللينك الأرشيفي: ترندر الـ٢٢ صفحة وتعدّ زر «افتح النسخة الأرشيفية» في كل واحدة."""
import json, os, re, subprocess, sys, tempfile

D = os.path.dirname(os.path.abspath(__file__))
pages = json.load(open(os.path.join(D, "pages.json"), encoding="utf-8"))
RENDER = "/downloads/school/render_demo.py"
fails = []
for p in pages:
    subprocess.run([sys.executable, RENDER, p["id"]], check=True, capture_output=True)
    html = open("/tmp/demo/%s/index.html" % p["id"], encoding="utf-8").read()
    n_btn = len(re.findall(r'<a[^>]*class="[^"]*\barchive\b[^"]*"', html))
    n_href = html.count('href="%s"' % p["archive_url"])
    n_open = len(re.findall(r'class="[^"]*openbtn[^"]*"[^>]*>\s*افتح الملف عند الوزارة', html))
    if n_btn != 1: fails.append("%s: زر الأرشيف %d" % (p["id"], n_btn))
    if n_href != 1: fails.append("%s: لينك الأرشيف %d" % (p["id"], n_href))
    if n_open != 1: fails.append("%s: زر الوزارة %d" % (p["id"], n_open))
print(("PASS — 22 صفحة فيهم زرارين: الوزارة + الأرشيف" if not fails else "FAIL\n- " + "\n- ".join(fails)))
sys.exit(0 if not fails else 1)
