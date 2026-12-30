#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""كارت الورقة بدل عارض الـPDF — على دفعات.

الحزمة جت من مكتب نافذة يناير على ٥ صفحات (تجربة)، ودي نسخة التعميم. نفس المنطق
اللي في `patch_w_pages.py` بتاعهم، بس بتشتغل على الشجرة المحلية مش على اللايف:

  * replace-reader     — بلوك `section`/`div.reader` قبل «بيانات الملف» وفيه iframe.
  * replace-panel      — بانل بلينك بس (مفيش iframe).
  * insert-after-chips — الصفحة فيها «نص الورقة» مستخرج: الكارت فوق، النص بيفضل.

قواعد المكتب (٣٠ ديسمبر):
  * الشارة (عدد الصفحات) تظهر بس لو الصفحة في `data/pages_manifest.json`.
    الـ٥٨٣ اللي مش في المانيفست مفيش شارة خالص — لا رقم مخمّن ولا «؟».
  * الـCSS في `assets/paper-card.css` — مفيش ستايل مضمّن في الصفحة.
  * أي صفحة الشكل بتاعها مش متوقع: تتخطى وتتطبع في FAIL، والدفعة تقف.

    python3 scripts/patch_w_cards.py --limit 100 [--dry] [--only-insert]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, 'data', 'pages_manifest.json')
AR = '٠١٢٣٤٥٦٧٨٩'


def ar(n):
    return ''.join(AR[int(c)] if c.isdigit() else c for c in str(n))


def pages_phrase(n):
    if n == 1:
        return 'صفحة واحدة'
    if n == 2:
        return 'صفحتان'
    if 3 <= n <= 10:
        return '%s صفحات' % ar(n)
    return '%s صفحة' % ar(n)


def load_manifest():
    out = {}
    try:
        for rec in json.load(open(MANIFEST, encoding='utf-8')):
            p = rec.get('p', '')
            if p.startswith('/w/') and p.endswith('/'):
                out[p[3:-1]] = rec
    except OSError:
        pass
    return out


def abs_url(u):
    if u.startswith('//'):
        return 'https:' + u
    if u.startswith('/'):
        return 'https://emtehanaty.com' + u
    return u


def build_card(slug, pdf, rec, title=''):
    alt_bits = []
    if rec:
        for key in ('k', 's', 'y'):
            if rec.get(key):
                alt_bits.append(rec[key])
    alt = 'غلاف: ' + ' · '.join(alt_bits) if alt_bits else ('غلاف: ' + title if title else 'غلاف الورقة')
    badge = ''
    if rec and rec.get('pages'):
        badge = '\n    <span class="pcard__pages">%s</span>' % pages_phrase(rec['pages'])
    img = ''
    if os.path.isfile(os.path.join(ROOT, 'covers', slug + '.jpg')):
        img = '\n    <img src="/covers/%s.jpg" alt="%s" width="250" height="354" loading="lazy" decoding="async">' % (slug, alt)
    return (
        '<figure class="pcard pcard--single" data-slug="%s">\n'
        '  \n'
        '  <a class="pcard__thumb" href="%s" target="_blank" rel="noopener">%s%s\n'
        '  </a>\n'
        '  <a class="pcard__btn" href="%s" target="_blank" rel="noopener">افتح الملف</a>\n'
        '  <p class="panel__t">بيتفتح في تاب لوحده</p>\n'
        '  <p>بنعرض الغلاف وعدد الصفحات الأول عشان الصفحة تفتح بسرعة.</p>\n'
        '</figure>'
    ) % (slug, pdf, img, badge, pdf)


# مش كل ورقة PDF: فيه .rar و.docx وملفات تانية على موقع الوزارة.
PDF_RE = re.compile(r'https?://[^"\'\s>]+\.(?:pdf|rar|zip|docx?|xlsx?|pptx?)[^"\'\s>]*'
                    r'|/files/[^"\'\s>]+\.(?:pdf|rar|zip|docx?|xlsx?|pptx?)', re.I)


