#!/usr/bin/env python3
"""الوصف بيتولّد من عنوان الصفحة بدل (النوع + المادة + الصف).

القالب القديم كان بيبني الوصف من النوع والمادة والصف، فأي صفحتين ليهم نفس التلاتة
بيبقى ليهم نفس الوصف بالحرف — ١٬٩٨٨ صفحة من ٢٬٤١٤. العنوان فيه اللي بيفرّق الصفحات
(الأسبوع · النموذج · الجزء)، فبناء الوصف منه بيخلي الوصف فريد.

بيوقف ويقول — مش بيكتب ويمشي — لو:
  - عنوان الصفحة مش فريد (وصف متكرر هيورّث التكرار)؛
  - العنوان فيه لفظ نوع مرفوض (gate_desc_quality هيفشل)؛
  - الوصف هيعدّي ١٦٠ حرف.

    python3 scripts/fix_desc_from_title.py [--dry]
"""
import glob
import html
import os
import re
import sys
import json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUFFIX = ' | امتحاناتي'
TAIL = ' الملف الرسمي من وزارة التربية والتعليم مع رابط التحميل.'
MAX = 160
try:
    _ks = json.load(open(os.path.join(ROOT, 'data', 'kind-vocab.json'), encoding='utf-8')).get('kinds') or []
except Exception:
    _ks = []
KIND_WORDS = ['ورقة استرشادية', 'ورقة امتحان', 'نموذج استرشادي (غير رسمي)', 'نموذج استرشادي',
              'نموذج امتحان', 'نموذج إجابة', 'نموذج اختبار', 'امتحان تجريبي', 'مواصفات الورقة',
              'كتاب الطالب', 'امتحان']
VOCAB = sorted({k for k in _ks if k}, key=len, reverse=True)


def main(dry):
    pages = sorted(glob.glob(os.path.join(ROOT, 'w', '*', 'index.html')))
    titles, cur = {}, {}
    for p in pages:
        s = open(p, encoding='utf-8', errors='replace').read()
        m = re.search(r'<title>(.*?)</title>', s, re.S)
        t = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip() if m else ''
        titles.setdefault(t, []).append(p)
        d = re.search(r'<meta name="description" content="([^"]*)"', s)
        cur[p] = d.group(1) if d else ''
    dup = {t for t, ps in titles.items() if len(ps) > 1}
    changed, same, skip_dup, skip_banned, skip_long, skip_kind = [], 0, [], [], [], []
    for p in pages:
        s = open(p, encoding='utf-8', errors='replace').read()
        m = re.search(r'<title>(.*?)</title>', s, re.S)
        t = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip() if m else ''
        slug = os.path.basename(os.path.dirname(p))
        if not t:
            continue
        if t in dup:
            skip_dup.append(slug)
            continue
        core = t[:-len(SUFFIX)].strip() if t.endswith(SUFFIX) else t
        cell = re.search(r'<th>نوع الملف</th>\s*<td>(.*?)</td>', s, re.S)
        cell = html.unescape(re.sub(r'<[^>]+>', '', cell.group(1))).strip() if cell else ''
        lead = next((k for k in VOCAB if core.startswith(k)), '')
        if cell and lead and lead != cell:
            skip_kind.append((slug, cell, lead))
            continue
        # قاعدة gate_desc_quality نفسها: مفيش لفظ نوع «مرفوض». المرفوض هو جزء
        # في العنوان بيقول نوع مخالف لنوع الخانة. القاموس (KIND_WORDS) مش قايمة سودا.
        segs = [x.strip() for x in __import__('re').split(r'\s*[·—]\s*', core) if x.strip()]
        other = [x for x in segs if x in KIND_WORDS and x != cell]
        if other:
            skip_banned.append((slug, other[0], cell))
            continue
        if cell in KIND_WORDS and not any(cell in x for x in segs):
            skip_banned.append((slug, 'مش بيقول النوع', cell))
            continue
        if not cell or core.startswith(cell):
            desc = core + TAIL
        else:
            # النوع بيتحطّ في الأول لو العنوان مش بيبدأه — وبعد كده أي جزء متكرر
            # بيساوي النوع بيتشال، عشان الوصف ميقولش النوع مرتين.
            segs = [x for x in re.split(r'\s*([·—])\s*', core) if x.strip()]
            parts, seps, drop = [segs[0]], [], False
            i = 1
            while i + 1 < len(segs) + 1 and i + 1 <= len(segs):
                sep, seg = segs[i], segs[i + 1] if i + 1 < len(segs) else ''
                if seg.strip() == cell:
                    i += 2
                    continue
                seps.append(sep)
                parts.append(seg)
                i += 2
            core2 = ''.join(a + b for a, b in zip(parts, seps + ['']))
            desc = cell + ' · ' + core2 + TAIL
        if len(desc) > MAX:
            short = desc[:-len(TAIL)].rstrip() if desc.endswith(TAIL) else desc
            if len(short) <= MAX and short != desc:
                desc = short
            else:
                skip_long.append((slug, len(desc)))
                continue
        if desc == cur[p]:
            same += 1
            continue
        esc = html.escape(desc, quote=True)
        s2 = re.sub(r'(<meta name="description" content=")[^"]*(")',
                    lambda mm: mm.group(1) + esc + mm.group(2), s, count=1)
        for attr in ('property="og:description"', 'name="twitter:description"'):
            s2 = re.sub(r'(<meta %s content=")[^"]*(")' % attr,
                        lambda mm: mm.group(1) + esc + mm.group(2), s2, count=1)
        if not dry:
            open(p, 'w', encoding='utf-8').write(s2)
        changed.append(slug)
    print('صفحات: %d | وصف جديد: %d | مطابق خلاص: %d | عنوان مكرر: %d | عنوان بنوع مخالف: %d | أطول من ١٦٠: %d | عنوان بيبدأ بنوع غير الخانة: %d'
          % (len(pages), len(changed), same, len(skip_dup), len(skip_banned), len(skip_long), len(skip_kind)))
    for k in skip_kind[:8]:
        print('   نوع العنوان ≠ الخانة:', k)
    if skip_long[:5]:
        print('   أمثلة طويلة:', skip_long[:5])
    return 0


if __name__ == '__main__':
    sys.exit(main('--dry' in sys.argv))
