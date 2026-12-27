#!/usr/bin/env python3
"""بوابة الادّعاء: الصفحة مبتقولش سنة أو دور الورقة نفسها مش بتقولهم.

تلات صفحات في يوم واحد (٢٧ ديسمبر ٢٠٢٦) كان عنوانها بيدّعي حاجة والورقة بتقول
حاجة تانية: ورقة بتقول «دور أول» والصفحة «دور تاني»، وورقة كيمياء دمج من غير سنة
والصفحة «٢٠١٧»، وورقة تاريخ ٢٠١٧ والصفحة «٢٠١٨-٢٠١٩» + «نموذج إجابة» والورقة
«نموذج امتحان تجريبي». الغلطة دي مش بتتكشف بالعين لأن الصفحة والجدول تحتها
ممكن يتفقوا والاتنين يغلطوا.

القاعدة: الورقة اللي عندنا نصها (data/paper-text) هي المرجع.
  ١. الصفحة بتقول سنة والورقة مابتقولش سنة  → فشل.
  ٢. الصفحة بتقول سنة والورقة بتقول سنة تانية → فشل.
  ٣. الصفحة بتقول دور والورقة بتقول دور تاني  → فشل.
الصفحة اللي مش عندنا نصها (سكان أو ملف مش عندنا) مش بتتحاكم هنا — مفيش دليل.

    python3 scripts/gate_paper_claims.py dist
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
CTRL = re.compile('[\u200e\u200f\u202a-\u202e\u2066-\u2069]')
YEAR = re.compile(r'(?<!\d)(19[5-9]\d|20[0-3]\d)(?!\d)')
RANGE = re.compile(r'(?<!\d)(\d{4})\s*[-/]\s*(\d{4})(?!\d)')
SIT = re.compile(r'دور\s*(الأول|الاول|أول|اول|الثاني|الثانى|ثان|ثاني|1|2)|الدور\s*(الأول|الاول|الثاني|الثانى)')
SIT_NORM = {'الأول': 'اول', 'الاول': 'اول', 'أول': 'اول', 'اول': 'اول',
            'الثاني': 'تاني', 'الثانى': 'تاني', 'ثان': 'تاني', 'ثاني': 'تاني',
            '1': 'اول', '2': 'تاني'}


def norm(t):
    return CTRL.sub('', t.translate(AR))


def unflip(tok):
    """pdftotext بيقلب أرقام بعض الملفات: 7102 = 2017، 8102 = 2018. الورقة بتطبع
    السنة، الأداة بس هي اللي بتقراها بالمقلوب — فالسنة موجودة ومش ادّعاء غلط."""
    r = tok[::-1]
    return r if YEAR.fullmatch(r) and r != tok else None


def year_tokens(t):
    out = set()
    for a, b in RANGE.findall(t):
        pa = a if YEAR.fullmatch(a) else unflip(a)
        pb = b if YEAR.fullmatch(b) else unflip(b)
        if pa and pb:
            out.add('%s-%s' % (pa, pb))
    for tok in re.findall(r'(?<!\d)\d{4}(?!\d)', t):
        if YEAR.fullmatch(tok):
            out.add(tok)
            continue
        f = unflip(tok)
        if f:
            out.add(f)
    return out


def sittings(t):
    out = set()
    for m in SIT.finditer(t):
        g = m.group(1) or m.group(2)
        if g:
            out.add(SIT_NORM.get(g, g))
    return out


def title_claim(t):
    """اللي الصفحة بتدّعيه: السنة (من العنوان + سطر العام الدراسي) والدور من العنوان."""
    title = re.search(r'<title>([^<]*)', t)
    title = norm(title.group(1)) if title else ''
    row = re.search(r'<tr><th>العام الدراسي</th><td>(.*?)</td></tr>', t, re.S)
    row_txt = norm(re.sub(r'<[^>]+>', '', row.group(1))) if row else ''
    return title, row_txt, year_tokens(title) | year_tokens(row_txt), sittings(title)


def main(root):
    base_p = os.path.join(ROOT, 'data', 'paper-claim-baseline.json')
    base = json.load(open(base_p, encoding='utf-8')) if os.path.exists(base_p) else {}
    known_noyear = set(base.get('no_year', []))
    known_contra = set(base.get('contradiction', []))
    # أرقام مقلوبة في الاستخراج (8102 = 2018) مش سنين — مش بتتحسب مخالفة ولا جديد
    noise = set(base.get('noise', []))
    # سنة جوّه نص الورقة (سؤال) مش على غلافها — مش ادّعاء عن الورقة
    body_year = set(base.get('body_year', []))
    # غلاف اتقري بالعين لأن الاستخراج مكسور (أرقام مش سنة أو خط متكسر)
    cover_verified = {x['slug'] for x in base.get('cover_verified', [])}
    checked = 0
    n_noise = 0
    n_body = 0
    n_cover = 0
    no_year, contra, sitting, internal, new = [], [], [], [], []
    for f in sorted(glob.glob(os.path.join(ROOT, 'data', 'paper-text', '*.json'))):
        d = json.load(open(f, encoding='utf-8'))
        if not d.get('text') or d.get('chars', 0) < 200:
            continue
        p = os.path.join(root, 'w', d['slug'], 'index.html')
        if not os.path.exists(p):
            continue
        checked += 1
        t = open(p, encoding='utf-8', errors='replace').read()
        title, row_txt, claim, page_sits = title_claim(t)
        ty, ry = year_tokens(title), year_tokens(row_txt)
        if ty and ry and not (ty & ry):
            internal.append((d['slug'], 'العنوان %s وسطر السنة %s' % (sorted(ty), sorted(ry))))
        if not claim:
            continue
        if d['slug'] in noise:
            n_noise += 1
            continue
        if d['slug'] in body_year:
            n_body += 1
            continue
        if d['slug'] in cover_verified:
            n_cover += 1
            continue
        txt = norm(d['text'])
        # الترويسة بس: سنوات جوّه نص الامتحان (١٩٩٥ في سؤال تاريخ) مش ادّعاء عن الورقة
        paper_years = year_tokens(txt[:700])
        paper_sits = sittings(norm(txt[:700]))
        all_years = year_tokens(txt)
        if paper_years and (claim & paper_years):
            pass                                   # الترويسة بتقول نفس السنة
        elif paper_years:
            (contra if d['slug'] in known_contra else new).append(
                (d['slug'], 'الصفحة بتقول %s والورقة بتقول %s' % (sorted(claim), sorted(paper_years)[:4])))
        elif claim & all_years:
            pass                                   # السنة مطبوعة في الورقة، بس مش في أول ٧٠٠ حرف
        else:
            (no_year if d['slug'] in known_noyear else new).append(
                (d['slug'], 'الصفحة بتقول %s والورقة مابتقولش سنة' % sorted(claim)))
        if page_sits and paper_sits and not (page_sits & paper_sits):
            sitting.append((d['slug'], 'الصفحة بتقول دور %s والورقة %s' % (sorted(page_sits), sorted(paper_sits))))
    bad = bool(new or sitting or internal)
    print('%s: صفحات عندنا نصها %d · ورقة من غير سنة (معروفة) %d · تعارض سنة (معروف) %d · ضجيج أرقام مقلوبة %d · سنة جوّه النص %d · غلاف مقروء بالعين %d · دور متعارض %d · تعارض داخلي %d · جديد %d'
          % ('FAIL' if bad else 'OK', checked, len(no_year), len(contra), n_noise, n_body, n_cover, len(sitting), len(internal), len(new)))
    for s_, m in (new + sitting + internal)[:10]:
        print('  -', s_, '::', m)
    if bad:
        print('FAIL: صفحة بتدّعي حاجة الورقة مش بتقولها — أو حاجة معروفة اتغيّرت')
        return 1
    print('OK: مفيش ادّعاء جديد برّه الأساس المقيس')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
