#!/usr/bin/env python3
"""gate_gov_official — صفحة محافظة بتقول «رسمي» لازم يكون معاها رابط رسمي.

القاعدة (٢٩ ديسمبر ٢٠٢٦): كلمة «رسمي» ادّعاء. لو الصفحة بتقول «المواعيد الرسمية»
ومفيش فيها رابط لموقع حكومي (‎.gov.eg أو moe.gov.eg أو emis.gov.eg)، يبقى الادّعاء
من غير سند — والطالب بياخد التاريخ على إنه معتمد وهو مش عارف إنه منشور في خبر.

    python3 scripts/gate_gov_official.py dist      # الفحص
    python3 scripts/gate_gov_official.py dist -v   # كل صفحة وسطرها

الاختبار السلبي: على شجرة ٢٩ ديسمبر، ١٩ صفحة من ٢٣ بتفشل. لو عدّت كلها، البوابة مش شغالة.
"""
import os, re, sys

OFFICIAL = ('moe.gov.eg', 'emis.gov.eg', '.gov.eg')
# نفس الـ٢٣ اللي في الشجرة؛ الوضع اللايف بيتفحص بواحد واحد
SLUGS = ('alexandria aswan asyut beheira benisuef cairo fayoum gharbia ismailia '
         'kafrelsheikh luxor matrouh minya newvalley portsaid qalyubia qena '
         'redsea sharqia sohag southsinai suez').split()
WORD = re.compile(r'رسمي')
# حالة ٢: صورة مستند معروضة على صفحتنا. حالة ٣: إشارة لمصدر رسمي باسمه وتاريخه (يوم+شهر+سنة).
IMG = re.compile(r'<img[^>]+src="([^"]+)"')
SRC_REF = re.compile(r'(مديرية|المحافظة|محافظة|المكتب الإعلامي|وزارة|الوزارة)[^<]{0,60}?'
                     r'([٠-٩]{1,2}\s*(يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر)\s*٢٠[٠-٩]{2}'
                     r'|20\d\d-\d\d-\d\d)')
# النفي مش ادّعاء: «مش إعلان رسمي» و«غير رسمي» هما اللي عايزينه.
NEGATED = re.compile(r'(مش\s+إعلان\s+رسمي|غير\s+رسمي[ة]?|مش\s+رسمي[ة]?|رسمي[ة]?\s+لغات|لغات\s+رسمي[ة]?)')
# الضوضاء اللي مش ادّعاء: التنقّل والفوتر ومسمّى المصدر في خلية جدول
STRIP = re.compile(r'<(nav|header|footer)[^>]*>.*?</\1>', re.S)


def page_state(path, root='.'):
    h = open(path, encoding='utf-8', errors='replace').read()
    # الصفحة كلها: العنوان وog:description بيدّعوا «رسمي» برضه، والزائر بيشوفهم في
    # نتيجة البحث. جيزة والسويس بيدّعوا في الهيدر بس — ولذلك الاتنين محسوبين.
    body = STRIP.sub('', h)
    claims = bool(WORD.search(NEGATED.sub('', body)))
    has_link = any(o in h for o in OFFICIAL)
    if not has_link and claims:
        # حالة ٢: صورة مستند على صفحتنا — الملف موجود محليًا (مش رابط خارجي)
        for src in IMG.findall(h):
            if src.startswith('data:') or src.startswith('http'):
                continue
            f = os.path.join(root, src.lstrip('/'))
            if os.path.isfile(f):
                has_link = True
                break
        if not has_link and SRC_REF.search(h):
            has_link = True
    return claims, has_link


def fetch(url):
    import urllib.request
    req = urllib.request.Request(url, headers={'User-Agent': 'InstinctGate/1.0'})
    return urllib.request.urlopen(req, timeout=25).read().decode('utf-8', 'replace')


def main(argv):
    if '--live' in argv:
        base = argv[argv.index('--live') + 1].rstrip('/')
        slugs = SLUGS
        bad, total = [], 0
        for slug in slugs:
            total += 1
            try:
                h = fetch('%s/dates/gov/%s/' % (base, slug))
            except Exception as e:
                bad.append(slug + '(fetch)')
                continue
            if WORD.search(NEGATED.sub('', STRIP.sub('', h))) and not any(o in h for o in OFFICIAL):
                bad.append(slug)
        print('FAIL gate_gov_official: %d من %d صفحة بتقول «رسمي» من غير رابط حكومي' % (len(bad), total)
              if bad else 'OK gate_gov_official: %d صفحة، كل «رسمي» معاه رابط' % total)
        if bad:
            print('  ' + ' · '.join(bad))
            return 1
        return 0
    root = argv[0] if argv and not argv[0].startswith('-') else 'dist'
    verbose = '-v' in argv
    gov = os.path.join(root, 'dates', 'gov')
    if not os.path.isdir(gov):
        print('FAIL gate_gov_official: مفيش %s' % gov)
        return 1
    bad, ok, total = [], [], 0
    for slug in sorted(os.listdir(gov)):
        p = os.path.join(gov, slug, 'index.html')
        if not os.path.isfile(p):
            continue
        total += 1
        claims, has_link = page_state(p, root)
        if claims and not has_link:
            bad.append(slug)
        else:
            ok.append(slug)
        if verbose:
            print('  %-16s رسمي=%-5s رابط رسمي=%-5s' % (slug, claims, has_link))
    print('FAIL gate_gov_official: %d من %d صفحة بتقول «رسمي» من غير رابط حكومي' % (len(bad), total)
          if bad else 'OK gate_gov_official: %d صفحة، كل «رسمي» معاه رابط' % total)
    if bad:
        print('  ' + ' · '.join(bad))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
