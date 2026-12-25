#!/usr/bin/env python3
"""gate_titles — عنوان كل صفحة في /g/ بيوعد بحاجة موجودة على الصفحة.

الشروط (سبيكة المكتب §٨):
 1. كل مسار في الـCSV موجود، ومفيش عنوانين متطابقين.
 2. العنوان ≤ ٧٥ حرف.
 3. «٢٠٢٧» في كل عنوان.
 4. شرطة واحدة كحد أقصى.
 5. كل كلمة بعد الشرطة ليها <h2> في نفس الصفحة (بعد شيل «و» و«ال» والسنة).
 6. أي مادة ليها نسخة بلغة تانية: الاتنين فيهم علامة اللغة.
 7. صفر «مراجعة» · صفر «ملخص» · صفر «مفيش».
 8. <title> في الصفحة = العنوان + « | امتحاناتي» بالظبط.
 9. أي زوج ≥ ٠٫٨٠ داخل نفس الصف لازم يكون متفرّق بكلمة مش موجودة في التاني.

    python3 scripts/gate_titles.py <dist> <csv> [--csv-only]
Exit 0 = كل الشروط عدّت. 1 = فيه فشل، بالسطر والسبب.
"""
import csv, os, re, sys, unicodedata
from itertools import combinations

YEAR = '٢٠٢٧'

# خريطة تصنيف محدودة (قرار الأب ٢٥ ديسمبر): كلمة فئة في العنوان بيغطيها أي قسم من أقسامها.
# مكتوبة كجدول صريح عشان أي حد يسأل «ليه العنوان ده عدّى» يلاقي الجواب في الكود.
CATEGORY = {
    'ملفات': ('كتاب', 'كتب', 'مواصفات', 'نماذج', 'أوراق'),
    'كتب': ('كتاب', 'كتب'),
    'أوراق': ('مواصفات', 'نماذج', 'أوراق'),
}
# علامات اللغة بعد الشرطة وصف للمادة، مش وعد بقسم — مستثناة من الشرط ٥.
LANG_AFTER_DASH = ('إنجليزي', 'فرنسي', 'عربي', 'ألماني', 'إيطالي', 'إسباني', 'ياباني')
# «لغة أولى» و«لغة ثانية» جزء من اسم المادة الرسمي — بيتشالوا من الفحص كجملة، مش كلمة كلمة.
LANG_PHRASES = ('لغة أولى', 'لغة ثانية')
# كلمات التغطية متتقبلش بالكلام: لازم الصفحة تسمّي أعضاء حقيقيين من المجموعة.
COVERAGE = {
    'كل الشعب': (('أدبي', 'علمي علوم', 'علمي رياضيات', 'علمي', 'أحياء'), 2),
    'كل الصفوف': (('الأول', 'الثاني', 'الثالث', 'الرابع', 'الخامس', 'السادس'), 2),
    'كل المواد': ((), 2),
    'كل المحافظات': ((), 27),
}
LANG_MARKERS = ('(عربي)', '(إنجليزي)', '(فرنسي)', 'باللغة العربية', 'باللغة الإنجليزية', 'إنجليزي ٢٠٢٧', 'فرنسي ٢٠٢٧')
BANNED = ('مراجعة', 'ملخص', 'مفيش')


def strip_tags(x):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', x)).strip()


def after_dash(title):
    t = title.split('|')[0]
    return t.split('—', 1)[1].strip() if '—' in t else ''


def words_after_dash(title):
    t = title.split('|')[0]
    if '—' not in t:
        return []
    after = t.split('—', 1)[1]
    for ph in LANG_PHRASES:
        after = after.replace(ph, ' ')
    for cov in COVERAGE:
        after = after.replace(cov, ' ')
    out = []
    for w in re.split(r'\s+', after.strip()):
        w = w.strip('()،.:«»')
        if not w or w == 'و' or w == YEAR:
            continue
        out.append(w)
    return out


def norm_word(w):
    w = w.strip('()،.:«»')
    if w.startswith('و') and len(w) > 2:
        w = w[1:]
    if w.startswith('ال') and len(w) > 3:
        w = w[2:]
    return w


def h2_texts(path):
    s = open(path, encoding='utf-8').read()
    return [strip_tags(m) for m in re.findall(r'(?s)<h2[^>]*>(.*?)</h2>', s)]


def tokens(t):
    t = re.sub(r'[«»()،.:|—]', ' ', t)
    return {norm_word(w) for w in re.split(r'\s+', t) if w and w not in (YEAR, 'و', 'امتحاناتي', 'امتحانات')}


def jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


SKIP_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'title-rewrite-skip.txt')


def load_skip():
    skip = {}
    if not os.path.exists(SKIP_FILE):
        return skip
    for line in open(SKIP_FILE, encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        parts = line.split('\t')
        skip[parts[0]] = parts[2] if len(parts) > 2 else ''
    return skip


def main(root, csv_path, csv_only=False):
    skip = load_skip()
    rows = [r for r in csv.DictReader(open(csv_path, encoding='utf-8-sig')) if r['path'].strip() not in skip]
    skipped = len(skip)
    bad = []
    titles = {}
    rule = {}
    for r in rows:
        path, new = r['path'].strip(), r['new_title'].strip()
        if len(new) > 75:
            bad.append((path, 'أطول من ٧٥', len(new)))
        if YEAR not in new:
            bad.append((path, 'مفيش ٢٠٢٧', new[:40]))
        if new.count('—') > 1:
            bad.append((path, 'أكتر من شرطة', new.count('—')))
        for w in BANNED:
            if w in new:
                bad.append((path, 'كلمة ممنوعة', w))
        if new in titles:
            bad.append((path, 'عنوان مكرر', titles[new]))
        titles[new] = path
        f = os.path.join(root, path.strip('/'), 'index.html')
        if not os.path.exists(f):
            bad.append((path, 'المسار مش موجود', f))
            continue
        if csv_only:
            continue
        s = open(f, encoding='utf-8').read()
        m = re.search(r'<title>([^<]*)</title>', s)
        got = m.group(1).strip() if m else ''
        if got != new:
            bad.append((path, 'العنوان على الصفحة مش زي الـCSV', got[:50]))
        hs = [norm_word(w) for h in h2_texts(f) for w in re.split(r'\s+', h)]
        hjoin = ' '.join(hs)
        plain = strip_tags(s)
        for cov, (members, need) in COVERAGE.items():
            if cov in new:
                found = [m for m in members if m in plain]
                if len(found) < need:
                    bad.append((path, 'تغطية من غير أعضاء: ' + cov, '%d من %d' % (len(found), need)))
                else:
                    rule[path] = 'تغطية: %s (%d)' % (cov, len(found))
        for w in words_after_dash(new):
            nw = norm_word(w)
            if not nw:
                continue
            if nw in hjoin:
                rule[path] = rule.get(path, '') or 'قسم موجود'
                continue
            if nw in LANG_AFTER_DASH:
                rule[path] = 'علامة لغة'
                continue
            if nw in CATEGORY and any(c in hjoin for c in CATEGORY[nw]):
                rule[path] = 'فئة: ' + nw
                continue
            bad.append((path, 'مفيش <h2> لكلمة بعد الشرطة', w))
    # 6) علامة اللغة للنسخ اللي ليها شريك
    paths = {r['path'].strip(): r['new_title'] for r in rows}
    for p, t in paths.items():
        if p.endswith('-english'):
            base = p[:-len('-english')] + '/'
            if base in paths:
                for q in (p, base):
                    if not any(mk in paths[q] for mk in LANG_MARKERS):
                        bad.append((q, 'علامة اللغة ناقصة (فيه نسخة بلغة تانية)', paths[q][:40]))
    # 9) التشابه داخل نفس الصف
    by_grade = {}
    for r in rows:
        parts = r['path'].strip('/').split('/')
        by_grade.setdefault(parts[1] if len(parts) > 1 else '', []).append((r['path'], r['new_title']))
    for grade, items in by_grade.items():
        for (p1, t1), (p2, t2) in combinations(items, 2):
            a, b = tokens(t1), tokens(t2)
            j = jaccard(a, b)
            if j >= 0.80 and not (a ^ b):
                bad.append((p1 + ' ↔ ' + p2, 'تشابه ≥ ٠٫٨٠ من غير كلمة تفرّق', round(j, 3)))
    import collections
    print('قواعد العدّ: ' + ', '.join('%s=%d' % (k, v) for k, v in collections.Counter(rule.values()).most_common()))
    if bad:
        print('GATE FAIL: %d' % len(bad), file=sys.stderr)
        for b in bad[:40]:
            print('  ', b, file=sys.stderr)
        return 1
    print('{"gate":"ok","rows":%d,"skipped":%d,"checked_tree":%s}' % (len(rows), skipped, not csv_only))
    return 0


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    sys.exit(main(args[0] if args else 'dist', args[1] if len(args) > 1 else '/downloads/title-rewrite-6f95903f.csv', '--csv-only' in sys.argv))
