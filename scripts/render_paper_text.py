#!/usr/bin/env python3
"""بيرندر نص الورقة (أو بلوك بديل للسكان) جوه صفحتها، بماركرز.

المشكلة اللي بيحلها: ٧٤٢ صفحة اتقرأت «crawled, currently not indexed» — قوالب رقيقة
المحتوى كله ورا لينك PDF. النص المستخرج من الملف بقى محتوى في الصفحة نفسها.

نص pdftotext فيه آثار عربية معروفة (ليجاتور لام-ألف بيتقلب، ومحارف اتجاه) — بيتصلح
هنا قبل الرندر، وأي أثر بيفضل بيفشّل البوابة.

    python3 scripts/render_paper_text.py [--apply]
"""
import glob, html, json, os, re, sys

OPEN, CLOSE = '<!-- papertext:start -->', '<!-- papertext:end -->'
# ليجاتور لام-ألف في pdftotext بيطلع «األ» بدل «الأ» — تبديل مش إدخال:
# «األول» → «الأول». الإدخال («اأ» → «الأ») بيعمل «الألول».
ART = [('األ', 'الأ'), ('اإل', 'الإ'), ('اآل', 'الآ')]
CTRL = re.compile('[\u200e\u200f\u202a-\u202e\u2066-\u2069]')


def norm(t):
    t = CTRL.sub('', t)
    for a, b in ART:
        t = t.replace(a, b)
    return re.sub(r'[ \t]+', ' ', t)


def meta(page):
    def cell(label):
        m = re.search(r'<th>' + label + r'</th>\s*<td>(.*?)</td>', page, re.S)
        return re.sub(r'<[^>]+>', '', html.unescape(m.group(1))).strip() if m else ''
    grade = re.search(r'<p class="h2sub">(.*?)</p>', page, re.S)
    return {'subject': cell('المادة'), 'type': cell('نوع الملف'),
            'grade': re.sub(r'<[^>]+>', '', html.unescape(grade.group(1))).strip() if grade else ''}


LAT = re.compile(r'[A-Za-z]')
AR = re.compile(r'[\u0600-\u06FF]')


def text_dir(t):
    """اتجاه البلوك من نصه نفسه: نصه لاتيني أكتر من نصه عربي → ltr، وإلا rtl.

    الاتجاه مش من اسم المادة: ١٣١ صفحة اسمها بيقول «إنجليزي» ونصها عربي، وصفحات
    «دمج» نصها إنجليزي واسمها عربي. الصفحة بترث dir="rtl" من <html>، فبلوك إنجليزي
    من غير dir بيتقلب للقارئ.
    """
    lat, ar = len(LAT.findall(t)), len(AR.findall(t))
    return 'ltr' if (lat + ar) and lat / float(lat + ar) >= 0.5 else 'rtl'


def block_text(d, m):
    paras = [p.strip() for p in norm(d['text']).split('\n') if p.strip()]
    body = ''.join('<p>%s</p>' % html.escape(p, quote=False) for p in paras)
    return ('<section class="paper-text" dir="%s" id="paper-text">'
            '<h2>نص الورقة</h2>'
            '<p class="muted" style="font-size:13px">النص ده مستخرج من ملف الورقة نفسه (%s · %s) '
            'ومعروض هنا للنص والبحث — الملف الأصلي زي ما هو فوق.</p>'
            '<div class="paper-text__body">%s</div></section>' % (text_dir(d['text']), html.escape(m['type'] or 'ورقة'), html.escape(m['subject']), body))


def siblings(slug):
    """ورق تاني لنفس المادة والصف — من صفحة هب المادة نفسها (كارتها بتحمل عناوين ورقها)."""
    s = open('w/%s/index.html' % slug, encoding='utf-8').read()
    m = re.search(r'<div class="crumbs2">.*?<a href="(?:https://emtehanaty\.com)?(/g/[^"]+/[^"]+/)">', s, re.S)
    if not m:
        return []
    hub = m.group(1)
    p = hub.strip('/') + '/index.html'
    if not os.path.exists(p):
        return []
    h = open(p, encoding='utf-8').read()
    out = []
    for sl, t in re.findall(r'<a class="file-t" href="/w/([^/]+)/">(.*?)</a>', h, re.S):
        if sl == slug:
            continue
        out.append((sl, re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', t))).strip()))
        if len(out) >= 5:
            break
    return out


def block_scan(d, m, slug=''):
    sib = siblings(slug) if slug else []
    mb = round((d.get('bytes') or 0) / 1048576, 1)
    pages = d.get('pages')
    facts = []
    if m['subject']:
        facts.append('المادة: %s' % html.escape(m['subject']))
    if m['type']:
        facts.append('نوع الملف: %s' % html.escape(m['type']))
    if m['grade']:
        facts.append(html.escape(m['grade']))
    links = ''
    if sib:
        links = ('<p class="small">ورق تاني في نفس المادة والصف:</p><ul class="rel-nav">'
                 + ''.join('<li><a href="/w/%s/">%s</a></li>' % (sl, html.escape(t)) for sl, t in sib)
                 + '</ul>')
    return ('<section class="paper-text paper-text--scan" id="paper-text">'
            '<h2>عن الورقة</h2>'
            '<p>الملف <b>سكان</b> — صورة صفحة مش نص، فمفيش نص يتعرض هنا. الملف %s صفحة%s، '
            'وبيفتح من الزرار اللي فوق.</p>'
            '<p>%s</p>%s</section>'
            % (pages if pages else '؟', ('، %.1f ميجا' % mb) if mb else '', ' · '.join(facts), links))


def main(apply_):
    n_text = n_scan = n_skip = 0
    for f in glob.glob('data/paper-text/*.json'):
        d = json.load(open(f, encoding='utf-8'))
        p = 'w/%s/index.html' % d['slug']
        if not os.path.exists(p):
            n_skip += 1
            continue
        s = open(p, encoding='utf-8').read()
        m = meta(s)
        blk = OPEN + (block_text(d, m) if d['chars'] >= 200 else block_scan(d, m, d['slug'])) + CLOSE
        if OPEN in s:
            s2 = re.sub(re.escape(OPEN) + r'.*?' + re.escape(CLOSE), lambda _: blk, s, flags=re.S)
        else:
            # بعد عارض الملف وقبل أي بلوك تالي
            anchor = re.search(r'</div></div>\s*(?=<section)', s)
            if anchor:
                s2 = s[:anchor.end()] + '\n' + blk + s[anchor.end():]
            else:
                s2 = s.replace('</main>', blk + '\n</main>', 1)
        if s2 != s:
            if apply_:
                open(p, 'w', encoding='utf-8').write(s2)
            if d['chars'] >= 200:
                n_text += 1
            else:
                n_scan += 1
    print('صفحات بنص: %d | صفحات بلوك سكان: %d | متخطّي: %d%s'
          % (n_text, n_scan, n_skip, '' if apply_ else ' (dry)'))
    return 0


if __name__ == '__main__':
    sys.exit(main('--apply' in sys.argv))
