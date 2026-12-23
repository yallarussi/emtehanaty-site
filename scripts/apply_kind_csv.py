#!/usr/bin/env python3
"""يغيّر نوع الملف على صفحات من CSV مقروء من الورقة نفسها.

    python3 scripts/apply_kind_csv.py <csv> [--dry]

الأعمدة: slug, field_value (النوع القديم), new_type (الجديد). النوع بيتغيّر في خمس أماكن،
وواحد بس منهم لو فات بيبان للزائر أو لجوجل: خانة «نوع الملف»، وشيب النوع، وأول العنوان،
وأول الوصف، وأول og/twitter description. الاستبدال بيمسك أول الكلمة بس، مش أي ذكر ليها في
متن الصفحة.
"""
import csv
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNVERIFIED = os.path.join(ROOT, 'data', 'type-unverified.json')


def sub_prefix(s, old, new):
    """يبدّل النوع لو كان أول الكلمة في القيمة — بلا مساس بأي ذكر تاني."""
    n = 0
    def rep(m):
        nonlocal n
        n += 1
        return m.group(1) + new + m.group(3)
    pat = re.compile(r'(>|content=")(' + re.escape(old) + r')(\s|·|\.|"|<)')
    return pat.sub(rep, s), n


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    dry = '--dry' in argv
    rows = list(csv.DictReader(open(argv[1], encoding='utf-8-sig')))
    changed, problems = [], []
    for r in rows:
        slug = r['slug'].strip()
        old, new = r['field_value'].strip(), r['new_type'].strip()
        for root in ('w', 'dist/w'):
            p = os.path.join(ROOT, root, slug, 'index.html')
            if not os.path.exists(p):
                problems.append((slug, root + ' missing'))
                continue
            s = open(p, encoding='utf-8').read()
            o = s
            # 1) the cell
            s = re.sub(r'(<th>نوع الملف</th>\s*<td>)' + re.escape(old) + r'(</td>)',
                       lambda m: m.group(1) + new + m.group(2), s, count=1)
            # 2) the kind chip
            s = re.sub(r'(<li class="chip chip--plain">)' + re.escape(old) + r'(</li>)',
                       lambda m: m.group(1) + new + m.group(2), s, count=1)
            # 3) the title: النوع بيقعد في أول العنوان على بعض الصفحات وآخره على غيرها
            def fix_title(m):
                out = []
                for seg in m.group(1).split(' · '):
                    # النوع ممكن يبقى ملزوق بحاجة تانية جوّه نفس المقطع: «… | امتحاناتي»
                    # أو «ورقة امتحان — امتحانات دمج — الثالث الثانوي»
                    parts = re.split(r'( — | \| )', seg)
                    parts = [new if x.strip() == old else x for x in parts]
                    out.append(''.join(parts))
                return '<title>' + ' · '.join(out) + '</title>'
            s = re.sub(r'<title>(.*?)</title>', fix_title, s, count=1, flags=re.S)
            # 4-6) description, og/twitter description (النوع أول الوصف)
            s, _ = sub_prefix(s, old, new)
            if s == o:
                problems.append((slug, 'nothing changed in ' + root))
            else:
                changed.append((slug, root))
                if not dry:
                    open(p, 'w', encoding='utf-8').write(s)
    print('rows: %d | pages changed: %d | problems: %d'
          % (len(rows), len(changed), len(problems)))
    for p in problems[:10]:
        print('   ', p)
    if not dry and not problems:
        d = json.load(open(UNVERIFIED, encoding='utf-8'))
        done = {r['slug'].strip() for r in rows}
        before = len(d['files'])
        d['files'] = [f for f in d['files'] if f['slug'] not in done]
        d['generated_at'] = '2026-12-23'
        d['source'] = os.path.basename(argv[1])
        json.dump(d, open(UNVERIFIED, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('unverified: %d -> %d' % (before, len(d['files'])))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
