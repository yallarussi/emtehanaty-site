#!/usr/bin/env python3
"""بوابة: تاريخ السطر الأول لازم يساوي أقدم تاريخ في جدول نفس الصفحة.

التاريخ بيتقرا من الـattribute مش من الجملة العربية:
    <p class="lead" data-lead-date="2027-01-03">…</p>
    <p class="lead" data-lead-date="2027-01-02" data-lead-most="2027-01-09">…</p>

ليه: بوابة بتقرا نثر عربي هتفشل يوم ما حد يغيّر كلمة، أو تعدّي صفحة غلط.
الـattribute بيقفل الباب ده. غياب data-lead-most معناه مفيش شق تاني.

الاستخدام:
    python3 gate_lead_line.py out/dates/gov/*/index.html
    python3 gate_lead_line.py --json out/dates/gov/*/index.html

الخروج: 0 سليم، 1 فيه فشل. صفحة من غير data-lead-date = فشل، مش تعدّي.
"""
import sys, re, json, argparse
from datetime import date

TYPES = ('أساسية', 'مستوى رفيع', 'المواد غير المضافة للمجموع', 'مكفوفين', 'صم',
         'الشهادة الإعدادية', 'نوع الامتحان مش مذكور في المصدر')
VARIANTS = ('ما تضافش', 'ما بتتضافش', 'ما تضاف', 'غير المضافة', 'خارج المجموع')
MONTHS = {m: i + 1 for i, m in enumerate(
    ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر'])}
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
DATE_RE = re.compile(r'(\d{1,2})\s+(' + '|'.join(MONTHS) + r')(?:\s+(\d{4}))?')
ISO_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')


def iso(s):
    s = (s or '').strip()
    return date(*map(int, s.split('-'))) if ISO_RE.match(s) else None


def strip(html):
    html = re.sub(r'<(script|style)\b.*?</\1>', ' ', html, flags=re.S | re.I)
    return re.sub(r'<[^>]+>', ' ', html)


def lead_attrs(html):
    m = re.search(r'<p[^>]*class="[^"]*\blead\b[^"]*"[^>]*>', html, flags=re.I)
    if not m:
        m = re.search(r'<[^>]*\bdata-lead-date="[^"]*"[^>]*>', html, flags=re.I)
    if not m:
        return None, None
    tag = m.group(0)
    d = re.search(r'data-lead-date="([^"]*)"', tag)
    mo = re.search(r'data-lead-most="([^"]*)"', tag)
    return (d.group(1) if d else None), (mo.group(1) if mo else None)


TYPE_WORDS = ('أساسية', 'مستوى رفيع', 'غير مضافة', 'غير المضافة', 'مكفوفين', 'صم', 'ضعاف السمع')
SPECIAL = ('مكفوفين', 'صم', 'ضعاف السمع', 'إعاقة', 'احتياجات', 'دمج')


def drop_special(html):
    """يشيل أقسام الفئات الخاصة (مكفوفين/صم/…): الـlead بيوصف الطالب العادي،
    وسطور الفئات ليها تواريخها الأقدم — فمش هي اللي تحدد «أول امتحان»."""
    def keep(m):
        return '' if any(w in m.group(1) for w in SPECIAL) else m.group(0)
    return re.sub(r'<section class="gsec">\s*<h2>(.*?)</h2>.*?</section>', keep, html, flags=re.S)


def table_first(html, year=2027):
    best = None
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', drop_special(html), flags=re.S | re.I):
        # أول ٣ خانات بس (الفئة · من · إلى). خانة المصدر فيها تاريخ النشر، ولو
        # اتقريت كتاريخ امتحان الصفحة كلها تبقى غلط.
        for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', tr, flags=re.S | re.I)[:3]:
            for d, mo, y in DATE_RE.findall(strip(c).translate(AR)):
                v = date(int(y) if y else year, MONTHS[mo], int(d))
                if best is None or v < best:
                    best = v
    return best


def check(path, year=2027):
    html = open(path, encoding='utf-8', errors='ignore').read()
    raw, raw_most = lead_attrs(html)
    if not raw:
        return {'file': path, 'ok': False, 'why': 'مفيش data-lead-date على السطر الأول'}
    ld = iso(raw)
    if ld is None:
        return {'file': path, 'ok': False, 'why': f'data-lead-date مش ISO: {raw!r}'}
    lm = None
    if raw_most:
        lm = iso(raw_most)
        if lm is None:
            return {'file': path, 'ok': False, 'why': f'data-lead-most مش ISO: {raw_most!r}'}
        if lm < ld:
            return {'file': path, 'ok': False, 'why': f'data-lead-most {lm} قبل data-lead-date {ld}'}
    # تاريخ بلا نوع ممنوع: القارئ لازم يعرف نوع أول امتحان. الأنواع خمسة، والنوع
    # بيتولّد من البيانات في lead.csv (scripts/normalize_lead_types.py).
    pm = re.search(r'<p[^>]*class="[^"]*\blead\b[^"]*"[^>]*>(.*?)</p>', html, re.S | re.I)
    lead_txt = re.sub(r'<[^>]+>', '', pm.group(1)) if pm else ''
    if not any(t in lead_txt for t in TYPES) and not any(v in lead_txt for v in VARIANTS):
        return {'file': path, 'ok': False, 'lead_date': str(ld),
                'why': 'الـlead فيه تاريخ من غير نوع (أساسية · مستوى رفيع · غير المضافة · مكفوفين · صم)'}
    tf = table_first(html, year)
    if tf is None:
        return {'file': path, 'ok': False, 'why': 'مفيش تواريخ في الجدول', 'lead_date': str(ld)}
    ok = ld == tf
    return {'file': path, 'ok': ok, 'lead_date': str(ld),
            'lead_most': str(lm) if lm else None, 'table_date': str(tf),
            'why': '' if ok else f'السطر بيقول {ld} والجدول بيقول {tf}'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--year', type=int, default=2027)
    a = ap.parse_args()
    res = [check(f, a.year) for f in a.files]
    bad = [r for r in res if not r['ok']]
    if a.json:
        print(json.dumps({'checked': len(res), 'failed': len(bad), 'results': res},
                         ensure_ascii=False, indent=1))
    else:
        for r in res:
            print(('✅ ' if r['ok'] else '❌ ') + r['file'] + (' — ' + r['why'] if r['why'] else ''))
        print(f"\nاتفحص {len(res)} · فشل {len(bad)}")
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
