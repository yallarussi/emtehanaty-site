#!/usr/bin/env python3
"""بيانات تطبيق «امتى امتحاني» (app/data.json) — من الصفحات المنشورة، مش من الذاكرة.

كل موعد في التطبيق بيتقرا من حاجة المستخدم بيشوفها بنفسه:

  * dates/index.html        — جداول المحافظات (الصف / من / إلى / المصدر) زي ما هي منشورة
  * data/schedules-jan2027.json — جداول المواد بالصور لثلاث محافظات
  * assets/data/dates-2027.json — الإطار الوطني وجدول الشهادة الإعدادية الموحّد
  * assets/data/dates-govs.json — تصنيف كل محافظة (جدول رسمي / بيان / خبر / لسه)

قواعد:
  * أي صف مش مفهوم بيتشال ويتطبع في التقرير. مفيش تخمين ومفيش تاريخ من عندنا.
  * «معتمد» مش بنكتبها لمحافظة مصدرها بيان أو خبر. ولقاهرة تحديدًا: صور مديرية
    القاهرة نفسها عنوانها «مقترح جدول امتحان» (data/gov/all-blocks.csv، وعمود
    notes)، فالتطبيق بيقول «مقترح» — حتى لو قسم /dates/#cairo مكتوب فيه «المعتمد».

    python3 scripts/build_app_data.py            # يكتب app/data.json
    python3 scripts/build_app_data.py --check    # يفشل لو الملف مش مطابق
"""
import json, os, re, sys

AR_DIGITS = '٠١٢٣٤٥٦٧٨٩'
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
OUT = 'app/data.json'


def norm_digits(s):
    return ''.join(str(AR_DIGITS.index(c)) if c in AR_DIGITS else c for c in s)


def clean(s):
    s = re.sub(r'<[^>]+>', '', s)
    s = s.replace('&nbsp;', ' ')
    s = re.sub(r'\s+', ' ', s).strip()
    # «الأول الثانويالمواد اللي...» — خليتين اتلزقوا في المصدر
    s = re.sub(r'([^\s])(المواد|جدارات)', r'\1 \2', s)
    return s


class BadDate(Exception):
    pass


def parse_range(cell):
    """خلية «من» أو «إلى» أو «الأيام» → (من, إلى) بصيغة ISO، أو None.

    الأشكال اللي بتظهر فعلًا: «السبت 9 يناير 2027» · «9 – 12 يناير 2027» ·
    «3 و4 يناير 2027» · «3 و4 و5 يناير 2027» · «29 ديسمبر 2026» · «2 يناير 2027 –
    5 يناير 2027». الخلية اللي فيها كلام من غير تاريخ («النهاية مش معلنة في المصدر»)
    بترجع None، واللي فيها تاريخ من غير سنة بترمي BadDate — الاتنين مش بيتخمنوا.
    """
    s = norm_digits(clean(cell)).replace('–', '-').replace('—', '-')
    if not s:
        return None
    tok = re.compile(r'(\d+(?:\s*(?:و|,|-)\s*\d+)*)\s*(' + '|'.join(MONTHS) + r')\s*(20\d\d)?')
    found = list(tok.finditer(s))
    if not found:
        return None
    years = [m.group(3) for m in found if m.group(3)]
    if not years:
        raise BadDate(cell)
    def iso(days, month, year):
        return '%s-%02d-%02d' % (year, MONTHS[month], days)
    first = found[0]
    last = found[-1]
    d1 = [int(x) for x in re.findall(r'\d+', first.group(1))]
    d2 = [int(x) for x in re.findall(r'\d+', last.group(1))]
    y1 = first.group(3) or years[0]
    y2 = last.group(3) or years[0]
    return (iso(d1[0], first.group(2), y1), iso(d2[-1], last.group(2), y2))


def sections(html):
    parts = re.split(r'<h2 id="([^"]+)"', html)
    return {parts[i]: parts[i + 1] for i in range(1, len(parts), 2)}


