#!/usr/bin/env python3
"""gate_source_caveat — أي جدول مصدره مش «بيان» ولا «جدول رسمي» لازم تحته سطر تحفّظ.

السبب (قرار المكتب ٢٨ ديسمبر ٢٠٢٦): جدول السويس اليومي (ملتزم نيوز ٢٠ ديسمبر) كان
بيقرا كأنه مؤكد — ٦ صفوف مواد بيومها من خبر واحد، ومفيش تحته أي سطر. والقيمة صح في
مصدرها، بس بتتقري غلط عند القارئ.

الاستثناء الوحيد: «جدول رسمي» و«بيان» — دول مصدرهم معتمد مش نقل.
سطر التحفّظ لازم يكون جوه ٤٠٠ حرف بعد نهاية الجدول، وفيه: «ما اتأكدتش» أو «مش مؤكد»
أو «مصدر واحد».

    python3 scripts/gate_source_caveat.py dist/dates/gov
"""
import glob, html, os, re, sys

EXEMPT = ('جدول رسمي', 'بيان')
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
CAVEAT = ('ما اتأكدتش', 'ما اتأكدش', 'مش مؤكد', 'مصدر واحد')
TBL = re.compile(r'<table class="tbl"[^>]*>.*?</table>', re.S)


def text_of(x):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', x)))


def main(base='dist/dates/gov'):
    pages = sorted(glob.glob(os.path.join(base, '*', 'index.html')))
    if not pages:
        print('FAIL: مفيش صفحات في %s' % base)
        return 1
    fails = 0
    checked = 0
    for p in pages:
        s = open(p, encoding='utf-8').read()
        bad = []
        for m in TBL.finditer(s):
            # الجدول اللي بيستشهد بمصدر هو اللي عليه الكلام. جدول من غير عمود «المصدر»
            # (زي «اللي مش عندنا») مش بيقول مصدره أصلًا، فمش هو المقصود.
            hdr = text_of(m.group(0).split('</tr>')[0])
            if 'المصدر' not in hdr:
                continue
            # جدول مواعيد = فيه عمود «من/إلى» (مدى) أو «التاريخ» (يوم بيوم).
            # «اللي مش عندنا» جدول قائمة مش جدول مواعيد، ومش بيقول مصدر تاريخ أصلًا.
            if not (('من' in hdr and 'إلى' in hdr) or 'التاريخ' in hdr):
                continue
            # لازم يكون جدول مواعيد فعلًا: فيه تاريخ في خلاياه. «اللي مش عندنا» جدول
            # قائمة صفوف مفيهاش تواريخ، مش جدول امتحانات، ومش هو المقصود بالتحفّظ.
            if not re.search(r'[٠-٩0-9]+\s*(يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر)',
                             text_of(m.group(0)).translate(AR)):
                continue
            head = s[:m.start()]
            h2 = re.findall(r'<h2>([^<]*)</h2>', head)
            label = text_of(h2[-1]) if h2 else ''
            if any(e in label for e in EXEMPT):
                continue
            checked += 1
            after = text_of(s[m.end():m.end() + 400])
            if not any(c in after for c in CAVEAT):
                bad.append(label[:60] or '(جدول بدون عنوان)')
        if bad:
            fails += 1
            print('FAIL %s — %d جدول من غير سطر تحفّظ: %s'
                  % (os.path.basename(os.path.dirname(p)), len(bad), ' · '.join(bad[:3])))
    if fails:
        print('فشل %d صفحة من %d (جداول غير معتمدة: %d)' % (fails, len(pages), checked))
        return 1
    print('OK: %d صفحة — كل جدول غير معتمد تحته سطر تحفّظ (%d جدول)' % (len(pages), checked))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist/dates/gov'))
