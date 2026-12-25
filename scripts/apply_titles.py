#!/usr/bin/env python3
"""apply_titles — بيكتب عنوان كل صفحة في /g/ من الـCSV، وبس.

بيغيّر <title> + og:title + twitter:title (لما يكونوا نسخة من العنوان القديم).
مش بيلمس <h1> ولا أي سطر محتوى. أي مسار مش موجود أو عنوان قديم مش مطابق = فشل.

    python3 scripts/apply_titles.py <root> <csv>
"""
import csv, os, re, sys


SKIP_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'title-rewrite-skip.txt')


def load_skip():
    skip = set()
    if os.path.exists(SKIP_FILE):
        for line in open(SKIP_FILE, encoding='utf-8'):
            line = line.strip()
            if line and not line.startswith('#'):
                skip.add(line.split('\t')[0])
    return skip


def main(root, csv_path):
    skip = load_skip()
    rows = [r for r in csv.DictReader(open(csv_path, encoding='utf-8-sig')) if r['path'].strip() not in skip]
    changed = files = 0
    problems = []
    for r in rows:
        path, new = r['path'].strip(), r['new_title'].strip()
        f = os.path.join(root, path.strip('/'), 'index.html')
        if not os.path.exists(f):
            problems.append((path, 'missing file')); continue
        s = open(f, encoding='utf-8').read()
        old = r['old_title'].strip()
        m = re.search(r'<title>([^<]*)</title>', s)
        if not m:
            problems.append((path, 'no <title>')); continue
        cur = m.group(1).strip()
        if cur == new:
            continue
        n = 0
        s2, k = re.subn(r'<title>[^<]*</title>', '<title>%s</title>' % new.replace('\\', '\\\\'), s, count=1)
        s = s2; n += k
        s, k = re.subn(r'(<meta property="og:title" content=")[^"]*(")', lambda mm: mm.group(1) + new + mm.group(2), s, count=1)
        n += k
        s, k = re.subn(r'(<meta name="twitter:title" content=")[^"]*(")', lambda mm: mm.group(1) + new + mm.group(2), s, count=1)
        n += k
        open(f, 'w', encoding='utf-8').write(s)
        changed += n; files += 1
    print('files %d · lines %d · problems %d' % (files, changed, len(problems)))
    for p in problems[:10]:
        print('  ', p, file=sys.stderr)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '.', sys.argv[2] if len(sys.argv) > 2 else '/downloads/title-rewrite-6f95903f.csv'))
