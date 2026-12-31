#!/usr/bin/env python3
"""بوابة نص الورقة: البلوك موجود، وفيه محتوى، ومفيش ملفين متطابقين، ومن غير آثار استخراج.

الخلفية: ٧٤٢ صفحة اتقرأت «crawled, currently not indexed». الحل نص الورقة نفسه في
الصفحة. البوابة بتمنع أربع أشكال فشل: بلوك فاضي، بلوك قصير، ملف واحد منشور على صفحتين
(نفس البايتات)، وأثر ليجاتور عربي («األول») بيطلع نص مكسور للقارئ.

التكرار بيتقاس ببصمة **الملف** (sha256) المسجّلة في `data/paper-text/<slug>.json`، مش
ببصمة النص: الوزارة بتنشر نفس الأسئلة في طبعتين (عادية وكفيف) بفرق ٣٦–١٨٠ بايت، والنص
بيطلع واحد. بوابة بتفشل على محتوى سليم بتتقفل أول ما حد يستعجل، وده مش حماية.

وبوابة اتجاه: كل بلوك نص لازم يكون عليه `dir` صريح. الصفحة بترث `rtl` من `<html>`،
فبلوك نصه لاتيني من غير dir بيتقلب على القارئ — وده كان حاصل في ٨٥ صفحة قديمة،
والعدّاد القديم كان بيعدّ `dir` في أي حاجة جوه البلوك (bdi في اللينكات) فيقول tamam.

وتفرّد «الورقة في سطر» بيتقاس بالجملة اللي بتعرّف الورقة (أول فقرتين)، مش بالبلوك
كله: البلوك كله بيختلف في لينكات «ورق تاني» حتى لما الورقة نفسها تكون واحدة.

    python3 scripts/gate_paper_text.py dist
"""
import collections, glob, hashlib, json, os, re, sys

OPEN, CLOSE = '<!-- papertext:start -->', '<!-- papertext:end -->'
BOPEN, BCLOSE = '<!-- paperbrief:start -->', '<!-- paperbrief:end -->'
MIN_BRIEF = 200         # حروف لبلوك «الورقة في سطر» — الطول مش المعيار، التفرّد هو
MIN_TEXT = 400          # حروف بلا مسافات لصفحة بنص
MIN_SCAN = 80           # حروف للبلوك البديل
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_dupes():
    """allowed: أزواج ملفاتها متطابقة وسليمة. resolved: زوج اتشال، والرجوع ممنوع."""
    p = os.path.join(ROOT, 'data', 'paper-text-dupes.json')
    if not os.path.exists(p):
        return set(), []
    d = json.load(open(p, encoding='utf-8'))
    allowed = {frozenset(x['pages']) for x in d.get('allowed', [])}
    pending = {frozenset(x['pages']) for x in d.get('pending', [])}
    resolved = [x for x in d.get('resolved', []) if x.get('removed')]
    return allowed, pending, resolved


def load_brief_allowed():
    """استثناءات مسمّاة بالاسم لبلوك «الورقة في سطر».

    نفس الورقة عند الوزارة في مجلدين (نفس اسم الملف، مجلد مختلف)، فبلوكها متطابق
    بالحرف وده صح مش غلط. كل استثناء بيسجّل اسم الملف والمجلدين والصفحتين — عدد
    معروف ومحدد، مش تخفيف للبوابة: أي تكرار مش مذكور هنا بيفشّل النشر، واستثناء
    مش مستخدم بيفشّل النشر كمان (استثناء بلا حالة = استثناء بيكدب).
    """
    p = os.path.join(ROOT, 'data', 'paper-brief-dupes.json')
    if not os.path.exists(p):
        return {}
    d = json.load(open(p, encoding='utf-8'))
    return {frozenset(x['pages']): x for x in d.get('allowed', [])}


def records():
    out = {}
    for f in glob.glob(os.path.join(ROOT, 'data', 'paper-text', '*.json')):
        d = json.load(open(f, encoding='utf-8'))
        out[d['slug']] = d
    return out


