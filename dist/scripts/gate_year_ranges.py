#!/usr/bin/env python3
"""بوابة السنة: مفيش مدى سنة بالشرطة العادية في نص سطري.

«2026-2027» جوّه نص عربي بيتقري «٢٠٢٧-٢٠٢٦» — الزائر بيشوف سنة غلط. الصيغة
المسموحة في النص السطري هي «2026/2027» (والأفضل جوّه <bdi>). خلية الجدول
(<td>/<th>) معزولة وبتتقري صح، وكذلك اللي جوّه <bdi>، و<script>/<style>/<title>.

البوابة بتتفحّص المخرَج النهائي (dist) مش الشجرة، عشان المدى ممكن يتولّد من
مصدر بيانات مش من ملف.

    python3 scripts/gate_year_ranges.py <site-dir>
"""
import glob, os, re, sys

SKIP = {'script', 'style', 'title', 'textarea', 'option', 'td', 'th', 'bdi'}
PAT = re.compile(r'\d{4}-\d{4}')
TAG = re.compile(r'<[^>]*>')
VOID = {'br', 'img', 'meta', 'link', 'input', 'hr', 'source', 'wbr', 'path', 'circle', 'use'}


def scan(s):
    bad, stack = [], []
    i = 0
    segs = []
    for m in TAG.finditer(s):
        segs.append((s[i:m.start()], list(stack)))
        t = m.group(0)
        mm = re.match(r'</\s*([a-zA-Z0-9]+)', t)
        if mm:
            name = mm.group(1).lower()
            if name in stack:
                while stack and stack.pop() != name:
                    pass
        else:
            mm = re.match(r'<\s*([a-zA-Z0-9]+)', t)
            if mm:
                name = mm.group(1).lower()
                if name not in VOID and not t.rstrip().endswith('/>'):
                    stack.append(name)
        i = m.end()
    segs.append((s[i:], list(stack)))
    for seg, st in segs:
        if set(st) & SKIP:
            continue
        for mm in PAT.finditer(seg):
            bad.append((mm.group(0), seg[max(0, mm.start() - 45):mm.end() + 25].strip()))
    return bad


import re


def main(root):
    total = 0
    files = 0
    samples = []
    for f in sorted(glob.glob(os.path.join(root, '**', 'index.html'), recursive=True)):
        s = open(f, encoding='utf-8').read()
        # نص الورقة مستخرج من الملف ومينفعش يتعدل: البوابة بتقيس كلام الموقع بس
        s = re.sub(r'<section class="paper-text"[^>]*>.*?</section>', '', s, flags=re.S)
        if '-' not in s:
            continue
        b = scan(s)
        if b:
            files += 1
            total += len(b)
            if len(samples) < 8:
                samples.append((f, b[0]))
    if not total:
        print('OK: مفيش مدى سنة بالشرطة العادية في نص سطري — كلها «2026/2027» أو في خلية/ـbdi')
        return 0
    print('FAIL: %d range(s) in inline text on %d page(s)' % (total, files))
    for f, (val, ctx) in samples:
        print('  %s  %s' % (f, ctx.replace('\n', ' ')))
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
