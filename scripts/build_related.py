#!/usr/bin/env python3
"""build_related — حلقة الصف + بلوكين «ورق تاني» و«الصف كامل» على كل صفحة `/w/`.

المشكلة اللي بتحلها: ٣٨٠ صفحة مفيش أي لينك داخل جاي عليها، و١٤٧١ مش موصولة من أي صفحة `/g/`.
الاختيار الساذج («أقرب ٦») بيخلّي نفس الأسماء تتكرر والورق التاني يفضل يتيم، فالحل حلقة:

    لكل صف: رتّب صفحاته بـ(المادة، السنة، النوع، المسار)
             وكل صفحة توصل للتلات اللي بعدها بالترتيب الدائري.

الكتابة في المصدر (`w/<slug>/index.html`) مش في `dist`، لأن `gate_dist_sync` بترفض أي
فرق بين الاتنين مش من التحويلات المعروفة. البلوك بيستبدل نفسه لو موجود (idempotent).

    python3 scripts/build_related.py --dry      # قياس بس، مفيش كتابة
    python3 scripts/build_related.py            # يكتب في المصدر
"""
import html, json, os, re, sys, zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, 'assets', 'data', 'search-index.json')
HUBS = os.path.join(ROOT, 'scripts', 'subject-hubs.json')
AR = {'الثالث الثانوي': 'g3s'}
DATES = {'g1p': '/dates/g1p/', 'g1s': '/dates/g1s/', 'g2p': '/dates/g2p/', 'g2s': '/dates/g2s/',
         'g3p': '/dates/g3p/', 'g5p': '/dates/g5p-g6p/', 'g6p': '/dates/g5p-g6p/',
         'p1': '/dates/p1-p3/', 'p2': '/dates/p1-p3/', 'p3': '/dates/p1-p3/', 'p4': '/dates/p4/'}
MARK_OPEN = '<!-- related:start -->'
MARK_CLOSE = '<!-- related:end -->'


def esc(s):
    return html.escape(s or '', quote=True)


def grade_of(r):
    g = (r.get('g') or '').strip()
    if g in AR:
        return AR[g]
    if g and re.fullmatch(r'[a-z0-9]+', g):
        return g
    m = re.match(r'/w/emt-([a-z0-9]+)-[0-9a-f]{6}/', r['p'])
    return m.group(1) if m else '?'


def grade_name(g):
    p = os.path.join(ROOT, 'g', g, 'index.html')
    if os.path.exists(p):
        m = re.search(r'<h1[^>]*>(.*?)</h1>', open(p, encoding='utf-8').read(), re.S)
        if m:
            return re.sub(r'<[^>]+>', '', m.group(1)).strip()
    return g


def title_html(t):
    """عنوان الصفحة زي ما هو، ومدى السنة معزول في <bdi> عشان يتقري صح (بوابة السنة)."""
    return re.sub(r'(\d{4}-\d{4})', r'<bdi dir="ltr">\1</bdi>', esc(t))


def gz(b):
    return len(zlib.compress(b, 9))


def build():
    rows = [r for r in json.load(open(INDEX, encoding='utf-8'))
            if (r.get('p') or '').startswith('/w/')]
    hubs = json.load(open(HUBS, encoding='utf-8'))
    by_grade, by_group = {}, {}
    for r in rows:
        g = grade_of(r)
        by_grade.setdefault(g, []).append(r)
        by_group.setdefault((g, (r.get('s') or '').strip()), []).append(r)
    ring = {}
    for g, rs in by_grade.items():
        rs.sort(key=lambda r: ((r.get('s') or ''), str(r.get('y') or ''), (r.get('k') or ''), r['p']))
        n = len(rs)
        for i, r in enumerate(rs):
            nb = []
            for k in (1, 2, 3):
                if n > 1:
                    j = (i + k) % n
                    if j != i and rs[j]['p'] not in [x['p'] for x in nb]:
                        nb.append(rs[j])
            ring[r['p']] = nb
    return rows, by_grade, by_group, ring, hubs


