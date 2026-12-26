#!/usr/bin/env python3
"""gate_grade_tables — every subject table on a /dates/<grade>/ page must be that grade's own table.

The model is the published per-grade table on /dates/ (dates/index.html): each governorate
section there holds one subsection per grade, and the subsection's tables are the truth for
that grade. A grade page may show a table only if, on (subject, day, duration, time) for every
row, it equals a model table for the same grade — and, when the page labels a table
«صباحية» / «مسائية», the shift of that model table must match the label.

Comparison is deliberately NOT on dates alone: a page can carry the right dates with another
grade's subjects (that is exactly how the Cairo morning/evening swap shipped), so the subject
list, its count, and the shift label are all checked.

Sections marked data-sched="source" are NOT judged here: they are special-track tables
(صم / مكفوفين / تعليم مجتمعي / شهادة إتمام الأساسي) that the per-grade model on /dates/ does
not describe. They are checked instead by gate_sched_rows.py against data/schedules-jan2027.json,
row for row — the file the tables were transcribed from.

Usage: python3 scripts/gate_grade_tables.py dist [--verbose]
Exit 0 = every grade page is its own grade; 1 = at least one table belongs to another grade.
"""
import re, html, sys, os

SLUGS = ['p1-p3', 'p4', 'g5p-g6p', 'g1p', 'g2p', 'g3p', 'g1s', 'g2s']

# model subsection heading -> the grade page(s) it is the truth for
GRADE_OF = {
    'الأول والثاني والثالث الابتدائي — الصفوف التلاتة نفس الجدول': ['p1-p3'],
    'الرابع الابتدائي': ['p4'],
    'الخامس والسادس الابتدائي — الصفين نفس الجدول': ['g5p-g6p'],
    'الأول والثاني الإعدادي — المواد اللي ما تضافش للمجموع — الصفين نفس الجدول': ['g1p', 'g2p'],
    'الأول الإعدادي': ['g1p'],
    'الثاني الإعدادي': ['g2p'],
    'الثالث الإعدادي': ['g3p'],
    'الأول الثانوي': ['g1s'],
    'الثاني الثانوي (نظام قديم)': ['g2s'],
    'الأول الابتدائي': ['p1-p3'],
    'الثاني الابتدائي': ['p1-p3'],
    'الثالث الابتدائي': ['p1-p3'],
    'الرابع الابتدائي — جدول المواد': ['p4'],
    'الخامس الابتدائي': ['g5p-g6p'],
    'السادس الابتدائي': ['g5p-g6p'],
}

# h2-level tables in the model that are the truth for one grade (the unified schedule)
H2_GRADE = {
    'الشهادة الإعدادية (الثالث الإعدادي) — الجدول الموحّد': 'الثالث الإعدادي',
}

GRADE_WORDS = ('الابتدائي', 'الإعدادي', 'الثانوي')


