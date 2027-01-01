#!/usr/bin/env python3
"""عدّادات عربي-هندي في p.h2sub — والأرقام اللي بتعرّف (سنة/ساعة) تفضل لاتيني.

    python3 scripts/arabic_indic_counters.py [--write] [paths...]

القاعدة (أمر المكتب): اللي بيعدّ → عربي-هندي. اللي بيعرّف (سنة، ساعة، تاريخ ميتا) → لاتيني.
كل رقم بيتلف في <bdi dir="ltr"> عشان ما يتقلبش في RTL.
"""
import glob, os, re, sys

AR = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')
H2 = re.compile(r'(<p class="h2sub"[^>]*>)(.*?)(</p>)', re.S)
BDI = re.compile(r'<bdi[^>]*>.*?</bdi>', re.S)
YEAR = re.compile(r'\b\d{4}/\d{4}\b')
TIME = re.compile(r'\b\d{1,2}:\d{2}\b')
NUM = re.compile(r'\d+')


def convert_text(t):
    keep = []
    def stash(m):
        keep.append(m.group(0))
        return f'\x00{len(keep)-1}\x00'
    t = YEAR.sub(stash, t)
    t = TIME.sub(stash, t)
    def num(m):
        return '<bdi dir="ltr">%s</bdi>' % m.group(0).translate(AR)
    t = NUM.sub(num, t)
    def restore(m):
        return '<bdi dir="ltr">%s</bdi>' % keep[int(m.group(1))]
    t = re.sub(r'\x00(\d+)\x00', restore, t)
    return t


def fix(h):
    out, changed = [], 0
    pos = 0
    for m in H2.finditer(h):
        out.append(h[pos:m.start()])
        body = m.group(2)
        if not re.search(r'\d', body):
            out.append(m.group(0)); pos = m.end(); continue
        # الأجزاء اللي جوّه bdi تتساب زي ما هي
        parts, last = [], 0
        for b in BDI.finditer(body):
            parts.append(convert_text(body[last:b.start()]))
            parts.append(b.group(0))
            last = b.end()
        parts.append(convert_text(body[last:]))
        # النصوص بس: أي جزء يبدأ بـ< يتساب زي ما هو (مش هنحوّل أرقام في href/class)
        safe = []
        for seg in re.split(r'(<[^>]+>)', ''.join(parts)):
            safe.append(seg if seg.startswith('<') else seg)
        new = ''.join(safe)
        if new != body:
            changed += 1
        out.append(m.group(1) + new + m.group(3))
        pos = m.end()
    out.append(h[pos:])
    return ''.join(out), changed


def main(write, roots):
    files = []
    for r in roots:
        files += glob.glob(os.path.join(r, '**', 'index.html'), recursive=True)
    files = sorted(set(files))
    touched = total = 0
    for f in files:
        h = open(f, encoding='utf-8').read()
        new, n = fix(h)
        if n:
            touched += 1; total += n
            if write:
                open(f, 'w', encoding='utf-8').write(new)
    print('files=%d touched=%d counters=%d' % (len(files), touched, total))


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    main('--write' in sys.argv, args or ['g', 'w'])
