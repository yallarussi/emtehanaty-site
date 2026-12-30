from urllib.parse import quote
#!/usr/bin/env python3
"""يبني sitemap.xml من الشجرة نفسها.

السيتماب كان بيتعدّل بكوميتات يدوية، فأي صفحة تتضاف بعد آخر تعديل كانت تغيب —
وبعدها تغيب من فهرس البحث كمان، لأن الفهرس بيتبني من السيتماب. النتيجة: صفحة
شغالة مالهاش طريق لا للزائر ولا لجوجل.

القواعد:
  - كل صفحة على الديسك (index.html) ومالهاش `noindex` بتدخل السيتماب.
  - أي صفحة `noindex` بتخرج منه.
  - `lastmod` بيتاخد من الأحدث بين التاريخ اللي كان مكتوب للرابط قبل كده وتاريخ
    آخر كوميت للملف. مفيش تاريخ حقيقي = مفيش `lastmod` خالص (قيمة كدابة أسوأ من غيابها).

الاستخدام: python3 scripts/build_sitemap.py dist [--dry]
"""
import json, os, re, subprocess, sys

def enc(path):
    """الروابط العربية في السايتماب لازم تبقى مُرمّزة: ٤٥٨ رابط من ٣٢٤٥ كانوا بيوصلوا
    ٤٠٠ عند أي زاحف صارم أو لينك بيتنسخ من السايتماب (قرار المكتب ٢٨ ديسمبر ٢٠٢٦)."""
    return quote(path, safe="/-._~!$&'()*+,;=:@%?")


BASE = 'https://emtehanaty.com'
HOSTED = {}
try:
    import json as _json
    HOSTED = _json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                          'data', 'hosted-flags.json'), encoding='utf-8')).get('pages', {})
except OSError:
    HOSTED = {}
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = HERE


def redirect_sources():
    """المسارات اللي _redirects بيحوّلها: مكانها مش في الـsitemap.

    رابط بيعمل تحويل مش صفحة — جوجل بتمشي السلسلة، ولو آخرها ٤٠٤ الرابط بيبقى أسوأ من
    رابط ميّت عادي. والـsitemap بيقول «دي صفحات الموقع»، فاللي بيحوّل مش منها.
    """
    src = set()
    for f in ('_redirects', 'dist/_redirects'):
        try:
            for line in open(f, encoding='utf-8'):
                line = line.split('#')[0].strip()
                if not line or line.startswith('!'):
                    continue
                parts = line.split()
                if len(parts) >= 3 and parts[2] in ('301', '302', '303', '307', '308'):
                    src.add(parts[0] if parts[0].endswith('/') else parts[0] + '/')
            break
        except OSError:
            continue
    return src


def excluded_prefixes():
    """مسارات بتفضل على الموقع وبتخرج من الـsitemap — كل سطر ليه سبب مكتوب."""
    out = []
    try:
        for line in open(os.path.join(HERE, 'data', 'sitemap-exclude.txt'), encoding='utf-8'):
            line = line.split('#')[0].split('\t')[0].strip()
            if line:
                out.append(line)
    except OSError:
        pass
    return out


def pages(root, empty=None):
    out = []
    redirected = redirect_sources()
    skip = excluded_prefixes()
    for dp, dn, fn in os.walk(root):
        if 'index.html' not in fn:
            continue
        rel = os.path.relpath(dp, root)
        path = '/' if rel == '.' else '/' + rel.replace(os.sep, '/') + '/'
        html = open(os.path.join(dp, 'index.html'), encoding='utf-8', errors='replace').read()
        if path in redirected:
            continue          # رابط بيعمل تحويل، مش صفحة
        if any(path.startswith(x) for x in skip):
            continue          # صفحة شغالة بس مش بنطلب فهرستها (data/sitemap-exclude.txt)
        m = re.search(r'<meta\s+name="robots"\s+content="([^"]*)"', html)
        robots = (m.group(1) if m else '').lower()
        # القرار من الداتا مش من نص البانل. نص معروض للزائر بيتغيّر لغويًا في أي وقت، ومولّد
        # بياخد قراره منه بيبقى مربوط بصياغة. الحقول: hosted (فيه نسخة عندنا) و file_exists
        # (الملف موجود عند المصدر). الصفحة تخرج بس لو الاتنين لأ — يعني الملف مش موجود أصلًا.
        fl = HOSTED.get(path)
        if fl and not fl.get('hosted', True) and not fl.get('file_exists', True):
            empty.append(path)
            continue
        out.append((path, 'noindex' not in robots, os.path.join(dp, 'index.html')))
    return sorted(out)


