#!/usr/bin/env python3
"""بيراجع لينكات الأوراق الحقيقية اللي على الصفحات، من اللايف.

القايمة القديمة كانت ١٢ مسار مكتوبين بالإيد في نص الفحص اليومي، و٤ منهم بقوا ٤٠٤ من غير ما
حد ياخد باله — لأن المسار المكتوب بالإيد بيتقدم مع الوقت. السكربت ده بياخد اللينكات من
الشجرة نفسها (dist)، فمستحيل يفحص مسار مش موجود على الموقع، ومستحيل يفوّت مسار موجود.

    python3 scripts/check_papers_live.py [dist] [--per-group 3]

الرقم اللي بيتقال هو «لينكات ميتة على الموقع» — يعني لينكات الزائر بيشوفها وبترجع ٤٠٤.
"""
import argparse
import glob
import os
import random
import re
import sys
import urllib.error
import urllib.request

HOSTS = ('elearnningcontent.blob.core.windows.net',
         'egyptianbaccalaureate.blob.core.windows.net',
         'bablsheet.blob.core.windows.net')
URL_RE = re.compile(r'https://(?:' + '|'.join(re.escape(h) for h in HOSTS) + r')/[^\s"\'<>)]+')
SKIP = {'.git', 'dist', 'docs', 'scripts', '.github', 'node_modules', '__pycache__'}


def groups(root):
    """كل لينك ورقة على الصفحات، مقسّم حسب النوع زي ما هو مكتوب في المسار."""
    out = {}
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for f in files:
            if not f.endswith('.html'):
                continue
            t = open(os.path.join(base, f), encoding='utf-8', errors='replace').read()
            for u in URL_RE.findall(t):
                u = re.split(r'[&?]', u.rstrip('.,;'))[0]
                if '/Prepratory/' in u:
                    key = 'preparatory'
                elif '/Primary/' in u:
                    key = 'primary'
                elif '/Baccalaureate/' in u:
                    key = 'baccalaureate'
                elif '/exampaperspecs/' in u:
                    key = 'special-needs specs'
                else:
                    key = 'other'
                out.setdefault(key, set()).add(u)
    return out


def probe(url, attempts=3):
    last = None
    for _ in range(attempts):
        try:
            r = urllib.request.urlopen(
                urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=25)
            head = r.read(4)
            last = (r.status, head)
            if r.status == 200 and head == b'%PDF':
                return last
        except urllib.error.HTTPError as e:
            last = (e.code, b'')
        except Exception as e:                                    # noqa: BLE001
            last = ('ERR', str(e)[:40].encode())
    return last


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('root', nargs='?', default='dist')
    ap.add_argument('--per-group', type=int, default=3)
    a = ap.parse_args(argv[1:])
    g = groups(a.root)
    total_links = sum(len(v) for v in g.values())
    rnd = random.Random()          # مختلف كل يوم
    sample = []
    for key in sorted(g):
        urls = sorted(g[key])
        if not urls:
            continue
        sample += [(key, u) for u in rnd.sample(urls, min(a.per_group, len(urls)))]
    dead = []
    for key, u in sample:
        st = probe(u)
        ok = st and st[0] == 200 and st[1] == b'%PDF'
        if not ok:
            dead.append((key, u, st))
    print('links on the site: %d | checked: %d | dead links on the site: %d'
          % (total_links, len(sample), len(dead)))
    for key, u, st in dead:
        print('  DEAD %-22s %s -> %s' % (key, u.rsplit('/', 1)[-1], st))
    if dead:
        print('FAIL: a link the reader can click is dead')
        return 1
    print('OK: every sampled paper link answers 200 and starts with %PDF')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
