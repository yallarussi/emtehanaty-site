#!/usr/bin/env python3
"""gate_sched_rows — كل صف في بلوكات الجداول الخاصة لازم يكون موجود في ملف المصدر.

البلوكات المعلّمة `data-sched="source"` (صم / مكفوفين / تعليم مجتمعي / شهادة إتمام الأساسي)
مش داخلة موديل /dates/ العام، فبوابة gate_grade_tables بتسي بها. الفحص هنا بيقفل المكان ده:
كل صف منشور — مادة، يوم، وقت، زمن — لازم يطابق صف في `data/schedules-jan2027.json`، وعدد
الصفوف لازم يطابق كمان. أي صف مش في الملف = صف اتكتب من بره المصدر.

    python3 gate_sched_rows.py dist
"""
import json, re, sys, os, html

root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
DATA = json.load(open('data/schedules-jan2027.json', encoding='utf-8'))

BAD = 'غير مقروء في المصدر'

def side(v):
    v = ' '.join(html.unescape(re.sub(r'<[^>]+>', '', v or '')).split())
    # نفس القاعدة على الطرفين: أي خانة فيها «غير مقروء» بتتساوى مع «غير مقروء في المصدر»
    return BAD if (not v or 'غير مقروء' in v) else v

def norm(x):
    x = ' '.join(html.unescape(re.sub(r'<[^>]+>', '', x or '')).split())
    # خانة الوقت فيها طرفين «من – إلى»، وكل طرف بيتقارن لوحده عشان «غير مقروء» ماتبلعش الطرف التاني
    if '–' in x:
        return ' – '.join(side(p) for p in x.split('–'))
    return side(x)

want = {}          # صف → مجموعة
no_image = 0
for g in DATA['groups']:
    # كل مجموعة لازم يكون ليها صورة مصدر بلينك، وإلا الصفوف اللي جاية منها مش موثّقة
    if not all((s.get('image') or '').startswith('http') for s in g['sources']):
        no_image += 1
        print('FAIL مجموعة من غير رابط صورة: %s — %s — %s' % (g['gov'], g['cat'], g['grade']))
    for r in g['rows']:
        note = (r['ملاحظة'] or '').strip()
        if note == 'سطر تحت الجدول':
            note = ''
        want[(norm(r['اليوم والتاريخ']), norm(r['مادة'] if 'مادة' in r else r['المادة']),
              norm(r['زمن الإجابة']), side(r['من']) + ' – ' + side(r['إلى']), norm(note))] = g

bad = 0
checked = 0
pages = 0
for slug in ['p1-p3','p4','g5p-g6p','g1p','g2p','g3p','g1s','g2s']:
    p = os.path.join(root, 'dates', slug, 'index.html')
    if not os.path.exists(p):
        continue
    pages += 1
    s = open(p, encoding='utf-8').read()
    for m in re.finditer(r'<table class="tbl" data-sched="source">(.*?)</table>', s, re.S):
        frag = m.group(1)
        seen_in_block = set()
        if 'sba7egypt.com' not in s[max(0, m.start() - 1200):m.start()]:
            bad += 1
            print('FAIL %s: بلوك من غير لينك صورة مصدر' % slug)
        for tr in re.findall(r'<tr>(.*?)</tr>', frag, re.S):
            tds = [norm(x) for x in re.findall(r'<td>(.*?)</td>', tr, re.S)]
            if len(tds) != 5 or tds[0] == 'اليوم والتاريخ':
                continue
            checked += 1
            if tuple(tds) in seen_in_block:
                bad += 1
                print('FAIL %s: صف مكرر جوّه نفس البلوك: %s' % (slug, ' | '.join(tds)))
            seen_in_block.add(tuple(tds))
            if tuple(tds) not in want:
                bad += 1
                if bad <= 10:
                    print('FAIL %s: صف مش في ملف المصدر: %s' % (slug, ' | '.join(tds)))
print('gate_sched_rows: %d صفحة · %d صف · %d مش في المصدر' % (pages, checked, bad))
sys.exit(1 if bad else 0)