def old_lastmod(path):
    try:
        sm = open(path, encoding='utf-8').read()
    except OSError:
        return {}
    out = {}
    for m in re.finditer(r'<url><loc>([^<]+)</loc>(?:<lastmod>([^<]*)</lastmod>)?', sm):
        out[m.group(1).replace(BASE, '')] = m.group(2) or ''
    return out


def _newer(a, b):
    """a أحدث من b؟ المقارنة بالوقت الفعلي مش بالنص، عشان فروق التوقيت."""
    from datetime import datetime
    try:
        return datetime.fromisoformat(a) > datetime.fromisoformat(b)
    except Exception:
        return a > b


DATES = None


def page_dates():
    """خريطة المسار → آخر كوميت لمس الملف، من data/page-dates.json.

    قبل كده كل ملف كان بيتعمله `git log` لوحده، وفي CI (checkout ضحل) كل ملف بيرجع
    كوميت واحد = وقت البناء، فـ٣٢٤٦ رابط طلعوا بنفس الـlastmod. دلوقتي: تاريخ حقيقي
    من الخريطة، ومفيش تاريخ = مفيش lastmod. ومفيش «نكمّل على اللي في السيتماب القديم»
    — القيم القديمة كانت كلها وقت البناء، فتمريرها كان بيثبّت الكدب للأبد.
    """
    global DATES
    if DATES is None:
        f = os.path.join(ROOT, 'data/page-dates.json')
        if not os.path.isfile(f):
            # مفيش خريطة = مفيش lastmod لأي صفحة، وده بيبان كإنه «مفيش تغيير».
            # الفشل هنا أوضح من سيتماب ساكت من غير تواريخ.
            raise SystemExit('FAIL: data/page-dates.json مش موجود — شغّل scripts/build_page_dates.py')
        DATES = json.load(open(f, encoding='utf-8'))['paths']
    return DATES


def git_date(rel):
    d = page_dates().get(rel.replace(os.sep, '/'))
    return d['last'] if d else ''


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
    if os.path.isdir(os.path.join(root, 'dist')) or os.path.isdir(os.path.join(root, 'scripts')):
        # تشغيل المولّد على جذر الريبو بيضم dist/ جواه: طلع ٦٤٩٢ رابط فيهم /dist/about/.
        # المولّد بيقرا الشجرة اللي هتتنشر بس.
        raise SystemExit('FAIL: %s جذر ريبو مش مجلد نشر — شغّله على dist' % root)
    dry = '--dry' in sys.argv
    prev = old_lastmod(os.path.join(root, 'sitemap.xml'))
    rows, added, dropped, dated = [], [], [], 0
    empty = []
    for path, indexable, disk in pages(root, empty):
        if not indexable:
            if path in prev:
                dropped.append(path)
            continue
        lm = git_date(os.path.join(root, disk).replace(root + os.sep, ''))
        if lm:
            dated += 1
        rows.append((path, lm))
        if path not in prev:
            added.append(path)
    body = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for path, lm in rows:
        if lm:
            body.append('  <url><loc>%s%s</loc><lastmod>%s</lastmod></url>' % (BASE, enc(path), lm))
        else:
            body.append('  <url><loc>%s%s</loc></url>' % (BASE, enc(path)))
    body.append('</urlset>')
    xml = '\n'.join(body) + '\n'
    print('صفحات في السيتماب: %d | اتضاف: %d | اتشال (noindex): %d | عندها lastmod: %d | مش متاح فمش في السيتماب: %d'
          % (len(rows), len(added), len(dropped), dated, len(empty)))
    if added:
        print('  اتضاف:', ', '.join(added[:10]), '...' if len(added) > 10 else '')
    if dropped:
        print('  اتشال:', ', '.join(dropped[:10]))
    if dry:
        return
    open(os.path.join(root, 'sitemap.xml'), 'w', encoding='utf-8').write(xml)
    if os.path.abspath(root) == os.path.join(HERE, 'dist'):
        open(os.path.join(HERE, 'sitemap.xml'), 'w', encoding='utf-8').write(xml)


if __name__ == '__main__':
    main()
