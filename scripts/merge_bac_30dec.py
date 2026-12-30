#!/usr/bin/env python3
"""دفعة البكالوريا — ٣٠ ديسمبر ٢٠٢٦ (حزمة المكتب `bac-merge-30dec`).

`/bac/activities-financialliteracy/` هي الصفحة الأساسية للثقافة المالية في البكالوريا،
و`/assessments/bac2/financial-literacy{,-english}/` بيتحوّلوا ٣٠١ عليها. الترتيب من
الحزمة: كروت ← crumb ← علامة «إنجليزي» ← تحويلات.

    python3 scripts/merge_bac_30dec.py --check
    python3 scripts/merge_bac_30dec.py --write
"""
import json, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, 'data', 'bac-merge-30dec.json')
OUT = os.path.join(ROOT, 'data', 'bac-merged-30dec.json')
AR = '٠١٢٣٤٥٦٧٨٩'
H2 = '<h2>تقييمات أسبوعية من الوزارة — الترم الأول 2026/2027</h2>'
CARD = ('<div class="file"><a class="file-t" href="%s">تقييم الأسبوع %s · %s · '
        '<span class="dim">وزارة التربية والتعليم</span></a>'
        '<a class="btn btn-s" href="%s">اعرض الملف</a></div>')
TARGET = '/bac/activities-financialliteracy/'
SKIP = {'.git', 'dist', 'node_modules', 'scripts'}


def ar(n):
    return ''.join(AR[int(c)] if c.isdigit() else c for c in str(n))


def read(p):
    return open(p, encoding='utf-8', errors='replace').read()


def write(p, s):
    open(p, 'w', encoding='utf-8').write(s)


def paper_meta(slug):
    s = read(os.path.join(ROOT, slug.strip('/'), 'index.html'))
    h1 = re.sub('<[^>]+>', '', re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S).group(1)).strip()
    w = re.search(r'الأسبوع\s*([٠-٩0-9]+)', h1)
    parts = [p.strip() for p in h1.split('·')]
    subject = parts[1].split(' — ')[0].strip() if len(parts) > 1 else ''
    return (w.group(1) if w else None), subject


def add_cards(html, pages):
    have = {h.rstrip('/') for h in re.findall(r'href="(/w/[^"]+)"', html)}
    missing = [p for p in pages if p.rstrip('/') not in have]
    block = []
    for slug in missing:
        w, subject = paper_meta(slug)
        if not w or not subject:
            raise SystemExit('FAIL: %s — أسبوع %s · مادة %s' % (slug, w, subject))
        block.append(CARD % (slug, w, subject, slug))
    if not block:
        return html, 0
    if H2 in html:
        i = html.index(H2) + len(H2)
        j = html.index('<div class="files">', i) + len('<div class="files">')
        return html[:j] + ''.join(block) + html[j:], len(block)
    m = re.search(r'<h2[^>]*>[^<]*الكتب[^<]*</h2>\s*<div class="files">(.*?)</div>\s*(?=<h2|</div>)', html, re.S)
    if not m:
        raise SystemExit('FAIL: مفيش بلوك كتب في الصفحة')
    end = m.end(1) + len('</div>')
    return html[:end] + '\n' + H2 + '<div class="files">' + ''.join(block) + '</div>\n' + html[end:], len(block)


def set_header(html, want):
    # الهيدر هنا رقمه نص عادي مش جوّه <bdi> («2 ملف · <bdi>2026/2027</bdi>»)
    m = re.search(r'(<p class="h2sub">\s*)([٠-٩0-9]+)', html)
    if not m:
        return html, False
    return html[:m.start(2)] + ar(want) + html[m.end(2):], True


