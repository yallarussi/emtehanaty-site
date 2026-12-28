#!/usr/bin/env python3
"""كل مسار في فهرس البحث لازم يكون صفحة موجودة في الشجرة.

العيب اللي بيمنعه: ١٧ مدخل تحت /idx/الثالث الثانوي/… كانوا بيرجّعوا ٤٠٤، وكل واحد
منهم ليه توأم شغال تحت /idx/g3s/…. البحث كان بيعرض للطالب لينكات ميتة جنب الشغالة.
الصفحات اتطبّعت زمان، والفهرس ساب النسخة العربية.

    python3 scripts/gate_search_paths.py dist
"""
import json, os, sys


def main(root):
    idx_path = os.path.join(root, 'assets/data/search-index.json')
    entries = json.load(open(idx_path, encoding='utf-8'))
    dead = []
    for e in entries:
        p = (e.get('p') or '').strip()
        if not p:
            dead.append('<مسار فاضي>')
            continue
        fp = os.path.join(root, p.strip('/'), 'index.html') if p.endswith('/') else os.path.join(root, p.lstrip('/'))
        if not os.path.exists(fp):
            dead.append(p)
    if dead:
        print('FAIL gate_search_paths: %d مدخل بيوصل لصفحة مش موجودة' % len(dead), file=sys.stderr)
        for d in dead[:20]:
            print('   ', d, file=sys.stderr)
        return 1
    print('OK: %d مدخل في الفهرس، كلهم بيوصلوا لصفحة موجودة' % len(entries))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