def blocks(r, by_group, ring, hubs):
    g = grade_of(r)
    s = (r.get('s') or '').strip()
    me = r['p']
    # بلوك ١: ٣ من نفس (الصف + المادة) الأقرب بـ(السنة، النوع)، وبعدين الحلقة
    same = [x for x in by_group.get((g, s), []) if x['p'] != me]
    same.sort(key=lambda x: (str(x.get('y') or '') == str(r.get('y') or ''), x.get('k') == r.get('k'),
                             str(x.get('y') or ''), x['p']))
    picks, seen = [], {me}
    for x in same:
        if len(picks) >= 3:
            break
        if x['p'] not in seen:
            picks.append(x); seen.add(x['p'])
    for x in ring.get(me, []):
        if len(picks) >= 6:
            break
        if x['p'] not in seen:
            picks.append(x); seen.add(x['p'])
    if not picks:
        return ''
    lis = []
    for x in picks:
        yr = str(x.get('y') or '').strip()
        if re.fullmatch(r'\d{4}-\d{4}', yr):
            # «2026-2027» في نص عربي بيتقري بالعكس — الصيغة المسموحة في النص السطري 2026/2027
            yr = yr.replace('-', '/')
        meta = ' · '.join(p for p in [grade_name(g), (x.get('s') or '').strip(),
                                       yr, (x.get('k') or '').strip()] if p)
        lis.append('<li><a href="%s">%s</a> <span class="rel-meta">%s</span></li>'
                   % (esc(x['p']), title_html(x.get('t') or x['p']), esc(meta)))
    out = ['<section class="related" aria-labelledby="rel-h">',
           '<h2 id="rel-h">ورق تاني من نفس المادة والصف</h2>',
           '<ul class="rel-list">'] + lis + ['</ul></section>']
    # بلوك ٢: الصف كامل (٥ لينكات)
    nav = ['<li><a href="/g/%s/">كل ورق %s</a></li>' % (g, esc(grade_name(g)))]
    sub = (hubs.get(g) or {}).get(s)
    if sub and os.path.exists(os.path.join(ROOT, sub.strip('/'), 'index.html')):
        nav.append('<li><a href="%s">كل ورق %s — %s</a></li>' % (esc(sub), esc(s), esc(grade_name(g))))
    # صفحة مواعيد الصف نفسه بالمسار الكامل — الأنكور (/dates/#g1p) بيبعت الإشارة
    # لـ/dates/ نفسها، والصفحة اللي المفروض تترتب هي /dates/<الصف>/. ولو مش موجودة، مفيش لينك.
    dp = DATES.get(g)
    if dp and os.path.exists(os.path.join(ROOT, dp.strip('/'), 'index.html')):
        nav.append('<li><a href="%s">مواعيد امتحانات %s — الترم الأول ٢٠٢٧</a></li>'
                   % (dp, esc(grade_name(g))))
    nav.append('<li><a href="/g/">كل الصفوف</a></li>')
    nav.append('<li><a href="/">المكتبة كلها</a></li>')
    out += ['<section class="related related--nav" aria-labelledby="relnav-h">',
            '<h2 id="relnav-h">الصف كامل</h2>',
            '<ul class="rel-nav">'] + nav + ['</ul></section>']
    return MARK_OPEN + '\n' + '\n'.join(out) + '\n' + MARK_CLOSE


def main():
    dry = '--dry' in sys.argv
    rows, by_grade, by_group, ring, hubs = build()
    done = missing = 0
    raw_b = raw_a = gz_b = gz_a = 0
    worst = (0, '')
    for r in rows:
        f = os.path.join(ROOT, r['p'].strip('/'), 'index.html')
        if not os.path.exists(f):
            missing += 1
            continue
        src = open(f, encoding='utf-8').read()
        blk = blocks(r, by_group, ring, hubs)
        if not blk:
            continue
        base = re.sub(re.escape(MARK_OPEN) + r'.*?' + re.escape(MARK_CLOSE) + r'\n?', '', src, flags=re.S)
        if '</main>' not in base:
            missing += 1
            continue
        new = base.replace('</main>', blk + '\n</main>', 1)
        b_b, b_a = base.encode(), new.encode()
        raw_b += len(b_b); raw_a += len(b_a)
        g_b, g_a = gz(b_b), gz(b_a)
        gz_b += g_b; gz_a += g_a
        d = (g_a - g_b) / g_b * 100 if g_b else 0
        if d > worst[0]:
            worst = (d, r['p'])
        if not dry:
            open(f, 'w', encoding='utf-8').write(new)
            # نفس البلوك في dist: الديبلوي بيرفع dist، ومصدر HTML مش بيتنسخ عليه
            df = os.path.join(ROOT, 'dist', r['p'].strip('/'), 'index.html')
            if os.path.exists(df):
                dsrc = open(df, encoding='utf-8').read()
                dbase = re.sub(re.escape(MARK_OPEN) + r'.*?' + re.escape(MARK_CLOSE) + r'\n?', '', dsrc, flags=re.S)
                if '</main>' in dbase:
                    open(df, 'w', encoding='utf-8').write(dbase.replace('</main>', blk + '\n</main>', 1))
        done += 1
    n = done or 1
    print('%s: %d صفحة · مفيش ملف/مكان: %d' % ('DRY' if dry else 'WRITE', done, missing))
    print('  الخام: قبل %d · بعد %d · +%.2f%% (متوسط %d → %d بايت)'
          % (raw_b, raw_a, (raw_a - raw_b) / raw_b * 100, raw_b // n, raw_a // n))
    print('  المضغوط (zlib 9): قبل %d · بعد %d · +%.2f%% (متوسط %d → %d بايت)'
          % (gz_b, gz_a, (gz_a - gz_b) / gz_b * 100, gz_b // n, gz_a // n))
    print('  أكبر زيادة مضغوطة: %.2f%% على %s' % worst)
    return 0


if __name__ == '__main__':
    sys.exit(main())
