#!/usr/bin/env python3
"""يبني صفحات نماذج إجابة الدمج (المرحلة ٢) من قالب صفحة موجود.

    python3 scripts/build_special_answer_pages.py [--dry]

المادة من الترويسة. الثمانية اللي ترويستهم عامة مادتهم من اسم الملف، وبيتكتب
عليهم إن الدليل أضعف. فئة الإعاقة متخترعة: اللي الترويسة قالته بس.
"""
import csv, html, os, re, sys

CSV = '/downloads/answer-models-22-233e16fa.csv'
TPL = 'w/emt-g3s-9f1923/index.html'
HOLD = {'emt-g3s-0267', 'emt-g3s-0283', 'emt-g3s-0263'}   # محبوسين بأمر باسل
WEAK_MARK = 'الدليل على المادة أضعف: الترويسة عامة، والمادة مأخوذة من اسم ملف الوزارة.'
YEAR = '2018-2019'
GRADE = 'الثالث الثانوي'


def main(dry):
    t = open(TPL, encoding='utf-8').read()
    i_head = t.index('</head>')
    i_ad = t.index('<div class="ad-slot">')
    head = t[:i_head]
    tail = t[i_ad:]
    rows = [r for r in csv.DictReader(open(CSV, encoding='utf-8-sig')) if r['slug'] not in HOLD]
    made, skipped = [], []
    for r in rows:
        slug, subj, fn = r['slug'], r['subject'], r['filename']
        # المادة المعروضة لازم تكون نص الترويسة نفسه؛ الشرح العربي بين قوسين مش منها
        if 'اسم الملف' not in r['subject_source'] and subj not in r['header_says_verbatim']:
            base = subj.split('(')[0].strip()
            if base and base in r['header_says_verbatim']:
                subj = base
        weak = 'اسم الملف' in r['subject_source']
        disc = 'شلل دماغي' if r['disability'] == 'شلل دماغي' else 'دمج'
        hosted = os.path.exists(f'files/moe/{slug}.pdf')
        title = f'{subj}، نموذج إجابة، 2018، {disc} | امتحاناتي'
        desc = f'نموذج إجابة {subj} — الصف الثالث الثانوي · {YEAR} · {disc} · الملف الرسمي من وزارة التربية والتعليم'
        url = f'https://emtehanaty.com/w/{slug}/'
        h = head
        h = re.sub(r'<title>.*?</title>', f'<title>{html.escape(title)}</title>', h, flags=re.S)
        h = re.sub(r'<meta name="description" content=".*?">', f'<meta name="description" content="{html.escape(desc)}">', h, flags=re.S)
        h = re.sub(r'<link rel="canonical" href=".*?">', f'<link rel="canonical" href="{url}">', h)
        h = re.sub(r'<meta property="og:title" content=".*?">', f'<meta property="og:title" content="{html.escape(title)}">', h)
        h = re.sub(r'<meta property="og:description" content=".*?">', f'<meta property="og:description" content="{html.escape(desc)}">', h)
        h = re.sub(r'<meta property="og:url" content=".*?">', f'<meta property="og:url" content="{url}">', h)

        weak_row = f'<tr><th>ملاحظة</th><td>{WEAK_MARK}</td></tr>' if weak else ''
        if hosted:
            viewer = (f'<a class="openbtn" href="/files/moe/{slug}.pdf" target="_blank" rel="noopener">افتح الملف</a>\n'
                      f'  <p class="small">النسخة محفوظة عندنا زي ما الوزارة نشرتها. لينك الأصل في سطر «المصدر».</p>')
        else:
            viewer = (f'<a class="openbtn" href="{html.escape(r["ministry_url"])}" target="_blank" rel="noopener">افتح الملف عند الوزارة</a>\n'
                      f'  <p class="small">الملف لسه مش مستضاف عندنا؛ اللينك بيروح لموقع الوزارة مباشرة.</p>')
        main = f'''<main>
<div class="wrap">
<div class="crumbs2"><a href="/">الصفوف</a> / <a href="/g/g3s/">الصف الثالث الثانوي</a> / <a href="/special-needs/">ذوو الاحتياجات</a> / <a href="/special-needs/integration/g3s/">دمج — الثالث الثانوي</a></div>
<h1 class="paper-title">{html.escape(subj)}، نموذج إجابة، 2018، {disc}</h1>
<p class="h2sub">{html.escape(subj)} — الصف الثالث الثانوي</p>
<ul class="chips paper-chips"><li class="chip"><bdi dir="ltr">2018/2019</bdi></li><li class="chip chip--plain">الصف الثالث الثانوي</li><li class="chip chip--plain">{disc}</li><li class="chip chip--plain">PDF</li></ul>
<div class="intro"><p>نموذج إجابة {html.escape(subj)} للصف الثالث الثانوي، {disc}، والعام الدراسي ٢٠١٨/٢٠١٩ زي ما هو مكتوب على صفحة الوزارة. الورقة دي إجابة الوزارة نفسها، مش حل تاني.</p><p>استخدمها بعد ما تحلّ الورقة لوحدك، وقارن خطوة بخطوة بدل ما تقراها الأول.</p></div>
<section class="panel">
  <p class="panel__t">الملف</p>
  {viewer}
</section>
<h2>بيانات الملف</h2>
<table class="facts"><tr><th>الصف</th><td>الثالث الثانوي</td></tr><tr><th>المادة</th><td>{html.escape(subj)}</td></tr><tr><th>نوع الملف</th><td>نموذج إجابة</td></tr><tr><th>الفئة</th><td>{disc}</td></tr><tr><th>العام الدراسي</th><td><bdi dir="ltr"><a href="/year/{YEAR}/">{YEAR}</a></bdi></td></tr><tr><th>اسم الملف</th><td><bdi dir="ltr">{html.escape(fn)}</bdi></td></tr><tr><th>المصدر</th><td><a href="{html.escape(r["ministry_url"])}" rel="noopener">موقع وزارة التربية والتعليم</a></td></tr>{weak_row}</table>
<p class="dim"><a href="/special-needs/integration/g3s/">كل نماذج دمج الثالث الثانوي</a></p>
<p class="empty-note"><a href="/rights/">حقوق الملفات</a> · <a href="/contact/">بلّغ عن خطأ</a></p>
</div>

'''
        page = h + '</head><body>' + t[t.index('<header class="top">'):t.index('<main>')] + main + tail
        d = f'w/{slug}'
        if not dry:
            os.makedirs(d, exist_ok=True)
            open(f'{d}/index.html', 'w', encoding='utf-8').write(page)
        made.append(slug)
    print(f'built={len(made)} held={sorted(HOLD)} dry={dry}')
    print(' '.join(made))


if __name__ == '__main__':
    main('--dry' in sys.argv)
