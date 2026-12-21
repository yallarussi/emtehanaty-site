#!/usr/bin/env python3
"""صفحة تجميع لكل (صف × مادة): كل أسابيع المادة في الصف، مرتّبة بالترم وبالرقم.

    python3 scripts/build_collections.py <pkg-dir>... [--dry]
"""
import glob, html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, 'w', 'emt-g1p-033dce', 'index.html')

SLUG = {
    'الألمانية': 'german', 'الإسبانية': 'spanish', 'الإيطالية': 'italian',
    'الصينية': 'chinese', 'التربية الدينية الإسلامية': 'islamic-education',
    'التربية الدينية المسيحية': 'christian-education', 'الكمبيوتر': 'ict-arabic',
    'الكمبيوتر (إنجليزي)': 'ict-english',
    'الفرنسية (لغة أولى)': 'french-first', 'الفرنسية (لغة ثانية)': 'french-second',
    'الثقافة المالية': 'financial-literacy',
    'الثقافة المالية (إنجليزي)': 'financial-literacy-english',
}


def esc(s):
    return html.escape(s or '', quote=True)


def grade_labels():
    return {x['grade']: x.get('grade_label') for x in
            json.load(open(os.path.join(ROOT, 'scripts', 'hubs.json'), encoding='utf-8'))}


def main(pkgs, dry):
    rows = []
    for d in pkgs:
        rows += json.load(open(os.path.join(d, 'pages.json'), encoding='utf-8'))
    GL = grade_labels()
    by = {}
    for r in rows:
        by.setdefault((r['grade_code'], r['subject']), []).append(r)
    s = open(TEMPLATE, encoding='utf-8').read()
    head_t = s[:s.index('<div class="crumbs2">')]
    tail_t = s[s.index('</main>'):]
    made = 0
    for (g, subj), items in sorted(by.items()):
        slug = SLUG.get(subj)
        if not slug:
            print('no slug for', subj)
            continue
        label = GL.get(g, g)
        path = '/assessments/%s/%s/' % (g, slug)
        url = 'https://emtehanaty.com' + path
        title = 'تقييمات %s — %s | امتحاناتي' % (subj, label)
        desc = 'كل تقييمات الأسبوع اللي نشرتها الوزارة في %s للصف %s، مرتّبة بالترم وبالأسبوع.' % (subj, label)
        head = re.sub(r'<title>.*?</title>', '<title>%s</title>' % esc(title), head_t, count=1, flags=re.S)
        head = re.sub(r'<meta name="description" content="[^"]*">',
                      '<meta name="description" content="%s">' % esc(desc), head, count=1)
        head = re.sub(r'<link rel="canonical" href="[^"]*">',
                      '<link rel="canonical" href="%s">' % esc(url), head, count=1)
        head = re.sub(r'<meta property="og:title" content="[^"]*">',
                      '<meta property="og:title" content="%s">' % esc(title), head, count=1)
        head = re.sub(r'<meta property="og:url" content="[^"]*">',
                      '<meta property="og:url" content="%s">' % esc(url), head, count=1)
        body = ['<div class="crumbs2"><a href="/">الصفوف</a> / <a href="/g/%s/">%s</a> / %s</div>'
                % (g, esc(label), esc('تقييمات ' + subj))]
        body.append('<h1 class="paper-title">تقييمات %s — %s</h1>' % (esc(subj), esc(label)))
        body.append('<p class="h2sub">%d تقييم أسبوعي · %s</p>' % (len(items), esc(subj)))
        cur = None
        for r in sorted(items, key=lambda r: (r.get('term', ''), int(r['week']) if str(r['week']).isdigit() else 0)):
            if r.get('term') != cur:
                if cur is not None:
                    body.append('</ul>')
                cur = r.get('term')
                body.append('<h2>%s</h2><ul class="rel">' % esc(cur or 'الفصل الدراسي'))
            body.append('<li><a href="%s">تقييم الأسبوع %s — %s</a><span class="meta">%s · %s</span></li>'
                        % (r['p'], esc(str(r['week'])), esc(subj), esc(r.get('contents') or 'غير محدد'), esc(r['doc_type'])))
        body.append('</ul>')
        body.append('<p class="empty-note"><a href="/rights/">حقوق الملفات</a> · <a href="/contact/">بلّغ عن خطأ</a></p>')
        h = head + '\n'.join(body) + '\n' + tail_t
        d = os.path.join(ROOT, path.strip('/'))
        if not dry:
            os.makedirs(d, exist_ok=True)
            open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(h)
        made += 1
    print('collection pages: %d%s' % (made, ' (dry)' if dry else ''))


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    main(args, '--dry' in sys.argv)
