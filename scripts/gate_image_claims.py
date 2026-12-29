#!/usr/bin/env python3
"""gate_image_claims — ادّعاء بصورة من غير صورة معروضة = فشل.

العيب اللي بيمنعه حصل تلات مرات في يوم واحد:
  - الغربية: «صورة معتمدة» ومفيش صورة.
  - الدقهلية: «صور مستندات مختومة» ومفيش صورة، ومفيش ختم في المستند أصلًا.
  - المنيا: «٥ صور رسمية» وصورة واحدة معروضة.

القاعدة: أي صفحة محافظة بتدّعي حاجة عن الصور لازم:
  ١. الصور اللي بتدعم الادّعاء تكون معروضة على الصفحة نفسها،
  ٢. ومستضافة عندنا (‎/assets/docs/‎) مش hotlink على موقع تاني،
  ٣. والملف موجود في الشجرة (يعني الـdeploy بيحمله).

«مختومة» كلمة ممنوعة: المستندات دي موقّعة مش مختومة، وأي صفحة بتقول مختومة بترجع فشل.

    python3 scripts/gate_image_claims.py dates/gov/*/index.html
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANNED = ['مختومة', 'مختوم']            # مفيش ختم على المستندات المنشورة
CLAIMS = ['صور مستندات', 'صور رسمية', 'صور جداول', 'صورة معتمدة', 'صور معتمدة']
COUNT = re.compile(r'([٠-٩\d]+)\s+صور')
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')


EXC = os.path.join(ROOT, 'scripts', 'image-claims-exceptions.txt')


def exceptions():
    out = {}
    if os.path.exists(EXC):
        for line in open(EXC, encoding='utf-8'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split('\t')
            if len(parts) >= 2:
                out[parts[0]] = parts[1]
    return out


def main(paths):
    fails = []
    exc = exceptions()
    for p in paths:
        s = open(p, encoding='utf-8').read()
        slug = os.path.basename(os.path.dirname(p))
        shown = re.findall(r'src="(/assets/docs/[^"]+)"', s)
        hot = [u for u in re.findall(r'<img[^>]+src="(https?://[^"]+)"', s)]
        local_missing = [u for u in shown if not os.path.exists(os.path.join(ROOT, u.lstrip('/')))]
        bad_words = [w for w in BANNED if w in s]
        claim_n = [int(n.translate(AR)) for n in COUNT.findall(s)]
        need = max(claim_n) if claim_n else 0
        claims = [c for c in CLAIMS if c in s]
        # صفحة بتدّعي إن عندها صور ومفيش ولا صورة معروضة = الادّعاء بلا دليل
        claim_no_image = bool(claims) and not shown
        ok = (not bad_words and not hot and not local_missing
              and len(set(shown)) >= need and not claim_no_image)
        line = '%s — %d صورة معروضة' % (slug, len(set(shown)))
        if claim_n:
            line += ' · الادّعاء بيقول %d' % need
        if ok:
            print('✅', line)
        elif slug in exc:
            print('⚠️ ', line, '— مستثناة: %s' % exc[slug])
        else:
            why = []
            if bad_words:
                why.append('كلمة ممنوعة: %s' % ' · '.join(bad_words))
            if hot:
                why.append('hotlink: %s' % ', '.join(hot[:2]))
            if local_missing:
                why.append('ملف مش في الشجرة: %s' % ', '.join(local_missing[:3]))
            if claim_no_image:
                why.append('بتدّعي «%s» ومفيش صورة معروضة' % claims[0])
            if len(set(shown)) < need:
                why.append('ادّعاء %d صورة والمعروض %d' % (need, len(set(shown))))
            print('❌', line, '—', ' · '.join(why))
            fails.append(slug)
    if fails:
        print('FAIL gate_image_claims: %d صفحة' % len(fails))
        return 1
    print('OK: كل ادّعاء عن الصور مدعوم بصورة معروضة ومستضافة عندنا')
    return 0


if __name__ == '__main__':
    args = sys.argv[1:] or sorted(glob.glob(os.path.join(ROOT, 'dates', 'gov', '*', 'index.html')))
    sys.exit(main(args))
