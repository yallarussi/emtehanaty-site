#!/usr/bin/env python3
"""يطبّق باتش عنوانات من CSV: page,field,old_value,new_value.

    python3 scripts/apply_title_patch.py <patch.csv> [--dry]

الحقل «العنوان» بيغيّر <title> و<h1> مع بعض. الباتش لازم يبقى نهائي — كل
تشغيل بيغيّر عناوين لايف، وتعديل عنوانين مرة واحدة أرخص من تلات مرات.
"""
import csv, html, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(csv_path, dry):
    rows = list(csv.DictReader(open(csv_path, encoding='utf-8-sig')))
    ok, skip = [], []
    for r in rows:
        p = os.path.join(ROOT, r['page'].strip('/'), 'index.html')
        if not os.path.exists(p):
            skip.append((r['page'], 'no page'))
            continue
        s = open(p, encoding='utf-8').read()
        if r['field'] != 'العنوان':
            skip.append((r['page'], 'field %s' % r['field']))
            continue
        t = re.search(r'<title>(.*?)</title>', s, re.S)
        have = html.unescape(t.group(1)).strip() if t else ''
        if have != r['old_value'].strip():
            skip.append((r['page'], 'title moved: %r' % have[:40]))
            continue
        new = r['new_value'].strip()
        s = re.sub(r'<title>.*?</title>', '<title>%s</title>' % html.escape(new, quote=False), s, count=1, flags=re.S)
        h1 = re.sub(r'\s*\|\s*امتحاناتي\s*$', '', new).strip()
        m = re.search(r'(<h1[^>]*>)(.*?)(</h1>)', s, re.S)
        if m:
            s = s[:m.start(2)] + html.escape(h1, quote=False) + s[m.end(2):]
        if not dry:
            open(p, 'w', encoding='utf-8').write(s)
        ok.append(r['page'])
    print('patch rows: %d | applied: %d%s | skipped: %d'
          % (len(rows), len(ok), ' (dry run)' if dry else '', len(skip)))
    for x in skip[:10]:
        print('  !', x)


if __name__ == '__main__':
    main(sys.argv[1], '--dry' in sys.argv)
