#!/usr/bin/env python3
"""build_subject_books — قسم «كتب الوزارة» جوه صفحات المواد، من حزمة الوزارة.

الصفحة مش بتتكتب بالإيد: كل كتاب من الحزمة، والمولّد ده بيكتب البلوك بين
`<!-- books:start -->` و`<!-- books:end -->` وبيستبدله في كل تشغيل — فإعادة التوليد
بتستبدل مش بتضيف، وأي حاجة برّه العلامتين مبتتلمسش.

قواعد المكتب (٢٩/١٢):
  - لافتة السنة تظهر بس لما الحزمة تقول إن السنة ظهرت على الغلاف. مفيش سنة = مفيش كلمة.
  - «باللغة العربية/الإنجليزية/الفرنسية» في اسم المادة مش مسار: الكتاب بيتحط على صفحة
    المادة، واللغة تفضل في اسم الكتاب نفسه.
  - مادة مالهاش صفحة = صفحة جديدة من نفس المولّد (قشرة صفحة مادة موجودة + وسط جديد).

    python3 scripts/build_subject_books.py --dry     # الخطة بس
    python3 scripts/build_subject_books.py --write   # اكتب
    python3 scripts/build_subject_books.py --check   # التشغيل التاني ميغيّرش حاجة
"""
import html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, 'data', 'books', 'g3s-g1s-books-29dec.json')
MAP = os.path.join(ROOT, 'scripts', 'books-map.json')
GRADE_NAME = {'g3s': 'الثالث الثانوي', 'g1s': 'الأول الثانوي'}
SHELL = {'g3s': os.path.join(ROOT, 'g', 'g3s', 'arabic', 'index.html'),
         'g1s': os.path.join(ROOT, 'g', 'g1s', 'biology', 'index.html')}
MARK_START = '<!-- books:start -->'
MARK_END = '<!-- books:end -->'
SUFFIX = ('-القصة', '-كراسة التدريبات', '-القواعد الأساسية للنحو والصرف')
LANG = re.compile(r'\s*باللغة (العربية|الإنجليزية|الانجليزية|الفرنسية)\s*$')


def norm(subject):
    s = (subject or '').strip()
    for suf in SUFFIX:
        if s.endswith(suf):
            s = s[:-len(suf)]
    return LANG.sub('', s).strip()


def esc(x):
    return html.escape(x or '', quote=True)


def book_html(item):
    """سطر كتاب واحد: عنوان، لافتة النوع، ولافتة السنة لو — وبس — فيه سنة."""
    title = item['subject']
    year = (item.get('year_label') or '').strip()
    label = (' <span class="dim">%s</span>' % esc(year)) if year else ''
    kind = (item.get('kind') or 'PDF').strip()
    url = item['url']
    return (
        '<div class="doc"><div class="doc-h">%s</div>'
        '<div class="file"><span class="chip chip--plain">%s</span>'
        '<a class="file-t" href="%s" target="_blank" rel="noopener">%s%s</a>'
        '<a class="btn btn-s" href="%s" target="_blank" rel="noopener">افتح على موقع الوزارة</a>'
        '</div></div>' % (esc(item.get('type') or 'كتاب الطالب'), esc(kind), esc(url), esc(title), label, esc(url))
    )


def block_html(books):
    return (MARK_START + '\n<h2>كتب الوزارة</h2>\n'
            '<p class="dim">ملفات الوزارة للمادة دي، كل واحد بعنوانه.</p>\n'
            '<div class="files">\n' + '\n'.join(book_html(b) for b in books) + '\n</div>\n' + MARK_END)


def insert_into(page, block):
    """يحط البلوك قبل «الأوراق الرسمية»، أو بعد h2sub لو الصفحة مفيهاش أوراق."""
    if MARK_START in page:
        a = page.index(MARK_START)
        b = page.index(MARK_END) + len(MARK_END)
        return page[:a] + block + page[b:]
    anchor = page.find('<h2>الأوراق الرسمية</h2>')
    if anchor == -1:
        m = re.search(r'</p>\s*(?=<h2|<div class="notice")', page[page.find('<h1'):])
        if not m:
            raise SystemExit('FAIL: مفيش مكان أحط فيه البلوك')
        anchor = page.find('<h1') + m.end()
    return page[:anchor] + block + '\n' + page[anchor:]