def norm(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', ' ', s))).strip()


def tables_of(fragment):
    out = []
    for tb in re.findall(r'<table.*?</table>', fragment, re.S):
        rows = []
        for tr in re.findall(r'<tr.*?</tr>', tb, re.S):
            rows.append([norm(c) for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', tr, re.S)])
        out.append(rows)
    return out


def sections(s):
    """[(gov, grade, shift, fragment)] — each table's nearest h2/h4/h5 heading chain."""
    heads = [(m.start(), m.end(), int(m.group(1)), norm(m.group(2)))
             for m in re.finditer(r'<h([1-6])[^>]*>(.*?)</h\1>', s, re.S)]
    out = []
    gov = grade = shift = ''
    for i, (a, b, lvl, text) in enumerate(heads):
        end = heads[i + 1][0] if i + 1 < len(heads) else len(s)
        if lvl <= 2:
            gov = re.sub(r'^محافظة\s+', '', text.split('—')[0]).strip()
            grade = H2_GRADE.get(text, '')
            shift = ''
        elif lvl == 3:
            # in the model a governorate's h3 is a grade name; on a grade page the h3 is
            # «القاهرة — الفترة الصباحية», i.e. governorate + shift.
            if any(w in text for w in GRADE_WORDS) and 'الفترة' not in text:
                grade = text
                shift = ''
                out.append((gov, grade, shift, text, s[b:end]))
                continue
            if 'الصباحية' in text:
                shift = 'صباحي'
            elif 'المسائية' in text:
                shift = 'مسائي'
            if '—' in text and not grade:
                gov = re.sub(r'^محافظة\s+', '', text.split('—')[0]).strip() or gov
        elif lvl == 4:
            grade = text
            shift = ''
        elif lvl == 5:
            shift = 'صباحي' if 'الصباحية' in text else ('مسائي' if 'المسائية' in text else '')
        out.append((gov, grade, shift, text, s[b:end]))
    return out


def signature(rows):
    if not rows:
        return None
    hdr = rows[0]
    def col(prefix):
        for i, c in enumerate(hdr):
            if c.startswith(prefix):
                return i
        return None
    si, di, zi, ti = col('المادة'), col('اليوم'), col('الزمن'), col('الوقت')
    if si is None:
        return None
    sig = []
    for r in rows[1:]:
        if len(r) <= si or not r[si]:
            continue
        g = lambda i: r[i] if i is not None and len(r) > i else ''
        sig.append((r[si], g(di), g(zi), g(ti)))
    return frozenset(sig) if sig else None


def shift_of(rows):
    if not rows:
        return '?'
    ti = next((i for i, c in enumerate(rows[0]) if c.startswith('الوقت')), None)
    if ti is None:
        return '?'
    for r in rows[1:]:
        if len(r) > ti and r[ti]:
            m = re.match(r'(\d+)', r[ti])
            if m:
                return 'صباحي' if int(m.group(1)) <= 9 else 'مسائي'
    return '?'


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
    verbose = '--verbose' in sys.argv
    model_path = os.path.join(root, 'dates', 'index.html')
    if not os.path.exists(model_path):
        print('gate_grade_tables: no %s' % model_path)
        return 1
    model = open(model_path, encoding='utf-8').read()

    # index: signature -> [(gov, grade, shift, slugs, n)]
    index = {}
    govonly = {}
    model_counts = {}
    for gov, grade, shift, text, frag in sections(model):
        slugs = GRADE_OF.get(grade)
        for tb in tables_of(frag):
            sig = signature(tb)
            if not sig:
                continue
            entry = (gov, grade, shift or shift_of(tb), slugs or [], len(sig))
            if slugs:
                index.setdefault(sig, []).append(entry)
                for slug in slugs:
                    model_counts[slug] = model_counts.get(slug, 0) + 1
            elif gov:
                # a governorate table with no grade subheading: matchable only inside its own section
                govonly.setdefault(sig, []).append(entry)
    if not index:
        print('gate_grade_tables: model on /dates/ has no per-grade subject tables')
        return 1

    bad = []
    checked = 0
    for slug in SLUGS:
        page = os.path.join(root, 'dates', slug, 'index.html')
        if not os.path.exists(page):
            continue
        s = open(page, encoding='utf-8').read()
        found = 0
        for gov, grade, shift, heading, frag in sections(s):
            # الجداول المعلّمة data-sched="source" جداول مسارات خاصة (صم/مكفوفين/مجتمعي/شهادة أساسي)
            # الموديل العام مش بيوصفها — بتتفلتر هنا وبتتفّحص صف-بصف في gate_sched_rows.py
            for tb_raw in re.findall(r'<table.*?</table>', frag, re.S):
                if 'data-sched="source"' in tb_raw:
                    continue
                tb = [[norm(c) for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', tr, re.S)]
                      for tr in re.findall(r'<tr.*?</tr>', tb_raw, re.S)]
                sig = signature(tb)
                if not sig or len(sig) < 3:
                    continue
                found += 1
                checked += 1
                hits = index.get(sig, [])
                want_shift = shift or ('صباحي' if 'الصباحية' in heading else ('مسائي' if 'المسائية' in heading else ''))
                gov_hint = re.sub(r'^محافظة\s+', '', heading.split('—')[0]).strip()
                ok = [h for h in hits if slug in h[3]]
                if gov_hint and any(h[0] == gov_hint for h in hits):
                    narrowed = [h for h in ok if h[0] == gov_hint]
                    ok = narrowed if narrowed else ok
                if not ok and gov_hint:
                    alt = [h for h in govonly.get(sig, []) if h[0] == gov_hint]
                    if alt:
                        if verbose:
                            print('ok   %-8s %-44s %d مادة  %s/قسم المحافظة' % (slug, heading[:44], len(sig), gov_hint))
                        continue
                if not ok:
                    where = ('%s/%s' % (hits[0][0], hits[0][1][:40])) if hits else 'مش موجود في الموديل'
                    bad.append('%s — «%s»: الجدول (%d مادة) مش بتاع الصف ده؛ أقرب جدول في الموديل: %s'
                               % (slug, heading[:44], len(sig), where))
                    continue
                h = ok[0]
                if want_shift and h[2] and h[2] != want_shift:
                    bad.append('%s — «%s»: الجدول ده الفترة ال%s في الموديل (مكتوب عليه %s)'
                               % (slug, heading[:44], h[2], want_shift))
                    continue
                if verbose:
                    print('ok   %-8s %-44s %d مادة  %s/%s %s' % (slug, heading[:44], len(sig), h[0], h[1][:30], h[2]))
        need = model_counts.get(slug, 0)
        if found == 0 and need > 0:
            bad.append('%s — مفيش ولا جدول مواد في الصفحة، والموديل فيه %d جدول للصف ده' % (slug, need))

    print('gate_grade_tables: %d جدول مواد اتفحصوا في %d صفحة صف' % (checked, len(SLUGS)))
    if bad:
        print('FAIL: %d جدول مش بتاع صفحته' % len(bad))
        for b in bad[:40]:
            print('  ' + b)
        return 1
    print('OK: كل جدول مواد في صفحة صفه')
    return 0


if __name__ == '__main__':
    sys.exit(main())