def table_rows(body):
    """كل صفوف الجداول اللي فيها «من» و«إلى» — وأي شكل تاني (المواد الأساسية/الأيام)."""
    out = []
    for t in re.findall(r'<table class="tbl">(.*?)</table>', body, re.S):
        rows = re.findall(r'<tr>(.*?)</tr>', t, re.S)
        if not rows:
            continue
        hdr = [clean(c) for c in re.findall(r'<td[^>]*>(.*?)</td>', rows[0], re.S)]
        kind = None
        if 'من' in hdr and 'إلى' in hdr:
            kind = 'range'
        elif 'المواد الأساسية' in hdr:
            kind = 'main'
        elif 'الأيام' in hdr:
            kind = 'days'
        if not kind:
            continue
        for r in rows[1:]:
            cells = [clean(c) for c in re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)]
            if len(cells) < 2:
                continue
            label = cells[0]
            chip = cells[-1] if len(cells) > 2 else ''
            try:
                if kind == 'range':
                    f, t2 = parse_range(cells[hdr.index('من')]), parse_range(cells[hdr.index('إلى')])
                elif kind == 'main':
                    f = t2 = parse_range(cells[hdr.index('المواد الأساسية')])
                else:
                    f = t2 = parse_range(cells[hdr.index('الأيام')])
            except BadDate as e:
                out.append({'label': label, 'bad': str(e), 'chip': chip})
                continue
            if not f:
                continue
            out.append({'label': label, 'from': f[0], 'to': (t2[1] if t2 else None),
                        'chip': chip, 'kind': kind})
    return out


# ---------- مطابقة الصفوف الدراسية ----------
GRADES = [
    ('p1', 'الأول الابتدائي', 'ابتدائي'),
    ('p2', 'الثاني الابتدائي', 'ابتدائي'),
    ('p3', 'الثالث الابتدائي', 'ابتدائي'),
    ('p4', 'الرابع الابتدائي', 'ابتدائي'),
    ('p5', 'الخامس الابتدائي', 'ابتدائي'),
    ('p6', 'السادس الابتدائي', 'ابتدائي'),
    ('g1p', 'الأول الإعدادي', 'إعدادي'),
    ('g2p', 'الثاني الإعدادي', 'إعدادي'),
    ('g3p', 'الثالث الإعدادي (الشهادة)', 'إعدادي'),
    ('g1s', 'الأول الثانوي', 'ثانوي'),
    ('g2s', 'الثاني الثانوي', 'ثانوي'),
    ('g3s', 'الثالث الثانوي', 'ثانوي'),
]
TRANSFER = ['p1', 'p2', 'p3', 'p4', 'p5', 'p6', 'g1p', 'g2p', 'g1s', 'g2s']
STAGE_WORD = {'p1': 'ابتدائي', 'p2': 'ابتدائي', 'p3': 'ابتدائي', 'p4': 'ابتدائي',
              'p5': 'ابتدائي', 'p6': 'ابتدائي', 'g1p': 'إعدادي', 'g2p': 'إعدادي',
              'g3p': 'إعدادي', 'g1s': 'ثانوي', 'g2s': 'ثانوي', 'g3s': 'ثانوي'}
GRADE_WORD = {'p1': 'الأول', 'p2': 'الثاني', 'p3': 'الثالث', 'p4': 'الرابع',
              'p5': 'الخامس', 'p6': 'السادس', 'g1p': 'الأول', 'g2p': 'الثاني',
              'g3p': 'الثالث', 'g1s': 'الأول', 'g2s': 'الثاني', 'g3s': 'الثالث'}

# صفوف مش صف نقل عام: مواد غير مضافة، تقييم، مستوى رفيع، تعليم فني، تربية خاصة،
# تعليم مجتمعي. دي مبتاخدش مكان العدّاد — بتتعرض تحت كمواعيد تانية.
OFF = ['غير المضافة', 'ما تضافش', 'التقييم', 'المستوى الرفيع', 'الفني', 'المهني',
       'المجتمعي', 'التربية الخاصة', 'للصم', 'الصم', 'المكفوفين', 'المنازل', 'الزراعي',
       'التجاري', 'الفندقي', 'الصناعي', 'رياض أطفال', 'القديم']

GROUP_123 = r'(الأول والثاني والثالث|الأول-الثالث|الأول–الثالث|الأول حتى الثالث)'
GROUP_456 = r'(الرابع والخامس والسادس|الرابع-السادس|الرابع حتى السادس)'


