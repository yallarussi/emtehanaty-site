#!/usr/bin/env python3
"""فحص صفحات السنين قبل النشر: العدد المكتوب = عدد الكروت، والإجمالي ٥١٢، ومفيش كرتين بنفس النص في نفس القائمة."""
import re, sys, os, glob, collections

YEARS = ['2016-2017', '2017-2018', '2018-2019', '2019', '2019-2020', '2022', '2022-2023']
# ٥١٠ مش ٥١٣: ٣ ورقات اتشالوا بقرار يوم ٢٢ ديسمبر ٢٠٢٦ (emt-g3s-0360 و0361 و0362 —
# ترويسة مقطوعة أو مش موجودة). السبب مكتوب في removals.json، وصفحات السنة نفسها
# معدودة ٥١٠ من ساعتها. البوابة كانت لسه بتقارن بـ٥١٣، فكل نشر من ٢٢ ديسمبر كان
# بيفشل عند الخطوة دي — يعني ولا بوابة تانية كانت بتشتغل. الرقم بيتغيّر مع
# removals.json، مش لوحده.
# ٥٠٩ مش ٥١٠: emt-g3s-0356 اتشال من صفحة ٢٠١٦/٢٠١٧ في ٢٧ ديسمبر ٢٠٢٦ — الغلاف
# بيقول نموذج اختبار كيمياء دمج من غير سنة، فالصفحة بطّلت تدّعي سنة (قرار المكتب).
# الرقم بيتغيّر مع removals.json، مش لوحده.
TOTAL = 510
root = sys.argv[1] if len(sys.argv) > 1 else '.'
bad = []

def strip(s):
    return re.sub(r'<[^>]+>', '', s).strip()

grand = 0
for y in YEARS:
    p = os.path.join(root, 'year', y, 'index.html')
    if not os.path.exists(p):
        bad.append('missing page: year/%s/index.html' % y); continue
    t = open(p, encoding='utf-8').read()
    m = re.search(r'<strong>(\d+)\s*ورقة</strong>', t)
    if not m:
        bad.append('no written count on year/%s' % y); continue
    written = int(m.group(1))
    cards = len(re.findall(r'<li class="file">', t))
    grand += cards
    if written != cards:
        bad.append('year/%s: written %d, cards %d' % (y, written, cards))
    # duplicates inside each <ul class="files">
    for li, ul in enumerate(re.findall(r'<ul class="files">(.*?)</ul>', t, re.S)):
        texts = [strip(x) for x in re.findall(r'<a class="file-t"[^>]*>(.*?)</a>', ul, re.S)]
        dup = [k for k, v in collections.Counter(texts).items() if v > 1]
        if dup:
            bad.append('year/%s list %d: repeated card text %r' % (y, li, dup[:2]))
    # section badges must add up to the page total
    badges = [int(x) for x in re.findall(r'<span class="emt-badge">(\d+)\s*ورقة</span>', t)]
    if badges and sum(badges) != written:
        bad.append('year/%s: badges %d != written %d' % (y, sum(badges), written))

# index page
ip = os.path.join(root, 'year', 'index.html')
if not os.path.exists(ip):
    bad.append('missing year/index.html')
else:
    t = open(ip, encoding='utf-8').read()
    m = re.search(r'<strong>(\d+)\s*ورقة</strong>', t) or re.search(r'(\d+)\s*ورقة', t)
    if m and int(m.group(1)) != TOTAL:
        bad.append('year/: written %s, expected %d' % (m.group(1), TOTAL))

if grand != TOTAL:
    bad.append('total cards %d != %d' % (grand, TOTAL))

print('year pages checked: %d, cards total: %d' % (len(YEARS), grand))
if bad:
    print('FAIL:')
    for b in bad:
        print('  -', b)
    sys.exit(1)
print('OK: every written count matches its cards, no repeated text in a list, total %d' % TOTAL)
