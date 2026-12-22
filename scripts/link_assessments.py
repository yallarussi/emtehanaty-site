#!/usr/bin/env python3
"""كل ورقة توصل لصفحة تقييماتها — قاعدة، مش لينك بإيدي.

الصفحة الأم بتوصل للأوراق، والأوراق مش بترجع لها: ٣٢ صفحة تقييمات كان مفيش
حاجة في الموقع بتوصلها، لأن الأوراق اللي عليها مكانش فيها لينك الرجوع.

بيشتغل من الشجرة نفسها: كل صفحة تقييمات بتقول مين أوراقها، والسكريبت بيضيف
لينك الرجوع في أي ورقة ناقصها. تشغيله تاني مش بيغيّر حاجة (idempotent).

    python3 scripts/link_assessments.py <site-dir> [--dry]
"""
import glob, os, re, sys

LINK = '<p class="dim"><a href="/assessments/%s/%s/">كل تقييمات الأسبوع في %s — %s</a></p>'


def main(root, dry):
    added = pages = 0
    for p in sorted(glob.glob(os.path.join(root, 'assessments', '*', '*', 'index.html'))):
        grade, slug = p.split(os.sep)[-3:-1]
        s = open(p, encoding='utf-8').read()
        m = re.search(r'<title>تقييمات (.+?) — (.+?)(?: \| امتحاناتي)?</title>', s)
        if not m:
            print('SKIP (no title):', p)
            continue
        subject, grade_label = m.group(1).strip(), m.group(2).strip()
        href = '/assessments/%s/%s/' % (grade, slug)
        papers = sorted(set(re.findall(r'href="(/w/[^"]+)"', s)))
        for w in papers:
            f = os.path.join(root, w.strip('/'), 'index.html')
            if not os.path.exists(f):
                print('MISSING paper page:', w)
                continue
            t = open(f, encoding='utf-8').read()
            if href in t:
                continue
            link = LINK % (grade, slug, subject, grade_label)
            if '<p class="empty-note">' in t:
                t = t.replace('<p class="empty-note">', link + '\n<p class="empty-note">', 1)
            elif '</main>' in t:
                t = t.replace('</main>', link + '\n</main>', 1)
            else:
                print('NO ANCHOR:', w)
                continue
            if not dry:
                open(f, 'w', encoding='utf-8').write(t)
            added += 1
        pages += 1
    print('%d assessment pages · %d paper links added%s' % (pages, added, ' (dry run)' if dry else ''))
    return 0


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    sys.exit(main(args[0] if args else '.', '--dry' in sys.argv))
