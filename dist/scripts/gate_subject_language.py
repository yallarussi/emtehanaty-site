#!/usr/bin/env python3
"""صفحة عنوانها «X باللغة Y» مادتها لازم تبدأ بـX، مش تبقى «اللغة Y».

الباني القديم كان بياخد آخر كلمة في اسم المادة، فورقة التفاضل بالإنجليزي طلعت
مادتها «اللغة الإنجليزية». القاعدة: المادة من العنوان، واللغة خاصية في آخرها.

    python3 scripts/gate_subject_language.py <site-dir>
"""
import os, re, sys

LANGWORDS = ('الإنجليزية', 'الانجليزية', 'الفرنسية', 'الألمانية', 'الإيطالية',
             'الإسبانية', 'الاسبانية', 'الصينية', 'اليابانية', 'العربية')


def main(root):
    bad = []
    for d in sorted(os.listdir(os.path.join(root, 'w'))):
        p = os.path.join(root, 'w', d, 'index.html')
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf-8').read()
        t = re.search(r'<title>(.*?)</title>', s, re.S)
        cell = re.search(r'<th>المادة</th>\s*<td>(.*?)</td>', s, re.S)
        if not t or not cell:
            continue
        title, subj = t.group(1), cell.group(1).strip()
        m = re.search(r'باللغة\s+(\S+)', title)
        if not m:
            continue
        lang = m.group(1).strip(' .،,')
        if not any(lang.startswith(w) for w in LANGWORDS):
            continue
        head = title[:m.start()].strip().strip('—–-·| ').strip()
        if subj.startswith('اللغة') and not head.startswith(subj):
            bad.append((d, subj, title[:50]))
    if bad:
        print('FAIL: %d pages carry the language where the subject should be' % len(bad))
        for d, s, t in bad[:10]:
            print('  /w/%s/  "%s"  title "%s"' % (d, s, t))
        return 1
    print('OK: every "X باللغة Y" page carries a subject, not the language')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '.'))
