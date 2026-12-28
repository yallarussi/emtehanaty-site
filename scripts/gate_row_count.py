#!/usr/bin/env python3
"""gate_row_count — كل صف في data/gov/all-blocks.csv لازم يبان على صفحة محافظته.

التعريف (قرار المكتب ٢٨ ديسمبر ٢٠٢٦): مجموع(الصفوف المرسومة + الأرقام اللي في لافتات
«مجموع N صف») = عدد صفوف الملف. التجميع مسموح والفقد ممنوع: الصف المتجمّع بيعلن كام
صف بيمثّل، والبوابة بتجمع الأرقام دي مع الصفوف المفردة وتقارنها بالملف. لو حد شال
لافتة «مجموع N صف»، البوابة تفشل — اللافتة جزء من العقد، مش تحسين شكلي.

العيب اللي بيمنعه: إعادة توليد بتبلع صفوف في صمت. جنوب سيناء عندها ٩ صفوف في
الملف والمولّد رسم ٤، وسوهاج ١١ ورسم ٢ — من غير ما حد ياخد باله.

القاعدة: مش «قريب» ولا «±١». كل (القسم + من + إلى) في الملف لازم يلاقي صف
بنفسه على الصفحة، وأي صف ناقص = فشل. التجميع مشروع بس ما يخفاش صف.

    python3 scripts/gate_row_count.py dates/gov
"""
import csv, glob, html, os, re, sys

MON = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
DATE = re.compile(r'(\d{1,2})\s*(' + '|'.join(MON) + r')\s*(20\d\d)')
S = 'data/gov/'


def iso(txt):
    m = DATE.search((txt or '').translate(AR))
    return '%s-%02d-%02d' % (m.group(3), MON.index(m.group(2)) + 1, int(m.group(1))) if m else None


def slug_map():
    out = {}
    p = S + 'summary.csv'
    if os.path.exists(p):
        for r in csv.DictReader(open(p, encoding='utf-8-sig')):
            if (r.get('slug') or '').strip():
                out[r['governorate']] = r['slug'].strip()
    # مسارات الصفحات الموجودة
    for d in glob.glob('dates/gov/*/'):
        out.setdefault(os.path.basename(d.rstrip('/')), os.path.basename(d.rstrip('/')))
    return out


def page_rows(s):
    """(عنوان القسم, من, إلى) لكل صف جدول مدى على الصفحة."""
    out = []
    for sec in re.findall(r'<section class="gsec">(.*?)</section>', s, re.S):
        h2 = re.search(r'<h2>(.*?)</h2>', sec, re.S)
        title = re.sub(r'<[^>]+>', '', h2.group(1)).strip() if h2 else ''
        for tr in re.findall(r'<tr>(.*?)</tr>', sec, re.S):
            cells = [re.sub(r'<[^>]+>', '', c).strip() for c in re.findall(r'<td>(.*?)</td>', tr, re.S)]
            if len(cells) < 3 or 'الفئة' in cells[0]:
                continue
            a, b = iso(cells[1]), iso(cells[2])
            if a:
                out.append((title, a, b or ''))
    return out


def main(base='dates/gov'):
    rows = list(csv.DictReader(open(S + 'all-blocks.csv', encoding='utf-8-sig')))
    slugs = slug_map()
    by_page = {}
    for r in rows:
        sl = slugs.get(r['governorate'])
        if not sl:
            continue
        by_page.setdefault(sl, []).append(r)
    fails = 0
    checked = 0
    # الصفحات اللي مولّد تاني بيرسمها (جداول يوم بيوم) مش شغل build_gov_all
    OTHER = {'cairo', 'giza', 'qena'}
    for sl, rs in sorted(by_page.items()):
        if sl in OTHER:
            continue
        p = os.path.join(base, sl, 'index.html')
        if not os.path.exists(p):
            print('FAIL %s — صفحة مش موجودة والملف فيه %d صف' % (sl, len(rs)))
            fails += 1
            continue
        got = page_rows(open(p, encoding='utf-8').read())
        checked += 1
        # الحضور بالمدى نفسه: كل (من → إلى) في الملف لازم يلاقي صف بيه على الصفحة.
        # المقارنة بعنوان القسم مش موثوقة — صفحة واحدة بتجمع صفوف في قسم واحد
        # («المرحلة الابتدائية») والملف بيفرّدها بأسماء الصفوف. المدى هو اللي بيفرق.
        # الصفوف المرسومة + الأرقام المعلنة في لافتات «مجموع N صف»
        body = open(p, encoding='utf-8').read()
        declared = sum(int(x.translate(AR)) for x in re.findall(r'مجموع\s*([٠-٩0-9]+)\s*صف', body))
        page_spans = {(g[1], g[2] or '') for g in got}
        missing = []
        for span in dict.fromkeys(((r.get('date_from') or '').strip(), (r.get('date_to') or '').strip()) for r in rs):
            if span not in page_spans:
                missing.append('%s → %s' % (span[0], span[1] or '—'))
        drawn = len(got)
        count_bad = ''
        # كل صف متجمّع بيمثّل نفسه + اللي أعلنه في اللافتة ناقص واحد (الصف نفسه)
        total_on_page = drawn + sum(int(x.translate(AR)) - 1 for x in re.findall(r'مجموع\s*([٠-٩0-9]+)\s*صف', body))
        if total_on_page != len(rs):
            count_bad = 'العدد: الملف %d صف، الصفحة %d (مرسوم %d + معلن في اللافتات)' % (len(rs), total_on_page, drawn)
        if missing or count_bad:
            fails += 1
            _msg = []
            if missing:
                _msg.append('%d مدى مش على الصفحة: %s' % (len(missing), ' · '.join(missing[:4])))
            if count_bad:
                _msg.append(count_bad)
            print('FAIL %s — %s' % (sl, ' | '.join(_msg)))
    if fails:
        print('فشل %d صفحة من %d' % (fails, checked))
        return 1
    print('OK: %d صفحة — كل صف في ملف البيانات على صفحته' % checked)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dates/gov'))
