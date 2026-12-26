#!/usr/bin/env python3
"""يطبّق حزمة دفعة على الشجرة: العنوان، والـh1، والمادة، ونوع الملف، وسطر المصدر.

    python3 scripts/apply_batch.py <package-dir> [--dry]

الحزمة هي اللي بتحدد القيم (المكتب قراها)، والسكربت مبيشتقش حاجة من العنوان —
العنوان محمّل بنوع الملف والأسبوع والمادة واللغة، وأي اشتقاق منه بيكسر.
"""
import json, os, re, sys, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERIFIED = os.path.join(ROOT, 'data', 'doctype-verified.json')


def cell(s, label):
    return re.search(r'(<th>' + label + r'</th>\s*<td>)(.*?)(</td>)', s, re.S)


def main(pkg, dry):
    P = json.load(open(os.path.join(pkg, 'pages.json'), encoding='utf-8'))
    ver = json.load(open(VERIFIED, encoding='utf-8'))
    changed, problems = [], []
    for r in P:
        p = os.path.join(ROOT, r['p'].strip('/'), 'index.html')
        if not os.path.exists(p):
            problems.append((r['p'], 'missing page'))
            continue
        s = open(p, encoding='utf-8').read()
        o = s
        title = r['new'].strip()
        h1 = re.sub(r'\s*\|\s*امتحاناتي\s*$', '', title).strip()
        s = re.sub(r'<title>.*?</title>', '<title>%s</title>' % html.escape(title, quote=False), s, count=1, flags=re.S)
        m = re.search(r'(<h1[^>]*>)(.*?)(</h1>)', s, re.S)
        if m:
            s = s[:m.start(2)] + html.escape(h1, quote=False) + s[m.end(2):]
        c = cell(s, 'المادة')
        subj = (r.get('subject') or '').strip()
        if c and subj:
            # مادة فاضية = سطر مش موجود في الحزمة → الخانة بتتساب زي ما هي.
            # لو كتبنا '' هنا، الصفحة بتطلع بخانة مادة فاضية.
            s = s[:c.start(2)] + html.escape(subj, quote=False) + s[c.end(2):]
        c = cell(s, 'نوع الملف')
        if c:
            s = s[:c.start(2)] + html.escape(r['doc_type'], quote=False) + s[c.end(2):]
        s = re.sub(r'<li class="chip chip--plain">[^<]*</li>',
                   '<li class="chip chip--plain">%s</li>' % html.escape(r['doc_type'], quote=False), s, count=1)
        line = (r.get('source_line') or '').strip()
        if line:
            note = '<p class="source-note">%s</p>' % html.escape(line, quote=False)
            if 'class="source-note"' in s:
                s = re.sub(r'<p class="source-note">.*?</p>', note, s, count=1, flags=re.S)
            else:
                s = re.sub(r'(<h1[^>]*>.*?</h1>\n)', lambda m: m.group(1) + note + '\n', s, count=1, flags=re.S)
        if s != o:
            if not dry:
                open(p, 'w', encoding='utf-8').write(s)
            changed.append(r['p'])
        if r.get('doc_type'):
            ver[r['p'].rstrip('/')] = r['doc_type']
    if not dry:
        json.dump(ver, open(VERIFIED, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
    print('package: %s | pages: %d | changed: %d | problems: %d | verified map: %d'
          % (os.path.basename(pkg), len(P), len(changed), len(problems), len(ver)))
    for x in problems[:5]:
        print('  !', x)


if __name__ == '__main__':
    main(sys.argv[1], '--dry' in sys.argv)