def new_page(grade, slug, display, books):
    """صفحة مادة جديدة من قشرة صفحة موجودة — نفس الهيدر والفوتر والأصول، وسط جديد."""
    shell = open(SHELL[grade], encoding='utf-8').read()
    gname = GRADE_NAME[grade]
    title = 'كتب الوزارة %s — %s ٢٠٢٦/٢٠٢٧ | امتحاناتي' % (display, gname)
    desc = '%s %s: %d كتاب من وزارة التربية والتعليم المصرية بروابط رسمية.' % (display, gname, len(books))
    canon = 'https://emtehanaty.com/g/%s/%s/' % (grade, slug)
    head, rest = shell.split('<main>', 1)
    tail = '</main>' + rest.split('</main>', 1)[1]
    head = re.sub(r'<title>.*?</title>', '<title>%s</title>' % esc(title), head, flags=re.S)
    head = re.sub(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="%s">' % canon, head)
    head = re.sub(r'(<meta name="description" content=")[^"]*(")', lambda m: m.group(1) + esc(desc) + m.group(2), head)
    head = re.sub(r'(<meta property="og:title" content=")[^"]*(")', lambda m: m.group(1) + esc(title) + m.group(2), head)
    head = re.sub(r'(<meta property="og:description" content=")[^"]*(")', lambda m: m.group(1) + esc(desc) + m.group(2), head)
    head = re.sub(r'(<meta property="og:url" content=")[^"]*(")', lambda m: m.group(1) + canon + m.group(2), head)
    body = (
        '<div class="wrap"><div class="crumbs2"><a href="/">الصفوف</a> / <a href="/g/%s/">%s</a> / %s</div>\n'
        '<h1>%s — %s</h1>\n'
        '<p class="h2sub"><bdi dir="ltr">%d</bdi> كتاب · وزارة التربية والتعليم <bdi dir="ltr">2026/2027</bdi></p>\n'
        '%s\n'
        '<div class="notice"><p>كل ملف يفتح على موقع وزارة التربية والتعليم في تاب جديد. لا نعدّل فيه.</p></div></div>\n'
        % (grade, esc(gname), esc(display), esc(display), esc(gname), len(books), block_html(books))
    )
    return head + '<main>\n' + body + tail


def main():
    dry = '--write' not in sys.argv
    pkg = json.load(open(PKG, encoding='utf-8'))
    bmap = json.load(open(MAP, encoding='utf-8'))
    changed = created = same = 0
    removed_outside = []
    for grade in ('g3s', 'g1s'):
        groups = {}
        for item in pkg[grade]['items']:
            if item.get('ours'):
                continue
            target = bmap[grade].get(norm(item['subject']))
            if not target:
                raise SystemExit('FAIL: مفيش خريطة لـ«%s» في %s' % (item['subject'], grade))
            for slug in ([target] if isinstance(target, str) else target):
                groups.setdefault(slug, []).append(item)
        for slug, books in sorted(groups.items()):
            path = os.path.join(ROOT, 'g', grade, slug, 'index.html')
            display = norm(books[0]['subject'])
            if not os.path.exists(path):
                page = new_page(grade, slug, display, books)
                created += 1
                print('NEW   g/%s/%s/  %d كتاب' % (grade, slug, len(books)))
            else:
                old = open(path, encoding='utf-8').read()
                new = insert_into(old, block_html(books))
                if MARK_START in old:
                    a = old.index(MARK_START); b = old.index(MARK_END) + len(MARK_END)
                    outside_old = old[:a] + old[b:]
                    outside_new = new[:new.index(MARK_START)] + new[new.index(MARK_END) + len(MARK_END):]
                    if outside_old != outside_new:
                        removed_outside.append('g/%s/%s/' % (grade, slug))
                else:
                    outside_old, outside_new = old, new.replace(block_html(books) + '\n', '', 1)
                    if outside_old != outside_new:
                        removed_outside.append('g/%s/%s/' % (grade, slug))
                if new == old:
                    same += 1
                else:
                    changed += 1
                    print('EDIT  g/%s/%s/  %d كتاب' % (grade, slug, len(books)))
                page = new
            if not dry:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                open(path, 'w', encoding='utf-8').write(page)
    print('---')
    print('صفحات بتتغير: %d · صفحات جديدة: %d · من غير تغيير: %d' % (changed, created, same))
    if removed_outside:
        print('FAIL: صفحات اتغيّر فيها حاجة برّه البلوك: %s' % ', '.join(removed_outside))
        return 1
    print('OK: صفر تغيير برّه العلامتين')
    return 0


if __name__ == '__main__':
    sys.exit(main())
