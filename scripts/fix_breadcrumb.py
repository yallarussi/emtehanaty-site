#!/usr/bin/env python3
"""الـbreadcrumb بيشاور على صفحة المادة الصح بعد ما المادة تتغيّر.

`apply_batch.py` بيغيّر خانة «المادة» ومش بيلمس الـbreadcrumb — والـbreadcrumb في
صفحات /w/ فيه لينك لصفحة المادة (`/g/<grade>/<subject>/`). لو المادة اتغيّرت واللينك
فضل على القديم، الزائر بيدوس مسار الصفحة فيروح قسم تاني، وجودل بتقرا الصفحة كإنها من
قسم مش قسمها.

الهدف بيتقرا من الشجرة نفسها: صفحة المادة اللي `<h1>` بتاعها يبدأ بالمادة الجديدة.
لقى واحدة بالظبط → يغيّر النص والـhref. لقى صفر أو أكتر من واحدة → يقف ويقول.

    python3 scripts/fix_breadcrumb.py <package-dir> [--dry]
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRUMBS = re.compile(r'(<div class="crumbs2">)(.*?)(</div>)', re.S)
LINK = re.compile(r'<a href="([^"]+)">([^<]*)</a>')


def hubs(grade, subject):
    """صفحات المادة في الصف اللي عنوانها يبدأ بالمادة — بالمسار."""
    out = []
    base = os.path.join(ROOT, 'g', grade)
    if not os.path.isdir(base):
        return out
    for d in sorted(os.listdir(base)):
        p = os.path.join(base, d, 'index.html')
        if not os.path.isfile(p):
            continue
        s = open(p, encoding='utf-8', errors='replace').read()
        m = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
        if not m:
            continue
        h1 = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip()
        if h1.startswith(subject):
            out.append('/g/%s/%s/' % (grade, d))
    return out


def main(pkg, dry):
    rows = json.load(open(os.path.join(pkg, 'pages.json'), encoding='utf-8'))
    changed, same, skipped, missing = [], [], [], []
    for r in rows:
        p = os.path.join(ROOT, r['p'].strip('/'), 'index.html')
        if not os.path.exists(p):
            missing.append(r['p'])
            continue
        s = open(p, encoding='utf-8').read()
        m = CRUMBS.search(s)
        if not m:
            skipped.append((r['p'], 'مفيش breadcrumb'))
            continue
        block = m.group(2)
        links = LINK.findall(block)
        grade = ''
        for href, _ in links:
            g = re.match(r'^(?:https://emtehanaty\.com)?/g/([^/]+)/?$', href)
            if g:
                grade = g.group(1)
        subject = (r.get('subject') or '').strip()
        if not subject:
            skipped.append((r['p'], 'مفيش مادة في الحزمة'))
            continue
        cur_subject = ''
        cm = re.search(r'<th>المادة</th>\s*<td>(.*?)</td>', s, re.S)
        if cm:
            cur_subject = html.unescape(re.sub(r'<[^>]+>', '', cm.group(1))).strip()
        if cur_subject == subject:
            same.append(r['p'])
            continue
        target = hubs(grade, subject)
        if len(target) != 1:
            skipped.append((r['p'], 'هدف مش واضح: %d صفحة مادة اسمها يبدأ بـ«%s»' % (len(target), subject)))
            continue
        want = target[0]
        # آخر لينك في الـbreadcrumb هو المادة
        if not links:
            skipped.append((r['p'], 'breadcrumb من غير لينكات'))
            continue
        href, text = links[-1]
        cur_path = re.sub(r'^https://emtehanaty\.com', '', href).rstrip('/') + '/'
        if cur_path == want and text.strip() == subject:
            same.append(r['p'])
            continue
        new_a = '<a href="%s">%s</a>' % (want, html.escape(subject, quote=False))
        old_text = text.strip()
        old_a = '<a href="%s">%s</a>' % (href, text)
        if old_a not in block:
            skipped.append((r['p'], 'مش لاقي اللينك بالشكل المتوقع'))
            continue
        block2 = block.replace(old_a, new_a, 1)
        s2 = s[:m.start(2)] + block2 + s[m.end(2):]
        if not dry:
            open(p, 'w', encoding='utf-8').write(s2)
        # كارت «كل أوراق …» في آخر الصفحة بيسمّي المادة القديمة وبيوصل على صفحتها
        cta = re.search(r'<a href="(https://emtehanaty\.com)?(/g/[^"]+/)">كل أوراق ([^<]*)</a>', s2)
        if cta and cta.group(2) != want and old_text:
            new_cta = '<a href="%s">كل أوراق %s</a>' % (want, subject)
            s2 = s2.replace(cta.group(0), new_cta, 1)
        changed.append((r['p'], text.strip() + ' → ' + subject, cur_path + ' → ' + want))
    print('حزمة: %s | صفحات: %d | breadcrumb اتصلّح: %d | مطابق خلاص: %d | متخطّي: %d | ناقص: %d'
          % (os.path.basename(pkg.rstrip('/')), len(rows), len(changed), len(same), len(skipped), len(missing)))
    for c in changed:
        print('    %s | %s | %s' % c)
    for w in skipped:
        print('    متخطّي', w)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], '--dry' in sys.argv))
