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
# الضوضاء اللي مش ادّعاء: التنقّل والفوتر ومسمّى المصدر في خلية جدول
STRIP = re.compile(r'<(nav|header|footer)[^>]*>.*?</\1>', re.S)


def page_state(path):
    h = open(path, encoding='utf-8', errors='replace').read()
    body = STRIP.sub('', h)
    main = body.split('<main', 1)[-1].split('</main>', 1)[0] if '<main' in body else body
    claims = bool(WORD.search(main))
    has_link = any(o in h for o in OFFICIAL)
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
            body = STRIP.sub('', h)
            main_html = body.split('<main', 1)[-1].split('</main>', 1)[0] if '<main' in body else body
            if WORD.search(main_html) and not any(o in h for o in OFFICIAL):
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
        claims, has_link = page_state(p)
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
