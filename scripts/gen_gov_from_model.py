#!/usr/bin/env python3
"""gen_gov_from_model — يبني صفحة محافظة من الموديل الماخوذ من الصفحة الحية.

**حالة ٢٩ ديسمبر: مش مطابق بالحرف لسه.** القاهرة ٧٠ سطر فرق · الإسكندرية ١٦ · القليوبية ٨٤،
والفرق بنيوي في تقطيع البلوكات مش مسافات (المقارنة بعد تطبيع المسافات بتفشل كمان).
ممنوع يستخدم في الكتابة لحد ما --check يطلع صفر على القاهرة والإسكندرية.

الفرق عن build_gov_all: ده مش بيبني من موديل مكتوب بالإيد (all-blocks.csv) — بيبني من
`data/gov/pages/<slug>.json` اللي اتولد بـparse_gov_pages من الصفحة نفسها. فمفيش
جدول بيتحول لجدول واحد، ومفيش صف بيتشال.

    python3 scripts/gen_gov_from_model.py --check            # قارن كل الصفحات
    python3 scripts/gen_gov_from_model.py --check cairo alexandria
    python3 scripts/gen_gov_from_model.py --write [slug...]
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(ROOT, 'data', 'gov', 'pages')


def emit(slug):
    m = json.load(open(os.path.join(MODELS, slug + '.json'), encoding='utf-8'))
    live = open(os.path.join(ROOT, 'dates', 'gov', slug, 'index.html'), encoding='utf-8').read()
    head = live.split('<main', 1)[0]
    open_tag = '<main' + live.split('<main', 1)[1].split('>', 1)[0] + '>'
    tail = '</main>' + live.split('</main>', 1)[1]
    body = [m.get('prefix', '')]
    body.append('<h1>%s</h1>' % m['h1'])
    if m['lead_text']:
        body.append('<p class="lead"%s>%s</p>' % (m['lead_attr'], m['lead_text']))
    for s in m['sections']:
        if s['h2']:
            body.append('<h2>%s</h2>\n' % s['h2'])
        for b in s['blocks']:
            body.append(b)
    body.append(m.get('suffix', ''))
    return head + open_tag + ''.join(body) + tail


def main(argv):
    write = '--write' in argv
    slugs = [a for a in argv if not a.startswith('--')]
    if not slugs:
        slugs = sorted(f[:-5] for f in os.listdir(MODELS) if f.endswith('.json'))
    bad = 0
    for slug in slugs:
        got = emit(slug)
        p = os.path.join(ROOT, 'dates', 'gov', slug, 'index.html')
        want = open(p, encoding='utf-8').read()
        if got == want:
            print('OK   %s' % slug)
            continue
        bad += 1
        gl, wl = got.splitlines(), want.splitlines()
        import difflib
        d = [l for l in difflib.unified_diff(wl, gl, lineterm='', n=0)
             if l[:1] in '+-' and not l.startswith(('+++', '---'))]
        print('DIFF %s  (%d سطر)  أول فرق: %s' % (slug, len(d), (d[0][:90] if d else '')))
        if write:
            open(p, 'w', encoding='utf-8').write(got)
    print('نفس الصفحات: %d من %d' % (len(slugs) - bad, len(slugs)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
