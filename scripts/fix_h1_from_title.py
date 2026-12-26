#!/usr/bin/env python3
"""الـh1 بياخد نص العنوان من غير اللاحقة «| امتحاناتي».

العيب اللي بيمنعه: ١٠٥٧ صفحة من ٢٤١٤ (٤٤٪) بتشترك في نفس العنوان الظاهر مع صفحة
تانية، لأن الـh1 كان بياخد العنوان من غير الصف. العنوان نفسه فريد والوصف فريد
وخانة الصف مكتوبة — الغلط في الـh1 بس، والـh1 هو اللي الطالب بيشوفه.

مفيش قص: تجربة سقف ٧٥ حرف على ٢٤١٤ صفحة طلعت ١٥ مجموعة مكررة و١٨٩ صفحة، لأن
القص من الشمال بيشيل الجزء اللي بيفرّق. لو الطول مشكلة في العرض، الحل CSS مش نص.

    python3 scripts/fix_h1_from_title.py [--only slug1,slug2] [--dry]
"""
import glob
import html
import os
import re
import sys

SUFFIX = ' | امتحاناتي'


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
        title = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip()
        want = title[:-len(SUFFIX)].strip() if title.endswith(SUFFIX) else title
        h = re.search(r'(<h1[^>]*>)(.*?)(</h1>)', s, re.S)
        if not h:
            skipped.append((slug, 'مفيش h1'))
            continue
        cur = html.unescape(re.sub(r'<[^>]+>', '', h.group(2))).strip()
        if cur == want:
            same += 1
            continue
        s2 = s[:h.start(2)] + html.escape(want, quote=False) + s[h.end(2):]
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