def main(root):
    empty = []
    art = []
    nohash = []
    seen = []
    n_text = n_scan = n_brief = 0
    brief_dup = collections.defaultdict(list)
    for p in sorted(glob.glob(os.path.join(root, 'w', '*', 'index.html'))):
        s = open(p, encoding='utf-8', errors='replace').read()
        m = re.search(re.escape(OPEN) + r'(.*?)' + re.escape(CLOSE), s, re.S)
        if not m:
            continue
        blk = m.group(1)
        body = re.sub(r'<[^>]+>', ' ', blk)
        chars = len(re.sub(r'\s+', '', body))
        slug = os.path.basename(os.path.dirname(p))
        seen.append(slug)
        if 'paper-text--scan' in blk:
            n_scan += 1
            if chars < MIN_SCAN:
                empty.append((slug, 'بلوك سكان فاضي'))
        else:
            n_text += 1
            if chars < MIN_TEXT:
                empty.append((slug, 'نص أقصر من %d حرف (%d)' % (MIN_TEXT, chars)))
        if 'األ' in blk or 'اإل' in blk:
            art.append(slug)

    # اتجاه كل بلوك نص: لازم dir صريح على البلوك نفسه (مش على bdi جوّاه)
    nodir = []
    for p in sorted(glob.glob(os.path.join(root, 'w', '*', 'index.html'))):
        s = open(p, encoding='utf-8', errors='replace').read()
        for tag in re.findall(r'<section class="paper-text"[^>]*>', s):
            if 'paper-text--scan' in tag:
                continue        # بلوك سكان: جمل عربية من عندنا، مش نص ملف
            if not re.search(r'dir="(ltr|rtl|auto)"', tag):
                nodir.append(os.path.basename(os.path.dirname(p)))

    # بلوك «الورقة في سطر»: صفحة ملفها مش عندنا — لازم يكون صادق عليها ومتفرّد
    for p in sorted(glob.glob(os.path.join(root, 'w', '*', 'index.html'))):
        s = open(p, encoding='utf-8', errors='replace').read()
        m = re.search(re.escape(BOPEN) + r'(.*?)' + re.escape(BCLOSE), s, re.S)
        if not m:
            continue
        slug = os.path.basename(os.path.dirname(p))
        body = re.sub(r'<[^>]+>', ' ', m.group(1))
        chars = len(re.sub(r'\s+', '', body))
        n_brief += 1
        if chars < MIN_BRIEF:
            empty.append((slug, 'بلوك سطر أقصر من %d حرف (%d)' % (MIN_BRIEF, chars)))
        # التفرّد بالجملة اللي بتعرّف الورقة: نوعها ومادتها وصفها وسنتها وملفها وعدده.
        # البلوك كله مش مقياس — لينكات «ورق تاني» بتختلف حتى لما الورقة واحدة.
        ps = re.findall(r'<p>(.*?)</p>', m.group(1), re.S)
        key = re.sub(r'<[^>]+>', ' ', ' | '.join(ps[:2]))
        h = hashlib.sha256(re.sub(r'\s+', '', key).encode()).hexdigest()[:16]
        brief_dup[h].append(slug)
    all_bdup = {k: v for k, v in brief_dup.items() if len(v) > 1}
    brief_allowed = load_brief_allowed()
    bdup = {k: v for k, v in all_bdup.items() if frozenset(v) not in brief_allowed}
    seen_brief = {frozenset(v) for v in all_bdup.values()}
    stale_brief = [x for k, x in brief_allowed.items() if k not in seen_brief]

    rec = records()
    allowed, pending, resolved = load_dupes()
    by_hash = collections.defaultdict(list)
    for slug in seen:
        d = rec.get(slug)
        sha = (d or {}).get('file_sha256')
        if not sha:
            nohash.append(slug)
            continue
        by_hash[sha].append(slug)
    groups = {k: sorted(v) for k, v in by_hash.items() if len(v) > 1}
    dups = {k: v for k, v in groups.items()
            if frozenset(v) not in allowed and frozenset(v) not in pending}
    # المعلّق مش فشل، بس بيعدّ كل ديبلوي: القرار للمكتب، والغياب مش مسموح
    waiting = {k: v for k, v in groups.items() if frozenset(v) in pending}
    regressed = [x for x in resolved
                 if x['removed'] in seen and x.get('kept') in seen]

    bad = bool(empty or dups or art or nohash or regressed or bdup or nodir or stale_brief)
    print('%s: صفحات بنص %d · بلوك سكان %d · بلوك سطر %d · بلوك سطر مكرر %d (استثناء مسمّى %d) · فاضي/قصير %d · ملفات مكررة %d · آثار استخراج %d · بلا بصمة %d · بلوك من غير dir %d · مستني قرار المكتب %d'
          % ('FAIL' if bad else 'OK', n_text, n_scan, n_brief, sum(len(v) for v in bdup.values()),
             sum(len(v) for v in all_bdup.values()) - sum(len(v) for v in bdup.values()), len(empty),
             sum(len(v) for v in dups.values()), len(art), len(nohash), len(nodir),
             sum(len(v) for v in waiting.values())))
    for x in stale_brief[:5]:
        print('   استثناء بلا حالة (اشيله من data/paper-brief-dupes.json):', '، '.join(x['pages']))
    for x in nodir[:5]:
        print('   بلوك نص من غير dir:', x)
    for x in empty[:5]:
        print('  ', x)
    for k, v in list(dups.items())[:3]:
        print('   نفس الملف على أكتر من صفحة:', '، '.join(v[:4]))
    for x in art[:5]:
        print('   أثر ليجاتور:', x)
    for k, v in list(bdup.items())[:3]:
        print('   بلوك سطر مكرر:', '، '.join(v[:4]))
    for k, v in list(waiting.items())[:5]:
        print('   مستني قرار المكتب:', '، '.join(v[:4]))
    for x in nohash[:5]:
        print('   من غير بصمة ملف:', x)
    for x in regressed[:5]:
        print('   صفحة اتشالت ورجعت:', x['removed'])
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
