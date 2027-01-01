#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""عناوين وأوصاف جديدة لصفحات /w/ — من حزمة المكتب (`data/titles_all.json`).

بيغيّر أربع حاجات بس: `<title>` · `og:title` · `<meta name="description">` · `og:description`.
**الـ`<h1>` مش بتلمس** (قرار المكتب: العنوان اللي بيظهر في البحث هو الـtitle، وكل صفحة
تتلمس بتزوّد مساحة الخطر).

    python3 scripts/apply_titles.py            # يطبّق
    python3 scripts/apply_titles.py --check    # بوابة: يتأكد إن الشجرة مطابقة للحزمة
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, 'data', 'titles_all.json')


def load():
    return json.load(open(PKG, encoding='utf-8'))


def esc(x):
    return (x.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
             .replace('"', '&quot;'))


def apply_row(slug, title, desc):
    p = os.path.join(ROOT, 'w', slug, 'index.html')
    if not os.path.isfile(p):
        return None, 'missing page'
    s = open(p, encoding='utf-8', errors='replace').read()
    before = s
    s = re.sub(r'<title>.*?</title>', '<title>%s</title>' % esc(title), s, count=1, flags=re.S)
    s = re.sub(r'(<meta property="og:title" content=")[^"]*(")',
               lambda m: m.group(1) + esc(title) + m.group(2), s, count=1)
    s = re.sub(r'(<meta name="description" content=")[^"]*(")',
               lambda m: m.group(1) + esc(desc) + m.group(2), s, count=1)
    s = re.sub(r'(<meta property="og:description" content=")[^"]*(")',
               lambda m: m.group(1) + esc(desc) + m.group(2), s, count=1)
    if s == before:
        return False, 'unchanged'
    open(p, 'w', encoding='utf-8').write(s)
    return True, 'changed'


def h1_of(s):
    m = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
    return re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', m.group(1))).strip() if m else ''


def title_of(s):
    m = re.search(r'<title>(.*?)</title>', s, re.S)
    return m.group(1) if m else ''


AR2EN = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')


def norm(s):
    """الأرقام عربية في الصفحة ولاتينية في الحزمة — المقارنة بعد التطبيع."""
    return (s or '').translate(AR2EN)


def check(rows):
    """بوابة: كل صفحة اتغيّرت لازم عنوانها يكون من الحزمة، والـh1 ما اتغيّرش."""
    problems = []
    by_slug = {r['slug']: r for r in rows}
    try:
        applied = json.load(open(os.path.join(ROOT, 'data', 'titles_applied.json'), encoding='utf-8'))
    except OSError:
        return 0, ['data/titles_applied.json مش موجود — مفيش تطبيق اتسجّل']
    for slug in applied:
        r = by_slug.get(slug)
        if not r:
            problems.append('%s — الصفحة متطبّقة والحزمة مش فيها' % slug)
            continue
        p = os.path.join(ROOT, 'w', slug, 'index.html')
        if not os.path.isfile(p):
            problems.append('%s — الصفحة مش موجودة' % slug)
            continue
        s = open(p, encoding='utf-8', errors='replace').read()
        t = title_of(s)
        if norm(t) not in (norm(r['title']), norm(esc(r['title']))):
            problems.append('%s — العنوان مش عنوان الحزمة' % slug)
            continue
        if 'امتحاناتي' in t:
            problems.append('%s — العنوان فيه «امتحاناتي»' % slug)
        if '  ' in t:
            problems.append('%s — العنوان فيه مسافتين' % slug)
        if len(re.findall(r'<title>', s)) != 1:
            problems.append('%s — أكتر من <title>' % slug)
        if len(re.findall(r'<meta name="description"', s)) != 1:
            problems.append('%s — الوصف مش واحد' % slug)
        d = re.search(r'<meta name="description" content="([^"]*)"', s)
        if not d or norm(d.group(1)) not in (norm(r['desc']), norm(esc(r['desc']))):
            problems.append('%s — الوصف مش وصف الحزمة' % slug)
    # الـh1: أي سطر اتغيّر وفيه <h1 = الصفحة اتلمست من مكان مش مسموح
    import subprocess
    diff = subprocess.run(['git', 'diff', '-U0', '--', 'w'], cwd=ROOT,
                          capture_output=True, text=True).stdout
    # تحويل الأرقام لعربي بيلمس نص الـh1 — مسموح، لأنه مش تغيير محتوى. أي فرق تاني
    # في الـh1 لسه فشل زي الأول (المقارنة بعد تطبيع الأرقام، مش بتجاهل السطر).
    minus = [norm(l[1:]) for l in diff.splitlines() if l[:1] == '-' and '<h1' in l]
    plus = [norm(l[1:]) for l in diff.splitlines() if l[:1] == '+' and '<h1' in l]
    if sorted(minus) != sorted(plus):
        for l in [l for l in diff.splitlines() if l[:1] in '+-' and '<h1' in l][:4]:
            problems.append('h1 اتغيّر في سطر: %s' % l[:80])
    return len(applied), problems


def main(argv):
    rows = load()
    if '--check' in argv:
        changed, problems = check(rows)
        print('صفحات مطابقة للحزمة: %d من %d' % (changed, len(rows)))
        for p in problems[:15]:
            print('  FAIL %s' % p)
        if problems:
            print('FAIL: %d مشكلة' % len(problems))
            return 1
        print('OK: كل العناوين والأوصاف من الحزمة، والـh1 زي ما هو')
        return 0
    applied = []
    done, missing, same = 0, [], 0
    for r in rows:
        ok, why = apply_row(r['slug'], r['title'], r['desc'])
        if ok is None:
            missing.append(r['slug'])
        elif ok:
            done += 1
            applied.append(r['slug'])
        else:
            same += 1
    ap = os.path.join(ROOT, 'data', 'titles_applied.json')
    prev = []
    if os.path.isfile(ap):
        prev = json.load(open(ap, encoding='utf-8'))
    json.dump(sorted(set(prev) | set(applied)), open(ap, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=0)
    print('اتغيّرت: %d · مطابقة أصلًا: %d · مش موجودة: %d' % (done, same, len(missing)))
    for m in missing[:10]:
        print('  MISSING %s' % m)
    return 1 if missing else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
