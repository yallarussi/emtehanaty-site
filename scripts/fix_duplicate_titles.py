#!/usr/bin/env python3
"""عنوانين متطابقين لصفحتين مختلفتين: العنوان بياخد الصف اللي بيفرّقهم.

القاعدة: لو الصفحتين نفس المادة ونفس السنة وبيفرقهم الصف، العنوان بيزود
«— الصف». ولو مفيش حاجة بتفرّقهم، السكربت بيقف ويقول، مش بيخترع.

    python3 scripts/fix_duplicate_titles.py [--dry]
"""
import collections, os, re, sys


def rows():
    out = []
    for d in sorted(os.listdir('w')):
        p = os.path.join('w', d, 'index.html')
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf-8').read()
        t = re.search(r'<title>(.*?)</title>', s, re.S)
        if not t:
            continue
        g = re.search(r'<th>الصف</th>\s*<td>(.*?)</td>', s, re.S)
        out.append({'dir': d, 'title': t.group(1).strip(),
                    'grade': re.sub('<[^>]+>', '', g.group(1)).strip() if g else ''})
    return out


def main(dry):
    rs = rows()
    groups = collections.defaultdict(list)
    for r in rs:
        groups[r['title']].append(r)
    fixed = stuck = 0
    for title, pages in groups.items():
        if len(pages) < 2:
            continue
        grades = {p['grade'] for p in pages}
        if len(grades) < 2 or '' in grades:
            stuck += 1
            print('STUCK %s  %s' % (title[:60], [p['dir'] for p in pages]))
            continue
        for p in pages:
            plain = re.sub(r'\s*\|\s*امتحاناتي\s*$', '', title).strip()
            new = '%s — %s' % (plain, p['grade'])
            fp = os.path.join('w', p['dir'], 'index.html')
            s = open(fp, encoding='utf-8').read()
            s = s.replace('<title>%s</title>' % title, '<title>%s | امتحاناتي</title>' % new, 1)
            h = re.search(r'(<h1[^>]*>)(.*?)(</h1>)', s, re.S)
            if h:
                s = s[:h.start(2)] + new + s[h.end(2):]
            if not dry:
                open(fp, 'w', encoding='utf-8').write(s)
            fixed += 1
    print('titles given their grade: %d%s | groups with nothing to tell them apart: %d'
          % (fixed, ' (dry)' if dry else '', stuck))


if __name__ == '__main__':
    main('--dry' in sys.argv)
