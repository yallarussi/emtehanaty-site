#!/usr/bin/env python3
"""بلوك «الورقة في سطر» للصفحات اللي ملفها مش عندنا — من بيانات الصفحة نفسها.

٢٠٢٦ صفحة ملهاش نص ورقة: الملف على مضيف الوزارة أو على blob تابع لجهة تانية، ومش
عندنا نسخة نستخرج منها. اللي بيتحط على الصفحة هنا مش جُمل عامة: مادة الصفحة
وصفها ونوعها وسنتها ودورها، واسم ملفها، ومضيفه، وهل عندنا نسخة، ولينكات حقيقية
لورق تاني في نفس المادة والصف. البلوك بيتغيّر مع كل صفحة لأن اسم الملف واللينكات
بتوعها.

    python3 scripts/render_block_only.py [--apply] [--only slug1,slug2] [--dry-lines N]
"""
import glob, html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OPEN, CLOSE = '<!-- paperbrief:start -->', '<!-- paperbrief:end -->'
INDEX = os.path.join(ROOT, 'assets', 'data', 'search-index.json')
INPUT = os.path.join(ROOT, 'data', 'paper-block-only.json')


def cell(t, label):
    m = re.search(r'<tr><th>%s</th><td>(.*?)</td></tr>' % label, t, re.S)
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', m.group(1))).strip() if m else ''


def esc(s):
    return html.escape(s or '', quote=False)


def siblings(index, subject, grade, me, n=4):
    out = []
    for e in index:
        if e.get('p') == me or not e.get('p', '').startswith('/w/'):
            continue
        if e.get('s') != subject or e.get('g') != grade:
            continue
        out.append(e)
    # الأقرب أولاً: نفس النوع بعدين أي حاجة — الترتيب ثابت عشان البلوك ميتغيّرش من غير سبب
    if len(out) < 3:
        more = [e for e in index if e.get('p') != me and e.get('p', '').startswith('/w/')
                and e.get('s') == subject and e not in out]
        more.sort(key=lambda e: (e.get('g', ''), e.get('y', ''), e['p']))
        out += more[:n - len(out)]
    out.sort(key=lambda e: (e.get('k', ''), e.get('y', ''), e['p']))
    return out[:n]


def src_parts(u):
    """أجزاء مسار الملف عند المصدر، من غير السكيم والهوست."""
    import urllib.parse as _up
    path = _up.unquote(u.split('?')[0].rstrip('/'))
    parts = [x for x in path.split('/') if x]
    return parts[2:] if len(parts) > 2 else parts


