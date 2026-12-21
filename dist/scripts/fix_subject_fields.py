#!/usr/bin/env python3
"""الـbreadcrumb والفهرس بياخدوا المادة من حقل «المادة» في الصفحة، مش من المسار.

    python3 scripts/fix_subject_fields.py [--dry]

المادة الصح بتيجي من الحزمة وبتتكتب في حقل «المادة». الـbreadcrumb وفهرس البحث
كانوا بيعيدوا الاشتقاق من مسار الملف (_AR/_EN)، فبقوا يقولوا حاجة والصفحة تقول
حاجة تانية. السكربت بيوحّدهم على الحقل، وبيسيب أي صفحة مالهاش تصنيف مطابق
ويقول عددها.
"""
import os, re, sys, html, glob, collections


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
        raw = re.sub('<[^>]+>', '', h.group(1))
        name = norm(re.split(r'\s*[—–]\s*', raw)[0])
        out.setdefault((grade, name), '/' + p.replace('/index.html', ''))
    return out


def main(dry):
    H = hubs()
    fixed = nohub = plain = 0
    missing = collections.Counter()
    for d in sorted(os.listdir('w')):
        p = os.path.join('w', d, 'index.html')
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf-8').read()
        m = re.search(r'(<div class="crumbs2">)(.*?)(</div>)', s, re.S)
        sub = re.search(r'<th>المادة</th>\s*<td>(.*?)</td>', s, re.S)
        if not m or not sub:
            continue
        gm = re.search(r'href="/g/([a-z0-9]+)/"', m.group(2))
        if not gm:
            continue
        grade = gm.group(1)
        subject = norm(re.sub('<[^>]+>', '', sub.group(1)))
        hub = H.get((grade, subject))
        links = list(re.finditer(r'<a[^>]*href="([^"]*)"[^>]*>(.*?)</a>', m.group(2), re.S))
        if not links:
            continue
        last = links[-1]
        cur_text = norm(re.sub('<[^>]+>', '', last.group(2)))
        cur_href = last.group(1)
        if not hub:
            # المادة مالهاش صفحة تصنيف: آخر عنصر في الـbreadcrumb يبقى نص عادي
            # بنفس مادة الصفحة، مش رابط لمكان تاني ومش كلمة مختلفة.
            nohub += 1
            missing[subject] += 1
            if cur_text == subject:
                continue
            repl = html.escape(subject, quote=False)
            body = m.group(2)[:last.start()] + repl + m.group(2)[last.end():]
            s = s[:m.start(2)] + body + s[m.end(2):]
            if not dry:
                open(p, 'w', encoding='utf-8').write(s)
            plain += 1
            continue
        want_href = 'https://emtehanaty.com' + hub + '/'
        if cur_text == subject and cur_href.rstrip('/').endswith(hub.rstrip('/')):
            continue
        new_a = '<a href="%s">%s</a>' % (want_href, html.escape(subject, quote=False))
        body = m.group(2)[:last.start()] + new_a + m.group(2)[last.end():]
        s = s[:m.start(2)] + body + s[m.end(2):]
        if not dry:
            open(p, 'w', encoding='utf-8').write(s)
        fixed += 1
    print('breadcrumb relinked: %d | set to plain text (no category page): %d%s | no category page: %d (%d subjects)'
          % (fixed, plain, ' (dry)' if dry else '', nohub, len(missing)))
    if missing:
        print('  top:', missing.most_common(6))


if __name__ == '__main__':
    main('--dry' in sys.argv)
