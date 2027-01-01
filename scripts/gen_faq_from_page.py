#!/usr/bin/env python3
"""بلوك FAQPage من الأسئلة الظاهرة على الصفحة نفسها — مش من ملف برّه.

السبب (١ يناير ٢٠٢٧): `/dates/19jan/` كان فيه **بلوكين** FAQPage متعارضين، والاتنين
بيقولوا أسئلة وإجابات مش كلها على الصفحة. جوجل بياخد بلوك واحد، وبيرفض بيانات
منظمة مش مطابقة للمحتوى المرئي — فالتعارض بيخلي جوجل يتجاهل، والكذب بيخلي جوجل يعاقب.

القاعدة هنا: كل سؤال في البلوك = عنوان `h2` ظاهر على الصفحة بنصه، وكل إجابة = النص
الظاهر تحته بنصه (من غير إعادة صياغة). سؤال مش على الصفحة = مش في البلوك.

    python3 scripts/gen_faq_from_page.py <page.html> [--apply]
"""
import html as H
import json
import re
import sys

BOPEN = '<script type="application/ld+json">'
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
QH = re.compile(r'<h2[^>]*>(.*?)</h2>', re.S)


def text_of(fragment):
    t = re.sub(r'<li[^>]*>', ' ', fragment)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = H.unescape(t)
    t = re.sub(r'[\u200e\u200f\u202a-\u202e]', '', t)
    return re.sub(r'\s+', ' ', t).strip(' ·')


def pairs(s):
    body = re.sub(r'<script.*?</script>', '', s, flags=re.S)
    body = re.sub(r'<style.*?</style>', '', body, flags=re.S)
    heads = list(QH.finditer(body))
    out = []
    for i, m in enumerate(heads):
        q = text_of(m.group(1))
        if not (q.endswith('؟') or q.startswith('هل')):
            continue                      # «المصدر» مش سؤال
        end = heads[i + 1].start() if i + 1 < len(heads) else len(body)
        a = text_of(body[m.end():end])
        if not a:
            continue
        out.append((q, a))
    return out


def build(s, date_published):
    qs = pairs(s)
    if not qs:
        raise SystemExit('مفيش أسئلة ظاهرة على الصفحة — مش هحط بلوك فاضي')
    data = {
        '@context': 'https://schema.org',
        '@type': 'FAQPage',
        'inLanguage': 'ar',
        'datePublished': date_published,
        'mainEntity': [
            {'@type': 'Question', 'name': q,
             'acceptedAnswer': {'@type': 'Answer', 'text': a}}
            for q, a in qs
        ],
    }
    return BOPEN + json.dumps(data, ensure_ascii=False, indent=1) + '</script>', qs


def main(argv):
    page = argv[0]
    apply_ = '--apply' in argv
    date = '2026-12-31'
    for a in argv:
        if a.startswith('--date='):
            date = a.split('=', 1)[1]
    s = open(page, encoding='utf-8').read()
    blk, qs = build(s, date)
    # شيل أي بلوك FAQPage قديم (واحد أو أكتر) وحط الواحد الجديد مكان الأول
    found = list(LD.finditer(s))
    faq = [m for m in found if '"FAQPage"' in m.group(1)]
    if not faq:
        raise SystemExit('مفيش بلوك FAQPage قديم — محتاج مكان أحطه فيه')
    out, last = [], 0
    for i, m in enumerate(faq):
        out.append(s[last:m.start()])
        if i == 0:
            out.append(blk)
        last = m.end()
    out.append(s[last:])
    new = ''.join(out)
    if apply_:
        open(page, 'w', encoding='utf-8').write(new)
    print('أسئلة ظاهرة: %d | بلوكات FAQPage قديمة: %d | بلوك جديد: %d سؤال%s'
          % (len(qs), len(faq), len(qs), '' if apply_ else ' (dry)'))
    for q, _ in qs:
        print('   -', q)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
