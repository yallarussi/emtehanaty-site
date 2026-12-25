#!/usr/bin/env python3
"""خطة عناوين الصفحات اللي عنوانها مبيحملش مادتها — قبل → بعد، من غير تنفيذ.

الصيغة: [المادة] · [المميِّز] · [السنة] | امتحاناتي
هدف ٦٠ حرف، سقف ٧٥، والطول مش مانع للنشر. المميِّز قصير، والتكرار ممنوع.
"""
import html, json, os, re, sys

from subject_canon import canon, contains

BRAND = ' | امتحاناتي'
TARGET, CAP = 60, 75

LANGWORDS = {
    'إنجليزي': 'EN', 'انجليزي': 'EN', 'إنجليزى': 'EN', 'الإنجليزية': 'EN', 'الانجليزية': 'EN',
    'فرنساوي': 'FR', 'فرنسي': 'FR', 'الفرنسية': 'FR',
    'ألماني': 'DE', 'الالمانية': 'DE', 'الألمانية': 'DE',
    'إيطالي': 'IT', 'الإيطالية': 'IT', 'الايطالية': 'IT',
    'إسباني': 'ES', 'الإسبانية': 'ES', 'الاسبانية': 'ES',
    'صيني': 'ZH', 'الصينية': 'ZH',
    'عربي': 'AR', 'العربية': 'AR',
}
SHORT = {'EN': 'إنجليزي', 'FR': 'فرنساوي', 'DE': 'ألماني', 'IT': 'إيطالي', 'ES': 'إسباني', 'ZH': 'صيني', 'AR': 'عربي'}


def field_of(s):
    m = re.search(r'<th>المادة</th>\s*<td>(.*?)</td>', s, re.S)
    return re.sub('<[^>]+>', '', m.group(1)).strip() if m else None


def rows_of(s):
    return {m.group(1).strip(): re.sub('<[^>]+>', '', m.group(2)).strip()
            for m in re.finditer(r'<tr>\s*<th>(.*?)</th>\s*<td>(.*?)</td>', s, re.S)}


def _segments(title):
    return [x.strip() for x in re.split(r'[،,]|\s+[—–]\s+|\s+·\s+', title) if x.strip()]


def _clean_seg(seg):
    seg = re.sub(r'\b(?:19|20)\d\d\s*/\s*(?:19|20)?\d\d\b', '', seg)
    seg = re.sub(r'\b(?:19|20)\d\d\b', '', seg)
    seg = re.sub(r'الصف\s+\S+\s+\S+\s*$', '', seg)
    seg = re.sub(r'^(?:الأول|الثاني|الثالث|الرابع|الخامس|السادس)\s+(?:الابتدائي|الإعدادي|الثانوي|الاعدادي|الثانوى)\s*$', '', seg)
    seg = re.sub(r'\(\s*\d+\s*-\s*g\d+\s*\)', '', seg)
    seg = re.sub(r'\(\s*\d+\s*\)', '', seg)
    return re.sub(r'\s+', ' ', seg).strip(' -—·')


def discriminators(title, r, field_of_title):
    """المميِّز القصير من العنوان القديم. الباقي بيتحفظ كاحتياطي للتفريق بس."""
    out = []
    t = title

    def has(*pats):
        return any(re.search(p, t) for p in pats)

    if has(r'دور\s*أول', r'الدور\s*الأول'):
        out.append('دور أول')
    elif has(r'دور\s*ثان(?:ي)?', r'الدور\s*الثاني'):
        out.append('دور تاني')
    if has(r'دمج'):
        out.append('دمج')
    for pat, label in ((r'إعاقة\s*بصرية|بصري', 'إعاقة بصرية'),
                       (r'إعاقة\s*سمعية|سمعي', 'إعاقة سمعية'),
                       (r'إعاقة\s*حركية|حركي', 'إعاقة حركية')):
        if re.search(pat, t):
            out.append(label)
    m = re.search(r'الجزء\s*(الأول|الاول|الثاني|الثانى|1|2|١|٢)', t)
    if m:
        out.append('الجزء ' + ('١' if m.group(1) in ('الأول', 'الاول', '1', '١') else '٢'))
    g = re.search(r'إدارة\s*تعليمية\s*[—–-]\s*(\S+)', t)
    if g:
        out.append(g.group(1))
    if re.search(r'الاسئلة\s*الموضوعية|أسئلة\s*موضوعية', t):
        out.append('موضوعية')
    elif re.search(r'الاسئلة\s*المقالية|أسئلة\s*مقالية', t):
        out.append('مقالية')
    if re.search(r'الشعبة\s*الادبية|الشعبة\s*الأدبية', t):
        out.append('أدبي')
    elif re.search(r'الشعبة\s*العلمية', t):
        out.append('علمي')
    m = re.search(r'نسخة\s*(\d+)', t)
    if m:
        out.append('نسخة ' + m.group(1))
    m = re.search(r'الأسبوع\s*(\d+)', t)
    if m:
        out.append('الأسبوع ' + m.group(1))
    for pat, label in ((r'قصة', 'قصة'), (r'تقييمات|Assessments', 'تقييمات'),
                       (r'مواصفات', 'مواصفات'), (r'نموذج\s*إجابة|نماذج\s*الاجابة', 'نموذج إجابة'),
                       (r'تدريبات', 'تدريبات'), (r'كتاب\s*الطالب', 'كتاب الطالب'),
                       (r'ورقة\s*استرشادية|نموذج\s*استرشادي|النموذج\s*الاسترشادي', 'نموذج استرشادي'),
                       (r'امتحان', 'امتحان')):
        if has(pat) and label not in out:
            out.append(label)
    ftoks = set(canon(field_of_title)[0])
    extra = []
    for seg in _segments(title):
        c = _clean_seg(seg)
        if not c:
            continue
        st = canon(c)[0]
        if st and set(st) <= ftoks:
            continue
        if re.search(r'وغيرها$', c):
            continue
        if re.fullmatch(r'(?:اللغة\s+)?الاجنبية\s+(?:الاولي|الأولى|الثانية|الثانيه)', c):
            continue
        if c not in extra:
            extra.append(c)
    return out, extra


