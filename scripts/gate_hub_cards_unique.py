#!/usr/bin/env python3
"""مفيش كارتين على نفس صفحة الهب بنفس النص.

قرار المالك ٢٦ ديسمبر: الكارت بياخد اللي بيفرّقه عن الكروت التانية على نفس الصفحة،
ولازم يبقى فريد جوه صفحته. كارتين بنفس النص = القارئ مش عارف يختار.

    python3 scripts/gate_hub_cards_unique.py <site-dir>
"""
import collections, glob, html, os, re, sys

CARD = re.compile(r'<a class="file-t" href="/w/([^/]+)/">(.*?)</a>', re.S)


def main(root):
    rc, line = gov_rows(root)
    if rc:
        print(line)
        return 1
    bad = 0
    groups = 0
    pages = 0
    for p in sorted(set(glob.glob(os.path.join(root, 'g', '**', 'index.html'), recursive=True) +
                        glob.glob(os.path.join(root, 'assessments', '**', 'index.html'), recursive=True) +
                        glob.glob(os.path.join(root, 'special-needs', '**', 'index.html'), recursive=True) +
                        glob.glob(os.path.join(root, 'bac', '**', 'index.html'), recursive=True))):
        s = open(p, encoding='utf-8', errors='replace').read()
        cards = CARD.findall(s)
        if not cards:
            continue
        pages += 1
        c = collections.Counter(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', t))).strip()
                                for _, t in cards)
        d = {k: v for k, v in c.items() if v > 1}
        if d:
            groups += len(d)
            bad += sum(d.values())
            if groups <= 5:
                print('  %d× «%s» — %s' % (list(d.values())[0], list(d)[0][:60], os.path.relpath(p, root)))
    if groups:
        print('FAIL gate_hub_cards_unique: %d مجموعة مكررة · %d كارت · في %d صفحة هب' % (groups, bad, pages))
        return 1
    print('OK: %d صفحة هب — مفيش كارتين بنفس النص على نفس الصفحة' % pages)
    return 0



def gov_rows(root):
    """كارت «صف عندنا» = صفوف بيانات صفحة المحافظة، مش صفوف عناوينها (٣٠ ديسمبر ٢٠٢٦).

    مكتب يناير كان بيعدّ صف العنوان كأنه امتحان: ٥٨١ صف في الكروت و٤٨٣ الحقيقة.
    الفحص هنا بيشغّل العدّاد نفسه على نفس الشجرة اللي بتتنشر.
    """
    import subprocess, sys as _s
    here = os.path.dirname(os.path.abspath(__file__))
    r = subprocess.run([_s.executable, os.path.join(here, 'count_gov_rows.py'), '--check', '--root', root],
                       capture_output=True, text=True)
    return r.returncode, r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ''


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
