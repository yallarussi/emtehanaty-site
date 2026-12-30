#!/usr/bin/env python3
"""عدّاد «صف عندنا» — صفوف بيانات صفحات المحافظات، من غير صفوف العناوين.

٣٠ ديسمبر ٢٠٢٦: كروت /dates/ كانت بتقول ٥٨١ صف، والحقيقة ٤٨٣. الفرق ٩٨ صف عنوان
(`الفئة | من | إلى | المصدر` و`اليوم والتاريخ | المادة | الزمن | الوقت | المصدر`)
كانت بتتعدّ صفوف امتحانات. الرقم ده بيتحسب هنا مرة واحدة، والكروت بتتكتب منه.

    python3 scripts/count_gov_rows.py                 # يطبع الجدول
    python3 scripts/count_gov_rows.py --write         # يكتب الأرقام في dates/index.html
    python3 scripts/count_gov_rows.py --check         # يفشل لو الكروت مش مطابقة

المصدر: صفحات المحافظات المنشورة نفسها (`dates/gov/<slug>/index.html`)، مش أي ملف بيانات.
"""
import glob, json, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUB = 'dates/index.html'
AR = '٠١٢٣٤٥٦٧٨٩'
HDR = {'الفئة', 'من', 'إلى', 'المصدر', 'اليوم والتاريخ', 'المادة', 'الزمن', 'الوقت'}


def ar(n):
    return ''.join(AR[int(c)] if c.isdigit() else c for c in str(n))


def counts(root=ROOT):
    out = {}
    for p in sorted(glob.glob(os.path.join(root, 'dates', 'gov', '*', 'index.html'))):
        slug = os.path.basename(os.path.dirname(p))
        s = open(p, encoding='utf-8', errors='replace').read()
        data = head = 0
        for t in re.findall(r'<table.*?</table>', s, re.S):
            for r in re.findall(r'<tr[^>]*>(.*?)</tr>', t, re.S):
                cells = [re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', c)).strip()
                         for c in re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)]
                if not cells:
                    continue
                if all(c in HDR for c in cells):
                    head += 1
                else:
                    data += 1
        out[slug] = {'data': data, 'header': head, 'source': os.path.relpath(p, root)}
    return out


def card_numbers(hub_text):
    """(slug, الرقم الحالي) لكل كارت في /dates/."""
    found = {}
    for m in re.finditer(r'<div class="d-card">.*?</div>', hub_text, re.S):
        blk = m.group(0)
        k = re.search(r'/dates/gov/([a-z]+)/', blk)
        n = re.search(r'·\s*([٠-٩]+)\s*صف عندنا', blk)
        if k and n:
            found[k.group(1)] = (int(''.join(str(AR.index(c)) for c in n.group(1))), n.group(0))
    return found


def main(argv):
    root = ROOT
    if '--root' in argv:
        root = os.path.abspath(argv[argv.index('--root') + 1])
    c = counts(root)
    total_data = sum(v['data'] for v in c.values())
    total_head = sum(v['header'] for v in c.values())
    print('%-14s %8s %8s  %s' % ('المحافظة', 'بيانات', 'عناوين', 'المصدر'))
    for slug, v in c.items():
        print('%-14s %8s %8s  %s' % (slug, ar(v['data']), ar(v['header']), v['source']))
    print('%-14s %8s %8s' % ('المجموع', ar(total_data), ar(total_head)))
    print('اتحسب في %s من %d صفحة محافظة' % (time.strftime('%Y-%m-%dT%H:%M:%S%z'), len(c)))
    hub = open(os.path.join(root, HUB), encoding='utf-8').read()
    cur = card_numbers(hub)
    if '--check' in argv:
        # المحافظات اللي ملهاش كارت (٢٧ محافظة، ٩ كروت) مش مخالفة — بنقارن اللي ليه كارت بس.
        bad = [(s, v['data'], cur[s][0]) for s, v in c.items()
               if s in cur and cur[s][0] != v['data']]
        if bad:
            print('FAIL: %d كارت رقمه مش من الصفحة' % len(bad))
            for s, want, got in bad[:10]:
                print('   %s — الصفحة %s والكارت %s' % (s, ar(want), ar(got) if got is not None else '—'))
            return 1
        print('OK: %d كارت «صف عندنا» مطابق لصفحة محافظته' % len([s for s in c if s in cur]))
        return 0
    if '--write' in argv:
        new = hub
        changed = 0
        for slug, v in c.items():
            if slug not in cur or cur[slug][0] == v['data']:
                continue
            old = cur[slug][1]
            new = new.replace(old, '· %s صف عندنا' % ar(v['data']), 1)
            changed += 1
        if changed:
            open(os.path.join(root, HUB), 'w', encoding='utf-8').write(new)
        print('اتكتب: %d كارت' % changed)
        return 0
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