def grade_match(gid, L):
    """1 = الصف نفسه · 2 = مجموعة فيها الصف · 3 = المرحلة · 4 = صفوف النقل عمومًا."""
    w, st = GRADE_WORD[gid], STAGE_WORD[gid]
    if gid in ('p1', 'p2', 'p3'):
        if st in L and re.search(GROUP_123, L):
            return 2
        if st in L and re.search(w + r'\s+الابتدائي', L):
            return 1
        if re.search(r'صفوف النقل الابتدائي|النقل الابتدائي', L):
            return 3
    elif gid in ('p4', 'p5', 'p6'):
        if st in L and re.search(w + r'\s+الابتدائي', L):
            return 1
        if st in L and re.search(GROUP_456, L):
            return 2
        if re.search(r'صفوف النقل الابتدائي|النقل الابتدائي', L):
            return 3
    elif gid in ('g1p', 'g2p'):
        if 'الشهادة' in L or re.search(r'الثالث\s+الإعدادي', L):
            return 0
        if 'الإعدادي' in L:
            if re.search(r'الأول والثاني|صفوف النقل|النقل الإعدادي', L):
                return 2
            return 1 if w in L else 0
        if re.search(r'صفوف النقل الإعدادي|النقل الإعدادي', L):
            return 3
    elif gid == 'g3p':
        if 'الشهادة' in L or re.search(r'الثالث\s+الإعدادي', L):
            return 1
        return 0
    elif gid in ('g1s', 'g2s'):
        if 'الفني' in L or 'الثالث' in L:
            return 0
        if 'الثانوي' in L:
            if re.search(r'الأول والثاني|صفوف النقل|النقل الثانوي', L):
                return 2
            return 1 if w in L else 0
        if re.search(r'صفوف النقل الثانوي|النقل الثانوي', L):
            return 3
    if gid in TRANSFER and re.search(r'صفوف النقل|النقل', L):
        return 4
    return 0


def is_off(label):
    return any(w in label for w in OFF)


def best_row(gid, rows):
    cands = []
    for i, r in enumerate(rows):
        if 'bad' in r or is_off(r['label']):
            continue
        sc = grade_match(gid, r['label'])
        if sc:
            cands.append((sc, i, r))
    if not cands:
        return None
    cands.sort(key=lambda x: (x[0], x[1]))
    return cands[0][2]


def iso_from_slash(s):
    m = re.search(r'(\d{4})\s*/\s*(\d{1,2})\s*/\s*(\d{1,2})', norm_digits(s))
    if not m:
        return None
    return '%s-%02d-%02d' % (m.group(1), int(m.group(2)), int(m.group(3)))


def hour(t):
    m = re.match(r'\s*(\d{1,2})', norm_digits(t or ''))
    return int(m.group(1)) if m else 99


def h3_subject_tables(body):
    """جداول المواد اللي عنوانها h3 فيه اسم الصف (الإسكندرية مثلًا)."""
    out = {}
    chunks = re.split(r'<h3[^>]*>', body)
    for ch in chunks[1:]:
        label = clean(ch.split('</h3>')[0])
        t = re.search(r'<table class="tbl">(.*?)</table>', ch, re.S)
        if not t:
            continue
        rows = re.findall(r'<tr>(.*?)</tr>', t.group(1), re.S)
        if not rows:
            continue
        hdr = [clean(c) for c in re.findall(r'<td[^>]*>(.*?)</td>', rows[0], re.S)]
        if 'المادة' not in hdr:
            continue
        sess = []
        for r in rows[1:]:
            cells = [clean(c) for c in re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)]
            if len(cells) < len(hdr):
                continue
            try:
                rg = parse_range(cells[hdr.index('اليوم والتاريخ')]) if 'اليوم والتاريخ' in hdr else None
            except BadDate:
                rg = None
            if not rg:
                continue
            sess.append({'d': rg[0], 's': cells[hdr.index('المادة')],
                         'from': cells[hdr.index('الوقت')] if 'الوقت' in hdr else '',
                         'to': ''})
        if sess:
            sess.sort(key=lambda x: (x['d'], hour(x['from'])))
            out[label] = sess
    return out