def patch_page(path, slug, rec):
    s = open(path, encoding='utf-8', errors='replace').read()
    if 'class="pcard' in s:
        return None, 'already'
    marker = s.find('<h2>بيانات الملف</h2>')
    card_mode = None
    start = None
    if marker > 0:
        cands = [s.rfind('<section', 0, marker), s.rfind('<div class="reader"', 0, marker)]
        cands = [c for c in cands if c >= 0]
        if cands:
            start = max(cands)
            chunk = s[start:marker]
            if any(k in chunk for k in ('iframe', 'data-src', 'reader')) and len(chunk) <= 6000:
                card_mode = 'replace-reader'
            elif 'class="panel"' in chunk[:60] and len(chunk) <= 6000:
                card_mode = 'replace-panel'
    if card_mode is None:
        m = re.search(r'<ul class="chips paper-chips">.*?</ul>', s, re.S)
        if not m:
            return None, 'no reader, no panel, no chips'
        card_mode = 'insert-after-chips'
    block = s[start:marker] if start is not None else ''
    pdf = PDF_RE.search(block)
    if not pdf:
        pdf = PDF_RE.search(s)
    if not pdf:
        return None, 'no pdf link'
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
    title = re.sub('<[^>]+>', ' ', h1.group(1)).strip() if h1 else ''
    title = re.sub(r'\s+', ' ', title)[:90]
    card = build_card(slug, abs_url(pdf.group(0)), rec, title)
    if card_mode == 'insert-after-chips':
        m = re.search(r'<ul class="chips paper-chips">.*?</ul>', s, re.S)
        out = s[:m.end()] + '\n' + card + '\n' + s[m.end():]
    else:
        out = s[:start] + card + '\n' + s[marker:]
    # ١) الشيبس بتكرر العنوان وجدول البيانات
    out = re.sub(r'<ul class="chips paper-chips">.*?</ul>\n?', '', out, count=1, flags=re.S)
    # ٢) خلية اسم الملف: سطر واحد + «…» + title بالاسم الكامل
    def fix_cell(m):
        name = m.group(2)
        return ('%s<td><span title="%s" style="display:block;overflow:hidden;text-overflow:ellipsis;'
                'white-space:nowrap;max-width:46ch">%s…</span></td>' % (m.group(1), name, name[:38]))
    out = re.sub(r'(<tr><th>اسم الملف</th>)<td>(.*?)</td>', fix_cell, out, count=1, flags=re.S)
    # ٣) الـCSS من الملف المشترك
    if 'paper-card.css' not in out:
        ver = open(os.path.join(ROOT, 'assets', 'paper-card.css'), 'rb').read()
        import hashlib
        h = hashlib.sha256(ver).hexdigest()[:8]
        link = '<link rel="stylesheet" href="/assets/paper-card.css?v=%s">' % h
        out = re.sub(r'(<link rel="stylesheet" href="/assets/style\.css\?v=[0-9a-f]+">)',
                     r'\1\n' + link, out, count=1)
    if '<iframe' in out:
        return None, 'iframe still present'
    return out, card_mode


def main(argv):
    limit = 0
    dry = '--dry' in argv
    only_insert = '--only-insert' in argv
    for i, a in enumerate(argv):
        if a == '--limit':
            limit = int(argv[i + 1])
    man = load_manifest()
    wdir = os.path.join(ROOT, 'w')
    slugs = sorted(d for d in os.listdir(wdir) if os.path.isdir(os.path.join(wdir, d)))
    done, skipped, failed = [], [], []
    for slug in slugs:
        if limit and len(done) >= limit:
            break
        p = os.path.join(wdir, slug, 'index.html')
        if not os.path.isfile(p):
            continue
        s = open(p, encoding='utf-8', errors='replace').read()
        if only_insert and '<h2>بيانات الملف</h2>' in s and ('iframe' in s or 'class="reader' in s):
            continue
        out, mode = patch_page(p, slug, man.get(slug))
        if out is None:
            if mode == 'already':
                continue
            skipped.append((slug, mode))
            continue
        if not dry:
            open(p, 'w', encoding='utf-8').write(out)
        done.append((slug, mode, bool(man.get(slug) and man[slug].get('pages'))))
    from collections import Counter
    modes = Counter(m for _, m, _ in done)
    print('اتغيّرت: %d · اتخطّت: %d · %s' % (len(done), len(skipped),
          ' · '.join('%s=%d' % (k, v) for k, v in sorted(modes.items()))))
    for slug, mode, has_pages in done[:5]:
        print('  %-22s %-20s شارة=%s' % (slug, mode, 'أيوه' if has_pages else 'لأ'))
    if skipped:
        print('FAIL — صفحات الشكل بتاعها مش متوقع:')
        for slug, why in skipped[:10]:
            print('  %s — %s' % (slug, why))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
