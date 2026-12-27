#!/usr/bin/env python3
"""بوابة نص الورقة: البلوك موجود، وفيه محتوى، ومش مكرر، ومن غير آثار استخراج.

الخلفية: ٧٤٢ صفحة اتقرأت «crawled, currently not indexed». الحل نص الورقة نفسه في
الصفحة. البوابة بتمنع تلات أشكال فشل: بلوك فاضي، بلوك متكرر على صفحات كتير (نفس
مشكلة المحتوى الرقيق بلبس جديد)، وأثر ليجاتور عربي («األول») بيطلع نص مكسور للقارئ.

    python3 scripts/gate_paper_text.py dist
"""
import collections, glob, hashlib, json, os, re, sys

OPEN, CLOSE = '<!-- papertext:start -->', '<!-- papertext:end -->'
MIN_TEXT = 400          # حروف بلا مسافات لصفحة بنص
MIN_SCAN = 80           # حروف للبلوك البديل


def main(root):
    empty = []
    dup = collections.defaultdict(list)
    art = []
    n_text = n_scan = 0
    for p in sorted(glob.glob(os.path.join(root, 'w', '*', 'index.html'))):
        s = open(p, encoding='utf-8', errors='replace').read()
        m = re.search(re.escape(OPEN) + r'(.*?)' + re.escape(CLOSE), s, re.S)
        if not m:
            continue
        blk = m.group(1)
        body = re.sub(r'<[^>]+>', ' ', blk)
        chars = len(re.sub(r'\s+', '', body))
        slug = os.path.basename(os.path.dirname(p))
        if 'paper-text--scan' in blk:
            n_scan += 1
            if chars < MIN_SCAN:
                empty.append((slug, 'بلوك سكان فاضي'))
        else:
            n_text += 1
            if chars < MIN_TEXT:
                empty.append((slug, 'نص أقصر من %d حرف (%d)' % (MIN_TEXT, chars)))
            h = hashlib.sha256(re.sub(r'\s+', '', body).encode()).hexdigest()[:16]
            dup[h].append(slug)
        if 'األ' in blk or 'اإل' in blk:
            art.append(slug)
    # الأزواج المعروفة بتتسجّل في data/paper-text-dupes.json بسبب مكتوب — الجديد بيفشل
    known = set()
    kp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'paper-text-dupes.json')
    if os.path.exists(kp):
        for x in json.load(open(kp, encoding='utf-8'))['pairs']:
            known.add(frozenset(x['pages']))
    dups = {k: v for k, v in dup.items() if len(v) > 1 and frozenset(v) not in known}
    bad = bool(empty or dups or art)
    print('%s: صفحات بنص %d · بلوك سكان %d · فاضي/قصير %d · نصوص متكررة %d · آثار استخراج %d'
          % ('FAIL' if bad else 'OK', n_text, n_scan, len(empty), sum(len(v) for v in dups.values()), len(art)))
    for x in empty[:5]:
        print('  ', x)
    for k, v in list(dups.items())[:3]:
        print('   نص مكرر:', '، '.join(v[:4]))
    for x in art[:5]:
        print('   أثر ليجاتور:', x)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