GOV_NOTES = {
    'suez': '١٩ يناير يوم توقف مذكور في الخبر (عيد الغطاس) — مصدر واحد بس، مش مؤكد.',
    'cairo': 'صور مديرية التربية والتعليم بالقاهرة نفسها عنوانها «مقترح جدول امتحان» — '
             'التطبيق بيعرض المواعيد ومصدرها، ومش بيقول عليها معتمدة.',
}

# المحافظات اللي صور جداولها نفسها مكتوب عليها «مقترح» — الحالة على الكارت بتبقى
# «مقترح» مش «رسمي»، حتى لو البوابة الرسمية أعلنت الاعتماد.
MUQTARAH = {'cairo'}

# صف مصدره أدق من تصنيف المحافظة: القليوبية تصنيفها «خبر» من 17 ديسمبر (الثالث الإعدادي)،
# والأول والثاني الإعدادي جايين من بيان 24 ديسمبر — فالصف بياخد تصنيف مصدره هو.
# التصنيف على مستوى المحافظة بيفضل زي ما هو، والفرق مقصود ومكتوب هنا مش مخفي.
ENTRY_FIX = {
    ('qalyubia', 'g1p'): {'cls': 'statement', 'src': 'https://nabdmasr.news/11744/', 'upd': '24 ديسمبر 2026'},
    ('qalyubia', 'g2p'): {'cls': 'statement', 'src': 'https://nabdmasr.news/11744/', 'upd': '24 ديسمبر 2026'},
}

# نطاق التاريخ: الجيزة عندها صفحة تانية على نفس الموقع بتقول «مديرية الجيزة ما
# نشرتش جدول موحّد. الجداول دي لإدارات بعينها» (/dates/gov/giza/). الكارت لازم
# يقول كده، عشان تاريخ إدارة ميتعرضش على إنه تاريخ محافظة.
SCOPE_NOTES = {
    'giza': 'الجداول المنشورة إدارات مش جدول موحّد للمحافظة — اسأل مدرستك.',
}

CLS_NOTE = {
    'official': 'صورة جدول رسمي اتقرأت بالعين',
    'statement': 'بيان أو تغطية صحفية — مش صورة جدول',
    'news': 'خبر اعتماد — من غير جدول',
    'waiting': 'المحافظة لسه ما أعلنتش',
}


