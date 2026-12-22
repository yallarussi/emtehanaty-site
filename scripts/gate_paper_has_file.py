#!/usr/bin/env python3
"""صفحة نوعها ورقة/امتحان لازم يكون فيها ملف.

الصفحة اللي بتوعد بورقة ومفيش فيها ولا لينك ملف (لا مستضاف عندنا ولا على موقع
الوزارة) مش صفحة ناقصة — دي وعد من غير حاجة وراه. ٣٣ صفحة طلعت كده في جرد
٢٢ ديسمبر.

البوابة بتقرا نوع الملف من الصفحة نفسها، وبعدين تدوّر على أي لينك ملف:
href لملف PDF (عندنا أو عند الوزارة) أو أي مسار /files/.

    python3 scripts/gate_paper_has_file.py <site-dir>
"""
import glob, os, re, sys

PAPER = ('ورقة', 'امتحان')


def main(root):
    bad = []
    n = 0
    for p in sorted(glob.glob(os.path.join(root, 'w', '*', 'index.html'))):
        s = open(p, encoding='utf-8').read()
        m = re.search(r'<th>نوع الملف</th><td>(.*?)</td>', s, re.S)
        kind = re.sub('<[^>]+>', '', m.group(1)).strip() if m else ''
        if not any(k in kind for k in PAPER):
            continue
        n += 1
        # أي ملف، مش PDF بس: فيه أوراق على موقع الوزارة بامتداد .rar
        has = re.search(r'href="[^"]*\.(?:pdf|rar|zip|docx?|xlsx?|pptx?)"', s, re.I) or '/files/' in s
        if not has:
            bad.append((p.split(os.sep)[-2], kind))
    if bad:
        print('%d of %d paper pages have no file link at all:' % (len(bad), n))
        for pid, kind in bad[:15]:
            print('  %-22s %s' % (pid, kind))
        return 1
    print('OK: %d paper pages, every one links to a file' % n)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '.'))
