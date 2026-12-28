#!/usr/bin/env python3
"""fix_paper_file_urls — contentUrl يطابق الملف اللي الصفحة بتعرضه فعلاً.

العيب: ٩٣٨ صفحة الإطار فيها الورقة الصح، و`contentUrl` (وفي كتير منهم لينك «افتح الملف
مباشرة» جوه سكربت) فيه ملف تاني — `Islamic_Education_Prep1_T1.pdf` على ٩٣٩ صفحة.

المصدر الوحيد للحقيقة هو الإطار: ده اللي الطالب بيشوفه. بنستبدل كل ظهور للملف الغلط
بالملف الصح في نفس الصفحة، ومفيش تخمين.

    python3 scripts/fix_paper_file_urls.py --dry
    python3 scripts/fix_paper_file_urls.py --write
"""
import glob, os, re, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def shown_file(html):
    i = re.search(r'<iframe[^>]*src="([^"]+)"', html)
    if not i:
        return None
    src = i.group(1)
    if "' + url + '" in src or '${' in src:
        return None
    m = re.search(r'[?&]url=([^&]+)', src)
    return urllib.parse.unquote(m.group(1)).strip() if m else src.strip()


def main(argv):
    write = '--write' in argv
    fixed, skipped, multi = [], 0, []
    for f in sorted(glob.glob(os.path.join(ROOT, 'w', '*', 'index.html'))):
        pid = os.path.basename(os.path.dirname(f))
        html = open(f, encoding='utf-8', errors='replace').read()
        shown = shown_file(html)
        c = re.search(r'contentUrl": "([^"]+)"', html)
        if not shown or not c:
            skipped += 1
            continue
        said = c.group(1).strip()
        if said == shown:
            continue
        n = html.count(said)
        new = html.replace(said, shown)
        # بعد الاستبدال: لازم يفضل ملف واحد بس مذكور
        rest = set()
        for h in re.findall(r'(https?://[^"\'\\s]+\.(?:pdf|rar|zip|docx?))', new, re.I):
            m = re.search(r'[?&]url=([^&]+)', h)
            rest.add(urllib.parse.unquote(m.group(1)).strip() if m else h)
        if len(rest) > 1:
            multi.append((pid, len(rest)))
        fixed.append((pid, said.split('/')[-1], shown.split('/')[-1], n))
        if write:
            open(f, 'w', encoding='utf-8').write(new)
    for pid, a, b, n in fixed[:15]:
        print('  %s — %s → %s (%d موضع)' % (pid, a, b, n))
    print('%s: %d صفحة اتصلحت · %d صفحة فيها أكتر من ملف بعد الاستبدال · %d صفحة متخطاة'
          % ('اتكتب' if write else 'عرض', len(fixed), len(multi), skipped))
    for pid, n in multi[:8]:
        print('  لسه فيها %d ملفات: %s' % (n, pid))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