def build():
    govs_meta = json.load(open('assets/data/dates-govs.json', encoding='utf-8'))['governorates']
    dates = json.load(open('assets/data/dates-2027.json', encoding='utf-8'))
    sched = json.load(open('data/schedules-jan2027.json', encoding='utf-8'))
    html = open('dates/index.html', encoding='utf-8').read()
    secs = sections(html)
    name_to_slug = {g['name']: g['id'] for g in govs_meta}
    gids = [g[0] for g in GRADES]

    # ١) جداول المواد بالصور (٣ محافظات): مجموعة واحدة لكل صف — الصباحية لو موجودة
    subj = {}
    SPECIAL = ['مكفوفين', 'الصم', 'صم ', 'المهني', 'الفني', 'منازل', 'خدمات', 'مجتمعي']
    for grp in sched['groups']:
        slug = name_to_slug.get(grp['gov'])
        if not slug:
            continue
        if any(w in (grp.get('cat') or '') for w in SPECIAL):
            continue          # جداول فئات خاصة — مش جدول صف نقل عام
        sess = []
        for r in grp['rows']:
            d = iso_from_slash(r['اليوم والتاريخ'])
            if not d:
                continue
            sess.append({'d': d, 's': r['المادة'], 'from': r['من'], 'to': r['إلى']})
        if not sess:
            continue
        sess.sort(key=lambda x: (x['d'], hour(x['from'])))
        cand = {'label': grp['grade'], 'cat': grp.get('cat', ''),
                'srcs': [s['image'] for s in grp['sources']], 'sessions': sess}
        for gid in gids:
            if not grade_match(gid, grp['grade']):
                continue
            key = slug + '|' + gid
            prev = subj.get(key)
            if prev is None or ('صباحي' in cand['cat'] and 'صباحي' not in prev['cat']):
                subj[key] = cand

    entries, report, skipped = {}, {}, []
    for meta in govs_meta:
        slug = meta['id']
        body = secs.get(slug, '')
        rows = table_rows(body) if body else []
        skipped += [r for r in rows if 'bad' in r]
        h3s = {}
        for label, sess in h3_subject_tables(body or '').items():
            for gid in gids:
                if grade_match(gid, label) in (1, 2):
                    h3s.setdefault(gid, {'label': label, 'sessions': sess})
        upd = re.search(r'آخر تحديث لهذه المحافظة:\s*([^<]+)', body or '')
        banner = re.search(r'<b>مصدر[^<]*</b>\s*([^<]+)', body or '')
        links = re.findall(r'href="(https?://[^"]+)"', body or '')
        for gid in gids:
            row = best_row(gid, rows)
            s = subj.get(slug + '|' + gid)
            h = h3s.get(gid)
            if not row and not s and not h:
                report.setdefault(slug, {})[gid] = None
                continue
            e = {'cls': meta['class'], 'href': '/dates/#' + slug}
            if upd:
                e['upd'] = clean(upd.group(1))
            if s:
                e.update({'sessions': s['sessions'], 'label': s['label'], 'cat': s['cat'],
                          'srcs': s['srcs'], 'src_note': 'صورة جدول رسمي اتقرأت بالعين',
                          'first': s['sessions'][0]['d'],
                          'last': s['sessions'][-1]['d'],
                          'subject': s['sessions'][0]['s'],
                          'time': (s['sessions'][0]['from'] + ' – ' + s['sessions'][0]['to']).strip(' –')})
            elif h:
                e.update({'sessions': h['sessions'], 'label': h['label'], 'first': h['sessions'][0]['d'],
                          'last': h['sessions'][-1]['d'], 'subject': h['sessions'][0]['s'],
                          'time': h['sessions'][0]['from'],
                          'src_note': 'صورة جدول رسمي اتقرأت بالعين'})
            if row and not s:
                e.setdefault('first', row['from'])
                e['last'] = row['to']
                e['label'] = row['label']
                e['chip'] = row['chip']
                e['src_note'] = ('صورة جدول رسمي اتقرأت بالعين' if row['chip'] == 'صورة'
                                 else 'بيان أو تغطية صحفية — مش صورة جدول' if row['chip'] == 'بيان'
                                 else CLS_NOTE.get(meta['class']))
                if not e.get('subject'):
                    e['subject'] = None
            elif row and s:
                e['range'] = {'from': row['from'], 'to': row['to'], 'label': row['label']}
            if not e.get('src_note'):
                e['src_note'] = clean(banner.group(1)) if banner else CLS_NOTE.get(meta['class'])
            if links:
                e['src'] = links[0]
            if slug in GOV_NOTES:
                e['note'] = GOV_NOTES[slug]
            if slug in MUQTARAH:
                e['muqtarah'] = True
            if slug in SCOPE_NOTES:
                e['scope'] = SCOPE_NOTES[slug]
            extras = []
            for r in rows:
                if 'bad' in r or not is_off(r['label']):
                    continue
                if grade_match(gid, r['label']) or grade_match(gid, r['label'] + ' ' + r['label']):
                    if any(x['label'] == r['label'] for x in extras):
                        continue
                    extras.append({'label': r['label'], 'from': r['from'], 'to': r['to']})
            if extras:
                e['extras'] = extras[:4]
            if (slug, gid) in ENTRY_FIX:
                e.update(ENTRY_FIX[(slug, gid)])
            entries[slug + '|' + gid] = e
            report.setdefault(slug, {})[gid] = e.get('label')

    # الشهادة الإعدادية: الجدول الموحّد من الوزارة لمحافظة مالهاش صف شهادة
    prep = dates['prep_certificate_schedule']
    prep_rows = [{'d': r['date'], 's': r['subject'], 'from': r['from'], 'to': r['to']} for r in prep['rows']]
    # محافظة عندها صف شهادة بيبدأ في نفس يوم الجدول الموحّد: المواد اللي في أول يوم
    # معروفة من الجدول الموحّد نفسه، فبنحطها — مش بنسيبها «أول يوم امتحانات».
    for key, e in list(entries.items()):
        if key.endswith('|g3p') and e.get('first') == prep_rows[0]['d'] and not e.get('sessions'):
            e['sessions'] = prep_rows
            e['subject'] = prep_rows[0]['s']
            e['time'] = prep_rows[0]['from'] + ' – ' + prep_rows[0]['to']
            e['badge'] = 'الجدول الموحّد من الوزارة'
            e.pop('muqtarah', None)
            gov_name = next(g['name'] for g in govs_meta if g['id'] == key.split('|')[0])
            e['src_note'] = ('الجدول الموحّد للشهادة الإعدادية من الوزارة (بيان ٨ ديسمبر ٢٠٢٦) — '
                             'ومحافظة %s اعتمدت نفس اليوم' % gov_name)
    for meta in govs_meta:
        key = meta['id'] + '|g3p'
        if key in entries:
            continue
        body = secs.get(meta['id'], '')
        links = re.findall(r'href="(https?://[^"]+)"', body or '')
        entries[key] = {'cls': meta['class'], 'href': '/dates/#g3p', 'label': 'الشهادة الإعدادية',
                        'first': prep_rows[0]['d'], 'last': prep_rows[-1]['d'],
                        'subject': prep_rows[0]['s'], 'time': prep_rows[0]['from'] + ' – ' + prep_rows[0]['to'],
                        'sessions': prep_rows, 'src': dates['national_framework']['source']['url'],
                        'src_note': 'الجدول الموحّد من وزارة التربية والتعليم (بيان ٨ ديسمبر ٢٠٢٦)',
                        'national': True}
        # محافظة ليها قسم في /dates/ بمصدرها وتاريخها: المصدر ده بيظهر على الشهادة كمان،
        # ومش بنغيّر التواريخ — التواريخ تواريخ الوزارة، والمصدر بيثبت إن المحافظة قالتها.
        if meta.get('last_update'):
            entries[key]['upd'] = meta['last_update']
        if links:
            entries[key]['src'] = links[0]
        if meta['id'] in GOV_NOTES:
            entries[key]['note'] = GOV_NOTES[meta['id']]

    return {
        'built': dates.get('sources_reviewed') or dates.get('last_checked'),
        'framework': {
            'transfer': dates['national_framework']['transfer_grades_window'],
            'prep': dates['national_framework']['prep_certificate'],
            'no_exam_days': dates['national_framework']['no_exams_days'],
            'src': dates['national_framework']['source']['url'],
        },
        'grades': [{'id': g, 'label': l, 'stage': st} for g, l, st in GRADES],
        'govs': [{'id': g['id'], 'name': g['name'], 'cls': g['class'], 'upd': g.get('last_update')}
                 for g in govs_meta],
        'entries': entries,
    }, report, skipped


