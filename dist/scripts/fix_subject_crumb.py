#!/usr/bin/env python3
"""آخر عنصر في الـbreadcrumb لازم يقول مادة الصفحة نفسها.

المادة بتيجي من حقل «المادة» في الصفحة. الصفحات اللي آخر عنصر عندها بيسيب
المادة خالص (نوع الامتحان أو «مواد متعددة» أو مكوّنات المادة) بنضيف عنصر
أخير بالمادة، ومن غير ما نلمس أي رابط موجود: العنصر الجديد بيبقى رابط لو
فيه صفحة تصنيف للمادة، ونص عادي لو مفيش.

    python3 scripts/fix_subject_crumb.py [--dry]
"""
import glob, html, os, re, sys

from subject_canon import canon, same


def norm(s):
    s = html.unescape(s or '')
    s = re.sub(r'[\u2010-\u2015\-–]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def hubs():
    out = {}
    for p in glob.glob('g/*/*/index.html'):
        grade = p.split('/')[1]
        s = open(p, encoding='utf-8').read()
        h = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
        if not h:
            continue
        name = norm(re.split(r'\s*[—–]\s*', re.sub('<[^>]+>', '', h.group(1)))[0])
        out.setdefault((grade, name), '/' + p.replace('/index.html', ''))
    return out


def grade_of(d):
    m = re.match(r'emt-(sng|)([a-z0-9]+)-', d)
    if not m:
        return None
    return m.group(2)


def main(dry):
    H = hubs()
    added = skipped = noc = 0
    for d in sorted(os.listdir('w')):
        p = os.path.join('w', d, 'index.html')
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf-8').read()
        m = re.search(r'(<div class="crumbs2">)(.*?)(</div>)', s, re.S)
        f = re.search(r'<th>المادة</th>\s*<td>(.*?)</td>', s, re.S)
        if not m or not f:
            noc += 1
            continue
        field = norm(re.sub('<[^>]+>', '', f.group(1)))
        if not field:
            noc += 1
            continue
        links = list(re.finditer(r'<a[^>]*>(.*?)</a>', m.group(2), re.S))
        cur = norm(re.sub('<[^>]+>', '', links[-1].group(1))) if links else norm(re.sub('<[^>]+>', '', m.group(2)))
        if same(cur, field):
            skipped += 1
            continue
        grade = grade_of(d)
        hub = H.get((grade, field)) if grade else None
        label = html.escape(field, quote=False)
        if hub:
            el = '<a href="https://emtehanaty.com%s/">%s</a>' % (hub, label)
        else:
            el = label
        body = m.group(2).rstrip() + ' / ' + el
        s2 = s[:m.start(2)] + body + s[m.end(2):]
        if not dry:
            open(p, 'w', encoding='utf-8').write(s2)
        added += 1
    print('subject crumb added: %d%s | already said the subject: %d | no crumb or no subject: %d'
          % (added, ' (dry)' if dry else '', skipped, noc))


if __name__ == '__main__':
    main('--dry' in sys.argv)
