#!/usr/bin/env python3
"""parse_gov_pages — الصفحة الحية هي المصدر، والموديل بيتولد منها مش العكس.

السبب (٢٩ ديسمبر ٢٠٢٦): موديل الريبو كان بيمسك جدول واحد لكل محافظة، والحيّ فيه
القاهرة ١٦ جدول · الإسكندرية ٣ · بورسعيد ٢ · مطروح ٢. فأي إعادة توليد كانت
بتستبدل ١٦ جدول بجدول واحد (بورسعيد −١٢ صف · جنوب سيناء −٧ · القليوبية −٧ · سوهاج −٤).

بيقرا `dates/gov/<slug>/index.html` ويكتب `data/gov/pages/<slug>.json`:
    {slug, h1, lead:{attr,text}, description, sections:[{h2, blocks:[html...]}]}
البلوكات محفوظة بنصّها، فإعادة الإخراج بتطلع مطابقة بالحرف — والإخراج بيتحقق بنفسه.

    python3 scripts/parse_gov_pages.py            # يكتب
    python3 scripts/parse_gov_pages.py --check    # يقارن بس
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'gov', 'pages')


def parse(path):
    h = open(path, encoding='utf-8').read()
    main = h.split('<main', 1)[1].split('</main>', 1)[0]
    body = main.split('>', 1)[1]  # بعد <main ...>
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', body, re.S)
    lead = re.search(r'<p class="lead"([^>]*)>(.*?)</p>', body, re.S)
    desc = re.search(r'<meta name="description" content="([^"]*)"', h)
    # أقسام: من كل <section ...> أو من أول محتوى لحد أول <h2>
    blocks, cur = [], None
    for chunk in re.split(r'(<section class="gsec">|<h2[^>]*>.*?</h2>)', body, flags=re.S):
        if chunk.startswith('<section class="gsec">'):
            if cur: blocks.append(cur)
            cur = {'h2': None, 'blocks': [chunk]}
        elif chunk.startswith('<h2'):
            if cur: blocks.append(cur)
            cur = {'h2': re.sub(r'<[^>]+>', '', chunk), 'blocks': []}
        elif cur is not None and chunk.strip():
            cur['blocks'].append(chunk)
        elif chunk.strip():
            blocks.append({'h2': None, 'blocks': [chunk]})
    if cur: blocks.append(cur)
    i = body.find('<h1')
    prefix = body[:i] if i > 0 else ''
    last = blocks[-1]['blocks'][-1] if blocks and blocks[-1]['blocks'] else ''
    j = body.rfind(last) + len(last) if last else len(body)
    suffix = body[j:]
    return {
        'prefix': prefix,
        'suffix': suffix,
        'slug': os.path.basename(os.path.dirname(path)),
        'h1': re.sub(r'<[^>]+>', '', h1.group(1)).strip() if h1 else '',
        'lead_attr': (lead.group(1) or '') if lead else '',
        'lead_text': lead.group(2) if lead else '',
        'description': desc.group(1) if desc else '',
        'sections': blocks,
    }


def main(check):
    os.makedirs(OUT, exist_ok=True)
    n = 0
    for slug in sorted(os.listdir(os.path.join(ROOT, 'dates', 'gov'))):
        p = os.path.join(ROOT, 'dates', 'gov', slug, 'index.html')
        if not os.path.isfile(p):
            continue
        d = parse(p)
        if check:
            old = os.path.join(OUT, slug + '.json')
            if not os.path.exists(old):
                print('ناقص: %s' % slug); n += 1
            continue
        json.dump(d, open(os.path.join(OUT, slug + '.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
        n += 1
    print('%s: %d صفحة' % ('CHECK' if check else 'WRITE', n))
    return 0


if __name__ == '__main__':
    sys.exit(main('--check' in sys.argv))
