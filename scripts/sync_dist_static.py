#!/usr/bin/env python3
"""sync_dist_static — كل ملف غير HTML في dist يبقى نسخة من المصدر.

`dist/` بيتبني بالنسخ مرة واحدة، وبعدها أي تعديل في ملف غير HTML في المصدر
(data/*.json، docs/*، files/*، scripts/*) مش بيوصل للـdist، فاللي بيترفع نسخة قديمة.
الخطوة دي بتنسخ المصدر على dist للملفات دي، والبوابة gate_dist_sync بتتأكد بعدها.

    python3 scripts/sync_dist_static.py [dist]
"""
import os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GENERATED = {'sitemap.xml', 'assets/data/search-index.json'}
# الملفات الثنائية مش بتتنسخ بالعافية: dist ممكن يكون فيه نسخة أكمل من المصدر
# (زي emt-g1s-0355.pdf: المصدر مقطوع عند ١ ميجابايت وdist كان كامل). الفرق فيها
# بيتصادم في البوابة عشان حد يقرر، مش بيتصلح بالنسخ في اتجاه واحد.
BINARY = ('.pdf', '.png', '.jpg', '.jpeg', '.webp', '.ico', '.zip', '.rar',
          '.woff', '.woff2', '.ttf', '.mp3', '.mp4')


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dist = args[0] if args else os.path.join(ROOT, 'dist')
    if not os.path.isabs(dist):
        dist = os.path.join(ROOT, dist)
    copied = 0
    for dp, _, fn in os.walk(dist):
        for f in fn:
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, dist).replace(os.sep, '/')
            if rel.endswith('.html') or rel in GENERATED or rel.lower().endswith(BINARY):
                continue
            src = os.path.join(ROOT, rel)
            if not os.path.exists(src):
                continue
            if open(src, 'rb').read() != open(p, 'rb').read():
                shutil.copyfile(src, p)
                copied += 1
    print('sync_dist_static: %d ملف غير HTML اتحدّث من المصدر' % copied)
    return 0


if __name__ == '__main__':
    sys.exit(main())