def main(argv):
    write_mode = '--write' in argv
    pkg = json.load(open(PKG, encoding='utf-8'))
    p1 = pkg['part1_cards']
    pages = p1['to_add_arabic']['pages'] + p1['to_add_english']['pages']
    tp = os.path.join(ROOT, TARGET.strip('/'), 'index.html')
    html = read(tp)
    new, added = add_cards(html, pages)
    cards = {h.rstrip('/') for h in re.findall(r'href="(/w/[^"]+)"', new)}
    new, ok = set_header(new, len(cards))
    problems = []
    if not ok:
        problems.append('مفيش رقم في الهيدر')
    if len(cards) != p1['header_must_equal']:
        problems.append('عدد الكروت %d والمطلوب %d' % (len(cards), p1['header_must_equal']))
    missing = [p for p in pages if p.rstrip('/') not in cards]
    if missing:
        problems.append('ورق ناقص: %s' % missing[:3])
    print('%s: %d كارت جديد على %s · الكروت بعدها %d' % ('اتضاف' if write_mode else 'هيتضاف', added, TARGET, len(cards)))
    if problems:
        print('FAIL: ' + ' · '.join(problems))
        return 1

    # ٣) علامة «إنجليزي»: نص الكارت في صفحة البكالوريا + عنوان الورقة
    p3 = pkg['part3_english_label']
    wpath = os.path.join(ROOT, p3['w_page'].strip('/'), 'index.html')
    for p, subs in ((tp, [(p3['card_old'], p3['card_new'])]),
                    (wpath, [(p3['title_old'], p3['title_new']),
                             (p3['card_old'].replace('2026/2027', '2026/2027'), p3['card_new'])])):
        s = read(p)
        for a, b in subs:
            s = s.replace(a, b)
        if write_mode:
            write(p, s)

    # ٢) الـcrumb: نفس بلوك الورقة العربي (٣ مستويات، كلهم صفحات موجودة)
    ref = read(wpath)
    crumb = re.search(r'<div class="crumbs2">.*?</div>', ref, re.S).group(0)
    fixed = 0
    for slug in pkg['part2_crumb']['applies_to']['w_pages']:
        p = os.path.join(ROOT, slug.strip('/'), 'index.html')
        s = read(p)
        m = re.search(r'<div class="crumbs2">.*?</div>', s, re.S)
        if not m or m.group(0) == crumb:
            continue
        fixed += 1
        if write_mode:
            write(p, s[:m.start()] + crumb + s[m.end():])
    print('crumb اتصلّح على %d ورقة (المرجع: %s)' % (fixed, p3['w_page']))

    # ٤) التحويلات + شيل الصفحتين + اللينكات الداخلية
    rows = []
    for part in pkg['part4_redirects']:
        rows.append({'assess_page': part['from'], 'target': part['to'], 'code': part['code'],
                     'papers': [p for p in pkg['part2_crumb']['applies_to']['w_pages']]})
    red_p = os.path.join(ROOT, '_redirects')
    red = read(red_p)
    have = {l.split()[0] for l in red.splitlines() if l.strip() and not l.startswith('#')}
    add = [r for r in rows if r['assess_page'] not in have]
    if add and write_mode:
        block = ['# ٣٠ ديسمبر ٢٠٢٦: البكالوريا — الثقافة المالية على /bac/activities-financialliteracy/']
        block += ['%s  %s  301' % (r['assess_page'], r['target']) for r in add]
        write(red_p, red.rstrip('\n') + '\n' + '\n'.join(block) + '\n')
    removed = 0
    for r in rows:
        d = os.path.join(ROOT, r['assess_page'].strip('/'))
        if os.path.isdir(d):
            removed += 1
            if write_mode:
                shutil.rmtree(d)
    link_fixed = 0
    for dp, dirs, fn in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for f in fn:
            if not f.endswith(('.html', '.json', '.js', '.xml', '.txt')):
                continue
            p = os.path.join(dp, f)
            s = read(p)
            o = s
            for r in rows:
                if r['assess_page'] in s and p != os.path.join(ROOT, r['assess_page'].strip('/'), 'index.html'):
                    link_fixed += s.count(r['assess_page'])
                    s = s.replace(r['assess_page'], r['target'])
            if s != o and write_mode:
                write(p, s)
    print('مجلدات اتشالت: %d · قواعد ٣٠١ جديدة: %d · لينكات اتحوّلت: %d · _redirects: %d'
          % (removed, len(add), link_fixed, len(have) + len(add)))
    if write_mode:
        if new != html:
            write(tp, new)
        json.dump({'generated': '2026-12-30', 'target': TARGET, 'cards_after': len(cards),
                   'redirects': rows}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('اتكتب: %s' % OUT)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
