#!/usr/bin/env python3
"""build_subject_index — صفحة فهرس سياقية لكل (صف × مادة)، وكل ورقة موصولة منها.

المشكلة: ٧ صفحات فهرس ضخمة بتوصل ١٣٤١ ورقة (/g/g2s/ لوحدها ٣٧١). الطالب اللي بيدخل
من جوجل على «أولى ثانوي فيزياء» مش بيلاقي طريق للورقة في ضغطتين.

الحل: صفحة لكل (صف × مادة) بتعرض أوراقها بس، وموصولة من صفحة الصف. البناء بيحطها
في dist كل مرة، فمولّد الصفحة الأساسي مش بيمسحها.

    python3 scripts/build_subject_index.py dist
"""
import glob, html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = 'assets/data/search-index.json'
# خريطة الصف مكان واحد: scripts/grademap.py — بتستخدمها صفحات /idx/ وفهرس البحث.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from grademap import GRADE_NAME, GRADE_CODE, grade_code, normalize_path  # noqa: E402
MARK_START = '<!-- subjidx:start -->'
MARK_END = '<!-- subjidx:end -->'


def esc(x):
    return html.escape(x or '', quote=True)


def slug(s):
    # الـslug رابط: لاتيني دايماً. النص المعروض بقى أرقامه عربية، فمن غير التطبيع ده
    # المولّد بيخلق مجلد جديد بنفس الاسم («Deutsch-als-٢.») = صفحة تانية بنفس العنوان.
    s = s.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789'))
    s = re.sub(r'[\\/:*?"<>|#%]+', '-', s.strip())
    return re.sub(r'\s+', '-', s).strip('-')


BEACON = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'beacon.html'),
              encoding='utf-8').read()


def shell(title, desc, canonical, body):
    # البيكن كان ناقص من كل صفحات /idx/ (٤٥٨ صفحة) — العائلة الوحيدة اللي مش بتعدّ
    # زوارها. البلوك واحد، متقرأ من ملف بدل ما يتنسخ في كل مولّد.
    head = ('<!doctype html>\n<html lang="ar" dir="rtl"><head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<title>%s | امتحاناتي</title>\n'
            '<meta name="description" content="%s">\n'
            '<link rel="canonical" href="https://emtehanaty.com%s">\n'
            '<link rel="stylesheet" href="/assets/style.css">\n')
    return (head + BEACON + '\n</head>\n<body>\n<main>\n%s\n</main>\n</body></html>\n') % (
        esc(title), esc(desc), canonical, body)