def build(slug, t, index, qualify=False):
    subject = cell(t, 'المادة')
    grade = cell(t, 'الصف')
    typ = cell(t, 'نوع الملف')
    year = cell(t, 'العام الدراسي')
    fname = cell(t, 'اسم الملف')
    kind = cell(t, 'الفئة')
    ext = [u for u in re.findall(r'href="(https?://[^"]+)"', t) if 'emtehanaty.com' not in u]
    host = re.sub(r'^https?://([^/]+).*', r'\1', ext[0]) if ext else ''
    # خلية «اسم الملف» في الصفحة مبتورة («Christian_AR_Prep2_TR1_…»)، ف١٤ ورقة أسبوعية
    # بتطلع بنفس الاسم ونفس بلوك «الورقة في سطر» بالحرف. الاسم الكامل في لينك المصدر.
    if ext:
        tail = src_parts(ext[0])
        full = tail[-1] if tail else ''
        if full and (not fname or fname.rstrip('…').rstrip() != full):
            fname = full
        # اسم الملف لوحده مش هوية: الوزارة بتنشر «Arabic_sec_1_2.pdf» في مجلدين
        # (General_education وInclusive_Education_TR1)، فبصفحتين مختلفتين ونفس الاسم
        # بيطلع بلوك «الورقة في سطر» بالحرف. لو الاسم متكرر، بنسمّي مجلده معاه.
        if qualify and full and len(tail) > 1:
            fname = tail[-2] + '/' + full
    ours = bool(re.search(r'href="/files/', t))
    bits = []
    if typ:
        bits.append('نوعها %s' % typ)
    if subject:
        bits.append('مادتها %s' % subject)
    if grade:
        bits.append('صفها %s' % grade)
    if year:
        bits.append('سنتها %s' % year)
    if kind:
        bits.append('فئتها %s' % kind)
    first = 'الورقة دي ' + '، و'.join(bits) + '.' if bits else 'ورقة امتحان.'
    where = []
    if fname:
        where.append('اسم الملف عند المصدر %s' % fname)
    if host:
        where.append('ومضيفه %s' % host)
    join = lambda xs: '، '.join(xs)
    if ours:
        fp = re.search(r'href="(/files/[^"]+)"', t)
        if fp:
            lp = fp.group(1).lstrip('/')
            if os.path.exists(os.path.join(ROOT, lp)):
                kb = os.path.getsize(os.path.join(ROOT, lp)) / 1024.0
                where.append('وحجمه %.0f كيلوبايت' % kb if kb < 1024 else 'وحجمه %.1f ميجا' % (kb / 1024.0))
    # حجم الورقة: عدد صفحاتها من الكارت، واللي معروض منها هنا من علامات الصفحات في بلوك النص
    pages = re.search(r'<span class="pcard__pages">([^<]*)</span>', t)
    pages = pages.group(1).strip() if pages else ''
    shown = len(re.findall(r'<span class="pg">', t))
    size = ''
    if pages:
        size = (' والملف %s، ومنهم %d معروضة هنا.' % (pages, shown)) if shown else (' والملف %s، ومفيش نص معروض هنا.' % pages)
    second = ('الملف نفسه مش مستضاف عندنا، فالصفحة بتوصلك لمصدره بدل ما تعرض نصه: '
              + join(where) + '.' + size) if not ours else (
              'الملف عندنا على الموقع، والصفحة بتوصلك له مباشرة: ' + join(where) + '.' + size)
    # لينكات الصفحة نفسها: المادة والصف والسنة اللي هي جوّاهم
    crumbs = re.findall(r'class="crumb[^"]*" href="(/[^"]+)"|href="(/g/[^"]+/)"', t)
    hub = ''
    m = re.search(r'<a href="(/g/[^"]+/)">', t)
    if m:
        hub = m.group(1)
    extra = []
    if hub:
        extra.append('<li><a href="%s">كل ورق المادة</a></li>' % esc(hub))
    if year:
        yl = re.search(r'href="(/year/[0-9-]+/)"', t)
        if yl:
            extra.append('<li><a href="%s">ورق %s كله</a></li>' % (esc(yl.group(1)), esc(year)))
    sibs = siblings(index, subject, grade, '/w/%s/' % slug)
    items = ''.join('<li><a href="%s">%s</a></li>' % (esc(e['p']), esc(e.get('t', '')))
                    for e in sibs) + ''.join(extra)
    third = ('<h3>ورق تاني في نفس المادة</h3><ul class="brief-links">%s</ul>' % items) if items else ''
    return (OPEN + '<section class="paper-brief" id="paper-brief">'
            '<h2>الورقة في سطر</h2><p>%s</p><p>%s</p>%s</section>' % (esc(first), esc(second), third) + CLOSE)


def main(argv):
    apply_ = '--apply' in argv
    only = None
    for i, a in enumerate(argv):
        if a == '--only' and i + 1 < len(argv):
            only = set(argv[i + 1].split(','))
    index = json.load(open(INDEX, encoding='utf-8'))
    pages = json.load(open(INPUT, encoding='utf-8'))['pages']
    # اسم الملف المتكرر على أكتر من صفحة: بيتسمّى بمجلده عشان البلوك يفضل متفرّد
    names = {}
    for slug in pages:
        p = os.path.join('w', slug, 'index.html')
        if not os.path.exists(p):
            continue
        s0 = open(p, encoding='utf-8').read()
        e0 = [u for u in re.findall(r'href="(https?://[^"]+)"', s0) if 'emtehanaty.com' not in u]
        if e0:
            tail = src_parts(e0[0])
            if tail:
                names.setdefault(tail[-1], []).append(slug)
    collide = {k for k, v in names.items() if len(v) > 1}
    n = skip = 0
    for slug in sorted(pages):
        if only and slug not in only:
            continue
        for base in ('w', os.path.join('dist', 'w')):
            p = os.path.join(base, slug, 'index.html')
            if not os.path.exists(p):
                continue
            s = open(p, encoding='utf-8').read()
            e1 = [u for u in re.findall(r'href="(https?://[^"]+)"', s) if 'emtehanaty.com' not in u]
            t1 = src_parts(e1[0]) if e1 else []
            blk = build(slug, s, index, qualify=bool(t1 and t1[-1] in collide))
            if OPEN in s:
                s2 = re.sub(re.escape(OPEN) + r'.*?' + re.escape(CLOSE), lambda _: blk, s, flags=re.S)
            else:
                m = re.search(r'</div></div>\s*(?=<section)', s)
                s2 = (s[:m.end()] + '\n' + blk + s[m.end():]) if m else s.replace('</main>', blk + '\n</main>', 1)
            if s2 != s:
                if apply_:
                    open(p, 'w', encoding='utf-8').write(s2)
                n += 1
            else:
                skip += 1
    print('بلوكات مكتوبة: %d · من غير تغيير: %d%s' % (n, skip, '' if apply_ else ' (dry)'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
