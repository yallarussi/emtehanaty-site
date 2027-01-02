#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""نوع كل صفحة صريح في الداتا: hub (بتعدّ شجرتها) أو unit (بتعدّ عناصرها).

قرار المكتب (٢ يناير ٢٠٢٧): «البوابة لازم تعرف نوع الصفحة، مش تستنتجه». الاستنتاج من
عدد الكروت أو من المسار هو اللي خلّى ٢٣٧٩ رقم يبانوا غلط وهما صح.

الملف: data/page-types.json — يتولّد مرة ويتقرأ في البوابات. لو صفحة مش في الملف،
البوابة تفشل بدل ما تخمّن.

    python3 scripts/build_page_types.py [dist]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)


def main(argv):
    root = argv[0] if argv else 'dist'
    import importlib.util
    spec = importlib.util.spec_from_file_location('bh', os.path.join(HERE, 'build_hub_counts.py'))
    bh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bh)
    types = {}
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ('dist', '.git', 'node_modules')]
        if 'index.html' not in files:
            continue
        rel = os.path.relpath(os.path.join(dirpath, 'index.html'), root)
        types[rel] = 'hub' if bh.is_hub(root, rel) else 'unit'
    out = os.path.join(ROOT, 'data', 'page-types.json')
    json.dump(types, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
    print('page-types: %d صفحة (%d هاب · %d وحدة)'
          % (len(types), sum(1 for v in types.values() if v == 'hub'),
             sum(1 for v in types.values() if v == 'unit')))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
