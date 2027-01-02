#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة هيدر صفحة الوحدة: كل رقم في الهيدر لازم يساوي العناصر اللي تحته.

السبب (٢ يناير ٢٠٢٧): `visual-impairment/g3s` كان هيدرها «١١٨ ورقة امتحان · ٣ نماذج
إجابة» والليستة ١٠٧ و٦. الرقم كان مكتوب بالإيد، والبوابات القديمة كانت بتقارن الهيدر
بالهيدر فبتعدّيه. الطالب بيقرا رقم مش موجود في الصفحة.

الصرامة لكل وحدة: مفيش «المجموع صح والتقسيم غلط». أي جزء مختلف = فشل، وأي نوع في
الليستة مالوش جزء في الهيدر = فشل.

الهاب مستثنى: بيعدّ شجرته (قرار المكتب)، وتعريف العناصر على الهاب حاجة تانية.

    python3 scripts/gate_header_counts.py dist
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(root='dist'):
    gc = load('gc', 'gate_counts.py')
    bh = load('bh', 'build_hub_counts.py')
    uh = load('uh', 'build_unit_header.py')
    groups = uh.kinds_groups(bh)
    bad = []
    checked = 0
    for dirpath, _, files in os.walk(root):
        if 'index.html' not in files:
            continue
        rel = os.path.relpath(os.path.join(dirpath, 'index.html'), root)
        if bh.is_hub(root, rel):
            continue
        items = gc.items_of(root, rel)
        if not items:
            continue
        s = open(os.path.join(root, rel), encoding='utf-8', errors='replace').read()
        m = uh.H2SUB.search(s)
        if not m:
            continue
        parts = uh.header_parts(m.group(2))
        if not any(p[0] == 'n' and bh.UNIT_KINDS.get(p[2]) for p in parts):
            continue          # صفحة هيدرها مش عدد أصلاً (أو «ملف» بس) — مش نطاق البوابة
        checked += 1
        want, changes, added = uh.build(m.group(2), items, groups, bh)
        if changes or added:
            bad.append((rel, len(items), changes, added))
    print('%s: صفحات وحدة %d · هيدر مش مطابق للعناصر %d'
          % ('FAIL' if bad else 'OK', checked, len(bad)))
    for rel, n, changes, added in bad[:15]:
        bits = ', '.join('%s %d→%d' % (l, a, b) for l, a, b in changes)
        if added:
            bits += (' | ناقص: ' + ', '.join('%s %d' % (l, c) for l, c in added))
        print('   ', rel, '| عناصر', n, '|', bits)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
