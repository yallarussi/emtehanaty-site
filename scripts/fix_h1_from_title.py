#!/usr/bin/env python3
"""الـh1 بياخد نص العنوان من غير اللاحقة «| امتحاناتي».

العيب اللي بيمنعه: الـh1 كان بياخد العنوان من غير الصف (أو من غير نوع الورقة)،
فصفحات كتير بتشترك في نفس العنوان الظاهر. العنوان نفسه فريد والوصف فريد وخانة
الصف مكتوبة — الغلط في الـh1 بس، والـh1 هو اللي الطالب بيشوفه.

مفيش قص: تجربة سقف ٧٥ حرف على ٢٤١٤ صفحة طلعت ١٥ مجموعة مكررة و١٨٩ صفحة، لأن
القص من الشمال بيشيل الجزء اللي بيفرّق. لو الطول مشكلة في العرض، الحل CSS مش نص.

سنة الدراسة: العناوين بتكتبها بشَرطة (2026-2027) والـh1 بيكتبها بسلاش
(2026/2027)، فالسكربت بيحوّل الشَرطة لسلاش ويلفّها في <bdi> — نفس اللي ١١٧ صفحة
بتعمله دلوقتي، عشان الأرقام والرموز جوه نص عربي بتتقلب في العرض لو مش ملفوفة.

    python3 scripts/fix_h1_from_title.py [--only slug1,slug2] [--dry]
"""
import glob
import html
import os
import re
import sys

SUFFIX = '| امتحاناتي'
YEAR = re.compile(r'(?<![\d/])((?:1[89]|20)\d{2})-((?:1[89]|20)\d{2})(?![\d/])')


def h1_from_title(title_inner):
    t = html.unescape(re.sub(r'<[^>]+>', '', title_inner))
    t = re.sub(r'[\u00a0\s]+', ' ', t).strip()
    if t.endswith(SUFFIX):
        t = t[:-len(SUFFIX)].strip()
    t = html.escape(t, quote=False)

    def yr(m):
        a, b = m.group(1), m.group(2)
        if int(b) != int(a) + 1:
            return m.group(0)
        return '<bdi>%s/%s</bdi>' % (a, b)
    return YEAR.sub(yr, t)


def main(argv):
    only = None
    for i, a in enumerate(argv):
        if a == '--only' and i + 1 < len(argv):
            only = set(argv[i + 1].split(','))
    dry = '--dry' in argv
    pages = sorted(glob.glob('w/*/index.html'))
    changed, same, skipped = 0, 0, []
    for p in pages:
        slug = os.path.basename(os.path.dirname(p))
        if only and slug not in only:
            continue
        s = open(p, encoding='utf-8').read()
        m = re.search(r'<title>(.*?)</title>', s, re.S)
        if not m:
            skipped.append((slug, 'مفيش title'))
            continue
        want = h1_from_title(m.group(1))
        h = re.search(r'(<h1[^>]*>)(.*?)(</h1>)', s, re.S)
        if not h:
            skipped.append((slug, 'مفيش h1'))
            continue
        cur = h.group(2).strip()
        if cur == want:
            same += 1
            continue
        s2 = s[:h.start(2)] + want + s[h.end(2):]
        if not dry:
            open(p, 'w', encoding='utf-8').write(s2)
        changed += 1
    print('صفحات: %d | h1 اتغيّر: %d | مطابق خلاص: %d | متخطّي: %d'
          % (len(pages) if not only else len(only), changed, same, len(skipped)))
    for x in skipped[:5]:
        print('  ', x)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
