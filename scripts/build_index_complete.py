#!/usr/bin/env python3
"""build_index_complete — الفهرس بيعرض كل ولاده.

`/special-needs/` كان بيوصل ٩ من ٢٢، و`/g/` ١٢ من ٢٠٩. الفهرس اللي مش بيعرض ولاده
مش فهرس، ده صفحة بتوهم الزائر إن القسم فاضي.

بيضيف بلوك واحد في آخر الصفحة فيه اللينكات الناقصة بس (المكتوب بالإيد بيفضل مكانه)،
وعنوان كل لينك = h1 الصفحة نفسها. idempotent بـmarker.

    python3 scripts/build_index_complete.py [--dry]
"""
import html, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGETS = ['/special-needs/', '/g/'] + ['/g/%s/' % d for d in sorted(os.listdir(os.path.join(ROOT, 'g')))
                                        if os.path.exists(os.path.join(ROOT, 'g', d, 'index.html'))]
OPEN, CLOSE = '<!-- indexcomplete:start -->', '<!-- indexcomplete:end -->'


def esc(s):
    return html.escape(s or '', quote=True)


def descendants(root, rel):
    base = os.path.join(root, rel.strip('/'))
    out = []
    for dp, _, fn in os.walk(base):
        if 'index.html' in fn and os.path.abspath(dp) != os.path.abspath(base):
            out.append('/' + os.path.relpath(dp, root).replace(os.sep, '/') + '/')
    return sorted(out)


def title_of(path):
    m = re.search(r'<h1[^>]*>(.*?)</h1>', open(path, encoding='utf-8').read(), re.S)
    return re.sub(r'<[^>]+>', '', m.group(1)).strip() if m else ''


def main():
    dry = '--dry' in sys.argv
    for rel in TARGETS:
        for base in ['', 'dist/']:
            idx = os.path.join(ROOT, base, rel.strip('/'), 'index.html')
            if not os.path.exists(idx):
                continue
            s = open(idx, encoding='utf-8').read()
            s = re.sub(re.escape(OPEN) + r'.*?' + re.escape(CLOSE) + r'\n?', '', s, flags=re.S)
            hrefs = {h if h.endswith('/') else h + '/' for h in re.findall(r'href="(/[^"#?:]*)"', s)}
            root = os.path.join(ROOT, base) if base else ROOT
            missing = [p for p in descendants(root, rel) if p not in hrefs]
            if not missing:
                print('%s (%s): مفيش ناقص' % (rel, base or 'source'))
                continue
            lis = ['<li><a href="%s">%s</a></li>' % (esc(p), esc(title_of(os.path.join(root, p.strip('/'), 'index.html')) or p))
                   for p in missing]
            blk = (OPEN + '\n<section class="related"><h2>كل الصفحات في القسم</h2><ul class="rel-list">\n'
                   + '\n'.join(lis) + '\n</ul></section>\n' + CLOSE)
            if not dry:
                open(idx, 'w', encoding='utf-8').write(s.replace('</main>', blk + '\n</main>', 1))
            print('%s (%s): +%d لينك' % (rel, base or 'source', len(missing)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