def main(argv):
    data, report, skipped = build()
    blob = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    if '--check' in argv:
        cur = open(OUT, encoding='utf-8').read().strip() if os.path.exists(OUT) else ''
        if cur != blob:
            print('FAIL: %s مش مطابق للمصادر — شغّل السكربت من غير --check' % OUT)
            return 1
        print('OK: %s مطابق' % OUT)
        return 0
    os.makedirs('app', exist_ok=True)
    open(OUT, 'w', encoding='utf-8').write(blob + '\n')
    print('كتبت %s — %d مدخل، %d محافظة، %d صف' % (OUT, len(data['entries']), len(data['govs']), len(data['grades'])))
    if '--report' in argv:
        for g in data['govs']:
            got = {k.split('|')[1]: v for k, v in data['entries'].items() if k.startswith(g['id'] + '|')}
            print('## %s (%s) — %d' % (g['name'], g['cls'], len(got)))
            for gid in [x[0] for x in GRADES]:
                e = got.get(gid)
                if not e:
                    print('   %-4s —' % gid)
                else:
                    print('   %-4s %s → %s | %s | %s' % (gid, e.get('first'), e.get('last'),
                                                         (e.get('label') or '')[:38], e.get('src_note')))
    if skipped:
        print('صفوف مش مفهومة (اتشالت):')
        for s in skipped:
            print('  -', s['label'], '|', s['bad'])
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
