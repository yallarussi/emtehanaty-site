#!/usr/bin/env python3
"""السنة في نص سطري بتتقلب: «2026-2027» بيتقري «٢٠٢٧-٢٠٢٦» في RTL.

الصيغة في النص السطري تبقى «2026/2027» جوّه <bdi>. خلية الجدول مستثناة
(معزولة، بتتقري صح)، وكذلك <bdi> اللي فيه الشرطة العادية، و<script>/<style>/
<title>/سمات الوسوم.

    python3 scripts/fix_year_ranges.py [--dry]
"""
import glob, os, re, sys

SKIP = {'script', 'style', 'title', 'textarea', 'option', 'td', 'th'}
PAT = re.compile(r'(\d{4})-(\d{4})')
TAG = re.compile(r'<[^>]*>')
VOID = {'br', 'img', 'meta', 'link', 'input', 'hr', 'source', 'wbr', 'path', 'circle', 'use'}


def rewrite(s):
    out, i, stack, changed = [], 0, [], 0
    for m in TAG.finditer(s):
        seg = s[i:m.start()]
        if not (set(stack) & SKIP):
            inbdi = 'bdi' in stack
            def rep(mm):
                nonlocal changed
                changed += 1
                if inbdi:
                    return '%s/%s' % (mm.group(1), mm.group(2))
                return '<bdi>%s/%s</bdi>' % (mm.group(1), mm.group(2))
            seg = PAT.sub(rep, seg)
        out.append(seg)
        out.append(m.group(0))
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
    seg = s[i:]
    if not (set(stack) & SKIP):
        inbdi = 'bdi' in stack
        def rep2(mm):
            nonlocal changed
            changed += 1
            if inbdi:
                return '%s/%s' % (mm.group(1), mm.group(2))
            return '<bdi>%s/%s</bdi>' % (mm.group(1), mm.group(2))
        seg = PAT.sub(rep2, seg)
    out.append(seg)
    return ''.join(out), changed


def main():
    dry = '--dry' in sys.argv
    files = 0; total = 0; samples = []
    for f in sorted(glob.glob('**/index.html', recursive=True)):
        if f.startswith(('dist/', '__test/')) or '/__test/' in f:
            continue
        s = open(f, encoding='utf-8').read()
        if not PAT.search(s):
            continue
        new, n = rewrite(s)
        if not n:
            continue
        files += 1; total += n
        if not dry:
            open(f, 'w', encoding='utf-8').write(new)
        if len(samples) < 3:
            import difflib
            a = [x for x in re.split(r'(?<=>)', s) if PAT.search(x)]
            b = [x for x in re.split(r'(?<=>)', new) if 'bdi>' in x and '/' in x]
            samples.append((f, a[:2], b[:2]))
    print('files:', files, '| ranges rewritten:', total, '| dry:', dry)
    for f, a, b in samples:
        print('---', f)
        print('  before:', ' '.join(x.strip()[:160] for x in a))
        print('  after :', ' '.join(x.strip()[:160] for x in b))


if __name__ == '__main__':
    main()
