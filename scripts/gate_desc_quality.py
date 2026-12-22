#!/usr/bin/env python3
"""الوصف جملة نظيفة، والعنوان من غير أجزاء فاضية أو مكررة أو أسماء ملفات.

الأشكال اللي شفناها على اللايف: «ورقة ورقة امتحان»، قسم مكرر مرتين، «· ·»،
و«تاريخ_كفيف» في العنوان. الوصف مش مكان لصف مفاتيح.

    python3 scripts/gate_desc_quality.py <site-dir> [--report-only]
"""
import html, os, re, sys

MAX = 160


KIND_WORDS = ['ورقة استرشادية', 'ورقة امتحان', 'نموذج استرشادي (غير رسمي)', 'نموذج استرشادي',
              'نموذج امتحان', 'نموذج إجابة', 'نموذج اختبار', 'امتحان تجريبي', 'مواصفات الورقة',
              'كتاب الطالب', 'امتحان']


def check_title_kind(title, kind, subj):
    bad = []
    segs = [x.strip() for x in re.split(r'\s*[·—]\s*', title) if x.strip()]
    if kind:
        other = [x for x in segs if x in KIND_WORDS and x != kind]
        if other:
            bad.append('title: نوع مخالف (%s)' % other[0])
        if kind in KIND_WORDS and not any(kind in x for x in segs):
            bad.append('title: مش بيقول النوع')
    if subj:
        core = re.sub(r'\(.*?\)', '', subj).strip().split(' ')[0]
        if core and core not in title:
            bad.append('title: مش بيقول المادة (%s)' % core)
    return bad


def check(title, desc):
    bad = []
    for label, text in (('title', title), ('desc', desc)):
        if not text:
            continue
        if '_' in text:
            bad.append('%s: شرطة سفلية' % label)
        if '· ·' in text or '— —' in text:
            bad.append('%s: جزء فاضي' % label)
        if re.search(r'(?<![\w])(\S+)\s+\1(?![\w])', text):
            bad.append('%s: كلمة مكررة' % label)
        segs = [x.strip() for x in re.split(r'\s*[·—]\s*', text) if x.strip()]
        if len(segs) != len(set(segs)):
            bad.append('%s: جزء مكرر' % label)
    if len(desc) > MAX:
        bad.append('desc: أطول من %d (%d)' % (MAX, len(desc)))
    return bad


def main(argv):
    root = argv[0] if argv and not argv[0].startswith('--') else '.'
    report_only = '--report-only' in argv
    bad = []
    n = 0
    for dp, dn, fn in os.walk(root):
        if 'index.html' not in fn or not (dp.startswith(os.path.join(root, 'w')) or '/w/' in dp):
            continue
        s = open(os.path.join(dp, 'index.html'), encoding='utf-8', errors='replace').read()
        tm = re.search(r'<title>([^<]*)</title>', s)
        dm = re.search(r'<meta name="description" content="([^"]*)"', s)
        if not tm:
            continue
        n += 1
        b = check(html.unescape(tm.group(1)), html.unescape(dm.group(1)) if dm else '')
        km = re.search(r'<th>نوع الملف</th>\s*<td>(.*?)</td>', s, re.S)
        sm = re.search(r'<th>المادة</th>\s*<td>(.*?)</td>', s, re.S)
        b += check_title_kind(html.unescape(tm.group(1)),
                              re.sub('<[^>]+>', '', km.group(1)).strip() if km else '',
                              re.sub('<[^>]+>', '', sm.group(1)).strip() if sm else '')
        if b:
            bad.append((os.path.relpath(dp, root), b))
    print('%s: %d صفحة، %d فيها عيب' % ('REPORT' if report_only else 'CHECK', n, len(bad)))
    for p, b in bad[:10]:
        print('  %-42s %s' % (p, ', '.join(b)))
    if bad and not report_only:
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
