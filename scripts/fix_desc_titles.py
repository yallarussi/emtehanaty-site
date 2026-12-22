#!/usr/bin/env python3
"""الوصف يتكتب جملة من حقول الصفحة، والعنوان يتنضّف من الأجزاء الفاضية والمكررة.

الوصف القديم كان: plain_title + grade_label + year + doc_type، وplain_title أصلاً
فيه المادة والقسم — فالقسم والصف بيتكرروا، ولو doc_type فيه «ورقة» قبل نوع هو
أصلاً «ورقة امتحان» بيطلع «ورقة ورقة امتحان». والوصف كان صف مفاتيح بـ«·» مش جملة.

    python3 scripts/fix_desc_titles.py [--dry] [--limit N]
"""
import html, os, re, sys

ROOT = '.'
MAX = 155


def field(s, name):
    m = re.search(r'<th>%s</th>\s*<td>(.*?)</td>' % name, s, re.S)
    return re.sub('<[^>]+>', '', m.group(1)).strip() if m else ''


def dedupe(parts):
    out = []
    for p in parts:
        p = p.strip()
        if not p or p in out:
            continue
        out.append(p)
    return out


def clean_title(t, s=None):
    """ينضّف العنوان من غير ما يغيّر شكله: يشيل الأجزاء الفاضية والمكررة
    والأجزاء اللي هي اسم ملف (فيها _). الفواصل الأصلية تفضل زي ما هي."""
    t = t.replace('| امتحاناتي', '').strip().rstrip('|').strip()
    t = re.sub(r'\s*\([^)]*_[^)]*\)', '', t)
    # جزء فيه _ = اسم ملف، مش عنوان
    t = re.sub(r'\s*[·—]\s*[^·—]*_[^·—]*(?=\s*[·—]|$)', '', t)
    # جزء فاضي
    t = re.sub(r'\s*[·—]\s*(?=[·—])', '', t)
    # جزء مكرر ورا بعضه
    for _ in range(3):
        t = re.sub(r'([^·—]{2,}?)\s*([·—])\s*\1(?=\s*[·—]|$)', r'\1', t)
    t = re.sub(r'\s+', ' ', t).strip().strip('·—').strip()
    if not t and s is not None:
        t = ' '.join(x for x in (field(s, 'نوع الملف'), field(s, 'المادة'), field(s, 'الصف')) if x)
    return (t + ' | امتحاناتي') if t else ''


def desc_of(s):
    kind = field(s, 'نوع الملف')
    subj = field(s, 'المادة')
    grade = field(s, 'الصف')
    year = field(s, 'العام الدراسي')
    if not (kind or subj):
        return ''
    head = ' '.join(x for x in (kind, subj) if x)
    tail = []
    if grade:
        tail.append('للصف %s' % grade if not grade.startswith('ال') or True else grade)
    line = head
    if grade:
        line += ' — %s' % grade
    if year:
        line += '، العام الدراسي %s' % year
    cand = [line + '. الملف الرسمي من وزارة التربية والتعليم مع رابط التحميل.',
            line + '. الملف الرسمي من وزارة التربية والتعليم.',
            line + '.']
    for c in cand:
        c = re.sub(r'\s+', ' ', c).strip()
        if len(c) <= MAX:
            return c
    c = cand[-1]
    cut = c[:MAX]
    cut = cut[:cut.rfind(' ')].rstrip('،,.:;') + '.'
    return cut


def main(argv):
    dry = '--dry' in argv
    limit = None
    for i, a in enumerate(argv):
        if a == '--limit':
            limit = int(argv[i + 1])
    n = 0
    for base in ('w', 'dist/w'):
        for d in sorted(os.listdir(base)):
            f = os.path.join(base, d, 'index.html')
            if not os.path.exists(f):
                continue
            s = open(f, encoding='utf-8').read()
            tm = re.search(r'<title>([^<]*)</title>', s)
            if not tm:
                continue
            new_t = clean_title(tm.group(1), s)
            new_d = desc_of(s)
            if not new_d:
                continue
            if dry and (limit is None or n < limit):
                print(d)
                print('  T:', tm.group(1)[:100])
                print('  T>', new_t[:100])
                print('  D>', new_d[:150])
            old_t = tm.group(1)
            s = re.sub(r'<title>.*?</title>', '<title>%s</title>' % html.escape(new_t), s, count=1, flags=re.S)
            for pat in (r'<meta property="og:title" content="[^"]*"', r'<meta name="twitter:title" content="[^"]*"'):
                s = re.sub(pat, lambda m: m.group(0).split('content=')[0] + 'content="%s"' % html.escape(new_t), s, count=1)
            for pat in (r'<meta name="description" content="[^"]*"', r'<meta property="og:description" content="[^"]*"', r'<meta name="twitter:description" content="[^"]*"'):
                s = re.sub(pat, lambda m: m.group(0).split('content=')[0] + 'content="%s"' % html.escape(new_d), s, count=1)
            if not dry:
                open(f, 'w', encoding='utf-8').write(s)
            n += 1
            if dry and limit is not None and n >= limit:
                return 0
    print('pages', n)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
