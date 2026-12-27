#!/usr/bin/env python3
"""build_bac_page — محتوى صفحة البكالوريا من حزمة المكتب، مش من الإيد.

    python3 scripts/build_bac_page.py [--apply]

المحتوى كله من data/bac-page.json. الأرقام اللي مصدرها صحافة (الفرص والرسوم)
بيتكتب جنبها في نفس السطر «حسب نشر اليوم السابع لنص القرار» — مش في هامش.
الصفحة نفسها /bac/ هي اللي بتتمدّد، مش /g/bac/ (صفحتين على نفس الكلمة بيتنافسوا).
"""
import html, json, re, sys

PKG = 'data/bac-page.json'
PAGE = 'bac/index.html'
PRESS = ('٢٠٠ جنيه', 'مايو', 'يوليو', 'أغسطس', 'يونيو', '٤ سنين')
NOTE = ' — حسب نشر اليوم السابع لنص القرار'


def esc(x):
    return html.escape(x or '', quote=True)


def section(s):
    out = ['<section class="gsec"><h2>%s</h2>' % esc(s['h'])]
    if s.get('body'):
        out.append('<p>%s</p>' % esc(s['body']))
    if s.get('table'):
        t = s['table']
        out.append('<div class="tw"><table class="tbl"><tbody><tr>%s</tr>'
                   % ''.join('<td><b>%s</b></td>' % esc(h) for h in t['head']))
        for r in t['rows']:
            out.append('<tr>%s</tr>' % ''.join('<td>%s</td>' % esc(c) for c in r))
        out.append('</tbody></table></div>')
    if s.get('bullets'):
        items = []
        for b in s['bullets']:
            # رقم صحافي: السطر نفسه بيقول مصدره
            if any(p in b for p in PRESS) and 'اليوم السابع' not in b:
                b = b.rstrip(' .') + NOTE
            items.append('<li>%s</li>' % esc(b))
        out.append('<ul>%s</ul>' % ''.join(items))
    if s.get('src'):
        out.append('<p class="muted" style="font-size:12px">المصدر: %s</p>'
                   % ' · '.join(esc(x) for x in s['src']))
    out.append('</section>')
    return '\n'.join(out)


def main(apply=False):
    pkg = json.load(open(PKG, encoding='utf-8'))
    s = open(PAGE, encoding='utf-8').read()
    # العنوان والوصف
    s = re.sub(r'<title>.*?</title>', '<title>%s | امتحاناتي</title>' % esc(pkg['title']), s, count=1, flags=re.S)
    s = re.sub(r'<h1>.*?</h1>', '<h1>%s</h1>' % esc(pkg['h1']), s, count=1, flags=re.S)
    desc = pkg['lead'][:155]
    s = re.sub(r'(<meta name="description" content=")[^"]*"', r'\g<1>%s"' % esc(desc), s, count=1)
    # بلوك المحتوى، مرة واحدة، بعلامة
    s = re.sub(r'<!-- bacpkg:start -->.*?<!-- bacpkg:end -->', '', s, flags=re.S)
    block = ['<!-- bacpkg:start -->', '<p class="lead">%s</p>' % esc(pkg['lead'])]
    for sec in pkg['sections']:
        block.append(section(sec))
    block.append('<section class="gsec"><h2>المصادر</h2><ul>%s</ul></section>'
                 % ''.join('<li><a href="%s" rel="nofollow noopener">%s</a>%s</li>'
                           % (esc(x['url']), esc(x['name']),
                              '' if x.get('official') is True else ' <span class="muted">(منشور)</span>')
                           for x in pkg['sources']))
    block.append('<!-- bacpkg:end -->')
    body = '\n'.join(block)
    # نحطها بعد الـh1 وقبل «المواد والمسارات»
    i = s.find('<h1>'); j = s.find('</h1>', i) + 5
    s = s[:j] + '\n' + body + s[j:]
    print('sections: %d · sources: %d · press-noted bullets: %d'
          % (len(pkg['sections']), len(pkg['sources']),
             sum(1 for sec in pkg['sections'] for b in sec.get('bullets', []) if any(p in b for p in PRESS))))
    if apply:
        open(PAGE, 'w', encoding='utf-8').write(s)
        print('اتكتب:', PAGE)
    # لينك لـ/bac/ من صفحة الصفوف ومن /g/g1s/ — طالب بكالوريا بيدخل من هناك
    # ومش بيلاقيها. البلوك بعلامة، فالبناء بيعيده كل مرة.
    import os
    for hub in ('dist/g/index.html', 'dist/g/g1s/index.html'):
        if not os.path.isfile(hub):
            continue
        h = open(hub, encoding='utf-8').read()
        h = re.sub(r'<!-- baclink:start -->.*?<!-- baclink:end -->', '', h, flags=re.S)
        blk = ('<!-- baclink:start --><p class="related"><a href="/bac/">البكالوريا المصرية — '
               'المواد والمسارات والامتحانات</a></p><!-- baclink:end -->')
        h = h.replace('</main>', blk + '\n</main>', 1)
        open(hub, 'w', encoding='utf-8').write(h)
        print('link →', hub)


if __name__ == '__main__':
    main('--apply' in sys.argv)