def languages(title, field):
    """لغة الورقة من العنوان، من غير تكرار لو المادة نفسها شايلة اللغة."""
    ftags = canon(field)[1]
    tags = []
    for w, tag in LANGWORDS.items():
        if re.search(r'(?<![\u0621-\u064A])(?:ال)?' + w + r'(?![\u0621-\u064A])', title):
            if tag not in tags:
                tags.append(tag)
    return [SHORT[t] for t in tags if t not in ftags]


def build(field, disc, langs, year):
    parts = [field] + disc + langs
    if year:
        parts.append(year)
    return ' · '.join([x for x in parts if x and x.strip()])


def trim(parts, field, year):
    """ترتيب التقطيع لما نعدّي السقف — المادة والدور والنسخة واللغة ميتلمسوش."""
    parts = list(parts)

    def join():
        return ' · '.join([x for x in parts if x and x.strip()])

    if len(join()) <= CAP:
        return parts
    if 'امتحان' in parts:
        parts.remove('امتحان')
        if len(join()) <= CAP:
            return parts
    parts = [('١' if p == 'الجزء ١' else '٢' if p == 'الجزء ٢' else p) for p in parts]
    if len(join()) <= CAP:
        return parts
    if year:
        parts = [p for p in parts if p != year]
        if len(join()) <= CAP:
            return parts
    parts = [p.replace('إعاقة بصرية', 'بصري').replace('إعاقة سمعية', 'سمعي') for p in parts]
    return parts


BUCKETS = ('كل الشعب', 'مواد متعدد', 'علوم', 'رياضيات', 'عام')

ORDINALS = ('الأول', 'الثاني', 'الثالث', 'الرابع', 'الخامس', 'السادس')
# مادة اسمها الرسمي إنجليزي عند الوزارة: الاسم الإنجليزي بيفضل في العنوان
LATIN_NAME = ('التاريخ المصري', 'الثقافة المالية')
SUBJECT_WORDS = ('كيمياء', 'فيزياء', 'أحياء', 'احياء', 'علوم', 'رياضيات', 'جيولوجيا', 'تاريخ', 'جغرافيا')


def multi_subject(d):
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'multi-subject.json')
    if not os.path.exists(p):
        return None
    return json.load(open(p, encoding='utf-8')).get(d)


def components_of(title, field):
    """المادة سلة: أسماء المواد اللي في العنوان القديم ومش في الحقل."""
    ft = set(canon(field)[0])
    out = []
    for w in SUBJECT_WORDS:
        if re.search(r'(?<![\u0621-\u064A])(?:ال)?' + w + r'(?![\u0621-\u064A])', title):
            cw = canon(w)[0]
            if cw and not set(cw) <= ft and w not in out:
                out.append(w)
    return out


def latin_name(title, field):
    if not any(f in field for f in LATIN_NAME):
        return None
    m = re.search(r'\b([A-Z][A-Za-z]{3,})\b', title)
    return m.group(1) if m else None


def dedupe_parts(parts):
    """مفيش قسم بيقول حاجة قسم تاني قالها."""
    out = list(parts)
    joined = ' '.join(out)
    if 'الشعبة' in joined:
        out = [x for x in out if x not in ('أدبي', 'علمي')]
    seen = []
    for x in out:
        if x not in seen:
            seen.append(x)
    out = seen
    if sum(1 for x in out if 'نموذج استرشادي' in x) > 1:
        first = True
        keep = []
        for x in out:
            if 'نموذج استرشادي' in x:
                if first:
                    keep.append(x)
                    first = False
                continue
            keep.append(x)
        out = keep
    if 'نماذج الاجابة' in joined or 'نموذج إجابة' in joined:
        keep = [x for x in out if x in ('نماذج الاجابة الشعبة الادبية', 'نماذج الاجابة الشعبة العلمية')]
        if keep:
            out = [x for x in out if x != 'نموذج إجابة']
    return out


