#!/usr/bin/env python3
"""gate_bidi_values — أي قيمة كلها أرقام ورموز جوه نص عربي لازم تلفّها <bdi dir="ltr">.

العيب اللي بتمنعه: «8:00 – 9:00» بتتعرض «9:00 – 8:00» في سياق RTL، و«٢٠٢٦/٢٠٢٧»
بتتعرض مقلوبة. الشكل بيبان منطقي، فمحدش بيلاحظه من الكود.

    python3 scripts/gate_bidi_values.py dist
Exit 0 = مفيش قيمة مقلوبة. 1 = فيه.
"""
import os, re, sys

PAT = re.compile(r'\d{1,4}\s*[–\-/←]\s*\d{1,4}')
BDI = re.compile(r'<bdi[^>]*dir="ltr"[^>]*>.*?</bdi>', re.S)


def main(root='dist'):
    bad = []
    total = 0
    for dp, _, fn in os.walk(root):
        for f in fn:
            if not f.endswith('.html'):
                continue
            p = os.path.join(dp, f)
            s = open(p, encoding='utf-8', errors='ignore').read()
            body = s.split('</head>', 1)[-1]
            body = re.sub(r'<script.*?</script>|<style.*?</style>', '', body, flags=re.S)
            body = BDI.sub(' ', body)
            plain = re.sub(r'<[^>]+>', ' ', body)
            for m in PAT.finditer(plain):
                total += 1
                if len(bad) < 15:
                    rel = '/' + os.path.relpath(p, root).replace(os.sep, '/')
                    ctx = plain[max(0, m.start() - 25):m.end() + 25]
                    bad.append((rel, re.sub(r'\s+', ' ', m.group(0)), re.sub(r'\s+', ' ', ctx)))
    if total:
        print('FAIL: %d قيمة أرقام+رموز بره bdi ltr' % total)
        for rel, val, ctx in bad:
            print('   %s | %s | …%s…' % (rel, val, ctx))
        return 1
    print('OK: مفيش قيمة أرقام+رموز بره bdi ltr')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
