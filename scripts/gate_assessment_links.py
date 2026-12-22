#!/usr/bin/env python3
"""كل ورقة لازم توصل لصفحة تقييماتها.

الصفحة الأم بتوصل للأوراق، والورقة مش بترجع لها = الصفحة الأم مش متوصّلة من حد.
ده حصل فعلًا: ٣٢ صفحة تقييمات كان مفيش حاجة في الموقع بتوصلها.

البوابة بتقرا الشجرة: كل صفحة تقييمات بتقول مين أوراقها، وكل ورقة لازم يكون
فيها لينك `/assessments/<صف>/<مادة>/`. مفيش قايمة مكتوبة بالإيد.

    python3 scripts/gate_assessment_links.py <site-dir>
"""
import glob, os, re, sys


def main(root):
    missing = []
    pages = 0
    for p in sorted(glob.glob(os.path.join(root, 'assessments', '*', '*', 'index.html'))):
        grade, slug = p.split(os.sep)[-3:-1]
        href = '/assessments/%s/%s/' % (grade, slug)
        s = open(p, encoding='utf-8').read()
        for w in sorted(set(re.findall(r'href="(/w/[^"]+)"', s))):
            f = os.path.join(root, w.strip('/'), 'index.html')
            if not os.path.exists(f):
                missing.append((w, href, 'paper page missing'))
                continue
            if href not in open(f, encoding='utf-8').read():
                missing.append((w, href, 'no back link'))
        pages += 1
    if missing:
        print('%d papers cannot reach their assessment page:' % len(missing))
        for w, href, why in missing[:10]:
            print('  %s -> %s (%s)' % (w, href, why))
        return 1
    print('OK: %d assessment pages, every paper links back' % pages)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '.'))