def bucket_subject(title, field):
    """حقل المادة سلة (كل الشعب / مواد متعددة): المادة الحقيقية في العنوان القديم."""
    if not any(b in field for b in BUCKETS):
        return None
    seg = _segments(title)[0] if _segments(title) else ''
    seg = _clean_seg(seg)
    seg = re.sub(r'^(?:نموذج|نماذج)\s*(?:إجابة|اجابة)\s*', '', seg)
    seg = re.sub(r'^ورقة\s*(?:امتحان)?\s*', '', seg)
    seg = re.sub(r'^(?:كتاب\s*الطالب|مواصفات)\s*', '', seg)
    return seg.strip(' -—·') or None


def plan_rows(root='.'):
    rows = []
    for d in sorted(os.listdir(os.path.join(root, 'w'))):
        p = os.path.join(root, 'w', d, 'index.html')
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf-8').read()
        t = re.search(r'<title>(.*?)</title>', s, re.S)
        field = field_of(s)
        if not t or not field:
            continue
        old = t.group(1)
        plain = re.sub(r'\s*\|\s*امتحاناتي\s*$', '', old).strip()
        if contains(plain, field) and not multi_subject(d):
            continue
        r = rows_of(s)
        year = r.get('العام الدراسي', '')
        disc, extra = discriminators(plain, r, field)
        langs = languages(plain, field)
        ms = multi_subject(d)
        bsub = bucket_subject(plain, field)
        if ms:
            disc, extra = [], []
            parts = ms + ([year] if year else [])
            parts = dedupe_parts(parts)
            rows.append({'dir': d, 'old': old, 'field': field, 'parts': parts,
                         'file': r.get('اسم الملف', ''), 'suspect': False, 'extra': []})
            continue
        comp = components_of(plain, field)
        if comp and bsub and any(w in bsub for w in comp):
            comp = []          # المادة الحقيقية في القسم الأول بنصها الكامل
        elif comp:
            bsub = None
        ordm = re.search(r'النموذج\s+الاسترشادي\s+(' + '|'.join(ORDINALS) + r')', plain)
        if ordm:
            comp = comp + [ordm.group(1)]
        lat = latin_name(plain, field)
        extra_bits = list(comp)
        if lat:
            extra_bits.append('(' + lat + ')')
        parts = trim([field] + ([bsub] if bsub else []) + extra_bits + disc + langs + ([year] if year else []), field, year)
        parts = dedupe_parts(parts)
        ftags = canon(field)[1]
        ttags = tuple(sorted({t for w, t in LANGWORDS.items() if re.search(r'(?<![\u0621-\u064A])' + w + r'(?![\u0621-\u064A])', plain)}))
        suspect = bool(ftags and ttags and not set(ftags) & set(ttags))
        rows.append({'dir': d, 'old': old, 'field': field, 'parts': parts, 'file': r.get('اسم الملف', ''), 'suspect': suspect, 'extra': extra,
                     'year': year, 'disc': disc, 'langs': langs})

    # مفيش عنوانين متطابقين: مميِّز زيادة، وبعدها كلمة من اسم الملف
    seen = {}
    for row in rows:
        tries = 0
        while ' · '.join([x for x in row['parts'] if x and x.strip()]) in seen and tries < 6:
            tries += 1
            extra = [x for x in row['disc'] if x not in row['parts']]
            if extra:
                row['parts'] = row['parts'] + [extra[0]]
            else:
                spare = [x for x in row.get('extra', []) if x not in row['parts']]
                if spare:
                    used = set()
                    for pt in row['parts']:
                        used |= set(canon(pt)[0])
                    stop = {'نماذج', 'ورقه', 'امتحان', 'الصف', 'الطالب', 'كتاب'}
                    toks = [w for w in spare[0].split()
                            if canon(w)[0] and set(canon(w)[0]) - used
                            and not set(canon(w)[0]) & stop]
                    add = ' '.join(toks).strip(' -—·')
                    if add:
                        row['parts'] = row['parts'] + [add]
                    row['extra'] = spare[1:]
                else:
                    row['clash'] = True
                    break
        seen[' · '.join([x for x in row['parts'] if x and x.strip()])] = row['dir']

    return rows


def main(root='.'):
    rows = plan_rows(root)
    over = []
    for row in rows:
        new = ' · '.join([x for x in row['parts'] if x and x.strip()])
        flag = ''
        if len(new) > CAP:
            over.append(row['dir'])
            flag = '  <== فوق السقف'
        if row.get('suspect'):
            flag += '  <== حقل المادة مش مطابق للغة العنوان — مراجعة'
        if row.get('clash'):
            flag += '  <== لسه متكرر'
        print('%s\n  - %s\n  + %s | امتحاناتي   [%d]%s' % (row['dir'], row['old'], new, len(new), flag))
    dup = len(rows) - len({' · '.join(r['parts']) for r in rows})
    print('\n%d titles | duplicates %d | over cap %d | suspect field %d | unresolved clash %d'
          % (len(rows), dup, len(over), sum(1 for r in rows if r.get('suspect')), sum(1 for r in rows if r.get('clash'))))
    if over:
        print('over:', ' '.join(over))
    lens = [len(' · '.join(r['parts'])) for r in rows]
    print('length min %d max %d' % (min(lens), max(lens)))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '.')
