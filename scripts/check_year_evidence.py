#!/usr/bin/env python3
"""هل الورقة نفسها فيها السنة اللي الصفحة بتقولها؟

الصفحة بتقول «2016-2017» لأن حد كتبها كده، مش لأن الورقة قالتها. الصفحات
التلاتة اللي اتشالت النهاردة (0360, 0361, 0362) كلهم كانوا كده: الوصف أقوى
من الدليل.

الحكم على نص الورقة نفسها، مش على شكل الصفحة:

  ١. الأرقام بتتطبّع الأول — الترويسة بتكتب «٢٠١٧» والصفحة بتكتب 2017.
  ٢. المقارنة على مجموعة سنين، مش على نص واحد: «2016-2017» مقبولة لو الورقة
     فيها ٢٠١٦ أو ٢٠١٧، لأن الترويسة بتكتب العام الدراسي مقلوب ساعات.
  ٣. ملف طبقة نصه أقل من ٢٠٠ حرف = سكان، بيتخطى. OCR ناقص مش دليل.
  ٤. ترتيب الأرقام في طبقة النص مش مضمون: الـPDF بيرسم الأرقام من اليمين،
     فالاستخراج بيطلع 2017 كـ«1027». فالمقارنة على **مجموعة الأرقام** مش على
     ترتيبها — «1027» و«2017» نفس المجموعة.
  ٥. report-only: بيطبع القايمة وبس، ومش بيوقف حاجة. لما القايمة تثبت إنها
     كلها صفحات مكسورة، يتحوّل لبوابة.

    python3 scripts/check_year_evidence.py <site-dir> [--limit N]
"""
import glob, os, re, subprocess, sys

MIN_TEXT = 200
AR = '٠١٢٣٤٥٦٧٨٩'


def norm_digits(s):
    return s.translate({ord(a): ord(str(i)) for i, a in enumerate(AR)})


def page_facts(s):
    f = {}
    for k, v in re.findall(r'<tr><th>(.*?)</th><td>(.*?)</td></tr>', s, re.S):
        f[k.strip()] = re.sub(r'<[^>]+>', '', v).strip()
    return f


def pdf_text(path):
    try:
        r = subprocess.run(['pdftotext', '-f', '1', '-l', '1', path, '-'],
                           capture_output=True, text=True, timeout=60)
        return norm_digits(r.stdout or '')
    except Exception:
        return ''


def main(root, limit):
    rows = []
    checked = skipped_scan = no_file = 0
    for p in sorted(glob.glob(os.path.join(root, 'w', '*', 'index.html'))):
        pid = p.split(os.sep)[-2]
        s = open(p, encoding='utf-8').read()
        f = page_facts(s)
        kind = f.get('نوع الملف') or ''
        if 'امتحان' not in kind:
            continue
        # النموذج الاسترشادي مش بيوعد بسنة: الورقة نفسها ممكن تكون من غير سنة وده طبيعي.
        if 'استرشاد' in kind:
            continue
        year = norm_digits(f.get('العام الدراسي') or '')
        if not year:
            continue
        local = os.path.join(root, 'files', 'moe', pid + '.pdf')
        if not os.path.exists(local):
            no_file += 1
            continue
        text = pdf_text(local)
        if len(text.strip()) < MIN_TEXT:
            skipped_scan += 1
            continue
        checked += 1
        years = set(re.findall(r'(20\d{2})', year))
        if not years:
            continue
        seen = {''.join(sorted(x)) for x in re.findall(r'(?<!\d)(\d{4})(?!\d)', text)}
        if not any(''.join(sorted(y)) in seen for y in years):
            hint = 'الملف بيقول «استرشادي» — النوع على الصفحة غلط' if 'استرشاد' in text else ''
            rows.append((pid, year, f.get('المادة', ''), f.get('اسم الملف', ''), hint))
    print('%d pages with a hosted exam PDF and a text layer checked · %d skipped as scans · %d without a hosted file'
          % (checked, skipped_scan, no_file))
    print('%d pages claim a year their own file does not show:' % len(rows))
    for pid, year, subj, fname, hint in rows[:limit]:
        print('  %-22s %-12s %-28s %-38s %s' % (pid, year, subj[:26], fname[:38], hint))
    return rows


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    lim = 200
    for a in sys.argv[1:]:
        if a.startswith('--limit'):
            lim = int(a.split('=')[1]) if '=' in a else lim
    rows = main(args[0] if args else '.', lim)
    sys.exit(0)   # report-only: never fails a deploy
