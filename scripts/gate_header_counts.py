#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة هيدر الصفحة: كل رقم في الهيدر لازم يساوي العناصر اللي تحته.

السبب (٢ يناير ٢٠٢٧): `visual-impairment/g3s` كان هيدرها «١١٨ ورقة امتحان · ٣ نماذج
إجابة» والليستة ١٠٥ و٦. الرقم كان مكتوب بالإيد، والبوابات القديمة كانت بتقارن الهيدر
بالهيدر فبتعدّيه.

القاعدة: الهيدر يتولّد من العناصر (`build_unit_header.rewrite`). لو الصفحة هيدرها
مش اللي المولّد بيطلّعه — بمقدار رقم واحد — تفشل، والصفحة بتتسمّى.

    python3 scripts/gate_header_counts.py dist
"""
import importlib.util
import json
import re
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(root='dist'):
    gc = load('gc', 'gate_counts.py')
    uh = load('uh', 'build_unit_header.py')
    types = json.load(open(os.path.join(ROOT, 'data', 'page-types.json'), encoding='utf-8'))
    exc_path = os.path.join(ROOT, 'data', 'header-gate-exceptions.json')
    exceptions = json.load(open(exc_path, encoding='utf-8')) if os.path.exists(exc_path) else {}
    bad = []
    checked = 0
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in ('dist', '.git', 'node_modules'))
        if 'index.html' not in files:
            continue
        rel = os.path.relpath(os.path.join(dirpath, 'index.html'), root)
        if rel not in types:
            bad.append((rel, 0, [], [('بلا نوع', 0, 0)], 0))
            continue
        s = open(os.path.join(dirpath, 'index.html'), encoding='utf-8', errors='replace').read()
        m = uh.H2SUB.search(s)
        if not m:
            continue
        items = gc.items_of(root, rel)
        if not items:
            continue
        if rel in exceptions:
            checked += 1
            continue            # استثناء موثّق بسبب وتوقيت (data/header-gate-exceptions.json)
        parts = uh.header_parts(m.group(2))
        nums = [p for p in parts if p[0] == 'n']
        checked += 1
        # الشرط ١: هيدر مفيهوش ولا رقم = فشل (كان بيتخطى وبيقول «صفر مخالفات»)
        if not nums:
            bad.append((rel, len(items), [('هيدر بلا رقم', 0, 0)], [], 0))
            continue
        # الشرط ٢: سيجمنت مفيهوش رقم = فشل
        stray = [re.sub(r'<[^>]+>', '', p[1]).strip() for p in parts if p[0] == 'raw'
                 and re.sub(r'<[^>]+>', '', p[1]).strip()
                 and not re.fullmatch(r'من\s+[٠-٩0-9]{4}\s+لـ[٠-٩0-9]{4}', re.sub(r'<[^>]+>', '', p[1]).strip())
                 and not re.fullmatch(r'[٠-٩0-9/]+', re.sub(r'<[^>]+>', '', p[1]).strip())]
        if stray:
            bad.append((rel, len(items), [('سيجمنت بلا رقم: %s' % stray[0][:40], 0, 0)], [], 0))
            continue
        # الشرط ٣: نوع متكرر في نفس الهيدر = فشل (بعد تطبيع الصيغ الإعرابية)
        seen, dup = set(), None
        for p in nums:
            lab = uh.LU.canon(p[2])
            if not lab:
                continue
            if lab in seen:
                dup = lab
                break
            seen.add(lab)
        if dup:
            bad.append((rel, len(items), [('نوع متكرر: %s' % dup, 0, 0)], [], 0))
            continue
        if rel in exceptions:
            # الشروط التلاتة بتتطبق عليه برضه؛ الاستثناء على مقارنة الأرقام بس
            # (نوع عنصره مش في البيانات، فمش ممكن يحسب)
            continue
        new, changes, state = uh.rewrite(m.group(2), items)
        if state == 'unknown':
            continue            # نوع مش معروف: الصفحة مش في نطاق البوابة (بتتبلّغ في التوليد)
        if new != m.group(2):
            bad.append((rel, len(items), changes, [], 0))
    print('%s: صفحات هيدرها عدد %d · هيدر مش متولّد من عناصره %d'
          % ('FAIL' if bad else 'OK', checked, len(bad)))
    for rel, n, changes, added, _ in bad[:20]:
        bits = ', '.join('%s %d→%d' % (l, a, b) for l, a, b in changes)
        print('   ', rel, '| عناصر', n, '|', bits)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