def main(root='dist'):
    idx = json.load(open(os.path.join(root, INDEX), encoding='utf-8'))
    entries = idx if isinstance(idx, list) else idx.get('entries', [])
    pairs = {}
    for x in entries:
        p = x.get('p', '')
        if not p.startswith('/w/'):
            continue
        g, s = (x.get('g') or '').strip(), (x.get('s') or '').strip()
        # بعض الأوراق ملهاش صف أو مادة في الفهرس (بكالوريا وغيرها). منسيبها مش
        # موصولة: بناخد الصف من بادئة المسار، والمادة من العنوان، وبنسمّي الناقص.
        g = grade_code(g)
        if not g:
            m = re.match(r'/w/emt-([a-z0-9]+)-', p)
            g = m.group(1) if m else 'other'
        if not s:
            parts = [y.strip() for y in (x.get('t') or '').split('·')]
            s = parts[1] if len(parts) > 1 and parts[1] else 'متنوع'
        pairs.setdefault((g, s), []).append((p, x.get('t', '')))
    made = 0
    by_grade = {}
    for (g, s), items in sorted(pairs.items()):
        items.sort()
        url = '/idx/%s/%s/' % (g, slug(s))
        # الكرامب من الشجرة: صف ملهوش صفحة /g/<g>/ (bac2 · other · sng*) كان بيطلع
        # لينك لصفحة ٤٠٤. بدلها بنروح على فهرس الصفوف /g/.
        if os.path.isfile(os.path.join(root, 'g', g, 'index.html')):
            crumb = '<a href="/g/%s/">%s</a>' % (g, esc(GRADE_NAME.get(g, g)))
        else:
            crumb = '<a href="/g/">كل الصفوف</a> › %s' % esc(GRADE_NAME.get(g, g))
        body = ['<nav><a href="/">الرئيسية</a> › %s › %s</nav>' % (crumb, esc(s))]
        body.append('<h1>%s — %s</h1>' % (esc(s), esc(GRADE_NAME.get(g, g))))
        # «ملف» = كل اللي الصفحة بتعرضه، مش نوع واحد — عشان بوابة العدّاد تقارنه
        # بعدد لينكات الصفحة نفسها (كل الأنواع).
        body.append('<p class="h2sub"><bdi dir="ltr">%d</bdi> ملف</p>' % len(items))
        body.append('<ul class="files">')
        for p, t in items:
            body.append('<li><a href="%s">%s</a></li>' % (esc(p), esc(t or p)))
        body.append('</ul>')
        out = os.path.join(root, url.strip('/'), 'index.html')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, 'w', encoding='utf-8').write(
            shell('%s — %s' % (s, GRADE_NAME.get(g, g)),
                  'كل أوراق %s في %s — %d ورقة بروابطها.' % (s, GRADE_NAME.get(g, g), len(items)),
                  url, '\n'.join(body)))
        by_grade.setdefault(g, []).append((s, url, len(items)))
        made += 1
    # ربط صفحات الصف بالفهارس
    linked = 0
    for g, subs in by_grade.items():
        hub = os.path.join(root, 'g', g, 'index.html')
        if not os.path.isfile(hub):
            continue
        s = open(hub, encoding='utf-8').read()
        s = re.sub(re.escape(MARK_START) + r'.*?' + re.escape(MARK_END), '', s, flags=re.S)
        blk = (MARK_START + '<section class="related" id="subjidx"><h2>فهرس المواد</h2><ul class="rel-nav">'
               + ''.join('<li><a href="%s">%s</a> <span class="muted">(%d)</span></li>'
                         % (u, esc(n), c) for n, u, c in sorted(subs))
               + '</ul></section>' + MARK_END)
        s = s.replace('</main>', blk + '\n</main>', 1)
        open(hub, 'w', encoding='utf-8').write(s)
        linked += 1
    # كل صفحة ورقة: لينك واحد واضح لصفحة (صف × مادة) بتاعتها
    PMARK_S, PMARK_E = '<!-- subjlink:start -->', '<!-- subjlink:end -->'
    plinked = 0
    for (g, s2), items in pairs.items():
        url = '/idx/%s/%s/' % (g, slug(s2))
        for pp, _t in items:
            f = os.path.join(root, pp.strip('/'), 'index.html')
            if not os.path.isfile(f):
                continue
            h = open(f, encoding='utf-8').read()
            h = re.sub(re.escape(PMARK_S) + r'.*?' + re.escape(PMARK_E), '', h, flags=re.S)
            ln = (PMARK_S + '<p class="related"><a href="%s">كل %s %s</a></p>'
                  % (url, esc(s2), esc(GRADE_NAME.get(g, g))) + PMARK_E)
            h = h.replace('</main>', ln + '\n</main>', 1)
            open(f, 'w', encoding='utf-8').write(h)
            plinked += 1
    # صفوف ملهاش صفحة /g/ (البكالوريا وغيرها): فهرسها بيتوصل من صفحة الصفوف /g/.
    orphan_grades = [g for g in by_grade if not os.path.isfile(os.path.join(root, 'g', g, 'index.html'))]
    if orphan_grades:
        gp = os.path.join(root, 'g', 'index.html')
        if os.path.isfile(gp):
            h = open(gp, encoding='utf-8').read()
            h = re.sub(re.escape(MARK_START) + r'.*?' + re.escape(MARK_END), '', h, flags=re.S)
            parts = []
            for g in sorted(orphan_grades):
                parts.append('<li><b>%s</b>: ' % esc(g) + ' · '.join(
                    '<a href="%s">%s</a>' % (u, esc(n)) for n, u, _c in sorted(by_grade[g])) + '</li>')
            blk = (MARK_START + '<section class="related" id="subjidx"><h2>فهرس المواد — صفوف من غير صفحة</h2><ul>'
                   + ''.join(parts) + '</ul></section>' + MARK_END)
            h = h.replace('</main>', blk + '\n</main>', 1)
            open(gp, 'w', encoding='utf-8').write(h)
            print('فهرس الصفوف من غير صفحة: %d صف' % len(orphan_grades))

    # صفوف التربية الخاصة (sng*) ملهاش صفحة /g/، فالفهرس بتاعها بيتوصل من صفحات
    # /special-needs/ اللي بتعرض أوراقها.
    sn = 0
    for f in glob.glob(os.path.join(root, 'special-needs', '**', 'index.html'), recursive=True):
        h = open(f, encoding='utf-8', errors='replace').read()
        gs = {g for g in ('sng1s', 'sng2s', 'sng3s') if '/w/emt-%s-' % g in h}
        new = h
        for g in gs:
            if '/idx/%s/' % g in new:
                continue
            subs = by_grade.get(g, [])
            if not subs:
                continue
            lst = ' · '.join('<a href="%s">%s</a>' % (u, esc(n)) for n, u, _c in sorted(subs))
            new = new.replace('</main>', '<p class="related">فهرس %s — تربية خاصة: %s</p>\n</main>'
                              % (GRADE_NAME.get(g, g), lst), 1)
        if new != h:
            open(f, 'w', encoding='utf-8').write(new)
            sn += 1
    print('صفحات تربية خاصة اتربطت: %d' % sn)
    print('صفحات فهرس: %d · صفحات صف اتربطت: %d · أوراق مربوطة بفهرسها: %d'
          % (made, linked, plinked))


if __name__ == '__main__':
    _a = [a for a in sys.argv[1:] if not a.startswith('--')]
    main(_a[0] if _a else 'dist')
