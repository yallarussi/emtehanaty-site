#!/usr/bin/env python3
"""«رياضيات (تفاضل) — باللغة الإنجليزية» مادتها التفاضل، مش اللغة الإنجليزية.

الباني القديم كان بياخد آخر كلمة في اسم المادة، فكل ورقة عنوانها «... باللغة
الإنجليزية» طلعت مادتها «اللغة الإنجليزية». المادة = اسم المادة من العنوان،
واللغة تبقى خاصية منفصلة في آخرها: «(إنجليزي)» أو «(فرنساوي)».

التشغيل:  python3 scripts/fix_subject_language.py [--dry]
"""
import os, re, sys

LANG = {
    'الانجليزية': 'إنجليزي', 'الإنجليزية': 'إنجليزي', 'انجليزي': 'إنجليزي',
    'الفرنسية': 'فرنساوي', 'الفرنساوى': 'فرنساوي', 'فرنساوي': 'فرنساوي',
}
SEP = '—–·|-'


def split_title(title):
    """يرجّع (اسم المادة، اللغة) من عنوان فيه «باللغة»، أو None."""
    m = re.search(r'باللغة\s+(\S+)', title)
    if not m:
        return None
    lang_word = m.group(1).strip(' .،,')
    lang = LANG.get(lang_word)
    if not lang:
        return None
    head = title[:m.start()]
    head = head.strip().strip(SEP).strip()
    head = re.sub(r'\s*[' + SEP + r']\s*$', '', head).strip()
    if not head:
        return None
    # «رياضية باحتة (الجبر والهندسة الفراغية)» → الاسم جوه القوسين
    p = re.search(r'\(([^()]+)\)\s*$', head)
    subject = p.group(1).strip() if p else head
    subject = re.sub(r'\s*[' + SEP + r']\s*$', '', subject).strip()
    if not subject:
        return None
    return subject, lang


def main(dry):
    changed, skipped = [], []
    for root, dirs, files in os.walk('w'):
        if 'index.html' not in files:
            continue
        p = os.path.join(root, 'index.html')
        s = open(p, encoding='utf-8').read()
        t = re.search(r'<title>(.*?)</title>', s, re.S)
        cell = re.search(r'(<th>المادة</th>\s*<td>)(.*?)(</td>)', s, re.S)
        if not t or not cell:
            continue
        got = split_title(t.group(1))
        if not got:
            continue
        subject, lang = got
        want = '%s (%s)' % (subject, lang)
        have = cell.group(2).strip()
        if have == want:
            continue
        if not have.startswith('اللغة'):
            skipped.append((p, have, want))
            continue
        s2 = s[:cell.start(2)] + want + s[cell.end(2):]
        if not dry:
            open(p, 'w', encoding='utf-8').write(s2)
        changed.append((p, have, want))
    print('pages fixed: %d%s' % (len(changed), ' (dry run)' if dry else ''))
    for p, a, b in changed[:12]:
        print('  %-28s %s -> %s' % (p.split('/')[1], a, b))
    if len(changed) > 12:
        print('  … %d more' % (len(changed) - 12))
    if skipped:
        print('skipped (subject did not look like a language): %d' % len(skipped))
        for p, a, b in skipped[:8]:
            print('  %-28s %s -> would be %s' % (p.split('/')[1], a, b))


if __name__ == '__main__':
    main('--dry' in sys.argv)
