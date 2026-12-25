#!/usr/bin/env python3
"""gate_dates_labels — لافتة المحافظة على /dates/ تقول اللي عندنا فعلًا.

العيب اللي بتمنعه: «الجدول المتداول» تترقّى لـ«الجدول المعتمد» من غير صورة جدول رسمي
اتقرأت بالعين. اللافتة دي وعد للزائر إن ده جدول المحافظة الرسمي، ولو مش عنده صورة،
الوعد كدب — والفرق بين «متداول» و«معتمد» هو الفرق بين إعلان وحجة.

    python3 scripts/gate_dates_labels.py dist

بيفحص كمان: العدّاد (٢٧ محافظة · ٢٦ أعلنت · ٨/١٠/٨) بيتحسب من assets/data/dates-govs.json
مش مكتوب بالإيد، وكل بلوك معلن عنده سطر «آخر تحديث لهذه المحافظة».
"""
import json, os, re, sys

AR = '٠١٢٣٤٥٦٧٨٩'


def to_int(s):
    return int(''.join(str(AR.index(c)) if c in AR else c for c in s))


def main(root='dist'):
    page = os.path.join(root, 'dates/index.html')
    data_path = 'assets/data/dates-govs.json'
    if not os.path.exists(page):
        print('FAIL: %s مش موجود' % page, file=sys.stderr); return 1
    s = open(page, encoding='utf-8').read()
    govs = json.load(open(data_path, encoding='utf-8'))['governorates']
    bad = []
    blocks = {}
    ms = list(re.finditer(r'<h2 id="([a-z]+)">محافظة ([^<]+)</h2>', s))
    for k, m in enumerate(ms):
        end = ms[k + 1].start() if k + 1 < len(ms) else s.find('<h2', m.end())
        body = s[m.end():end]
        name = m.group(2).split(' — ')[0].strip()
        blocks[name] = (m.group(2).strip(), re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', body)))
    for g in govs:
        if g['class'] == 'waiting':
            continue
        if g['name'] not in blocks:
            bad.append((g['name'], 'البلوك مش موجود على الصفحة'))
            continue
        label, plain = blocks[g['name']]
        has_image = 'صورة جدول رسمي' in plain
        if 'معتمد' in label and not has_image:
            bad.append((g['name'], 'لافتة «معتمد» من غير صورة جدول رسمي — دي ترقية مش مسنودة'))
        if g['class'] in ('statement', 'news') and 'معتمد' in label:
            bad.append((g['name'], 'مصنّف %s في الداتا ولافتته «معتمد»' % g['class']))
        if g['class'] == 'official' and not has_image:
            bad.append((g['name'], 'مصنّف رسمي في الداتا ومفيش صورة جدول على الصفحة'))
        if 'آخر تحديث لهذه المحافظة' not in plain:
            bad.append((g['name'], 'مفيش سطر «آخر تحديث لهذه المحافظة»'))
    on = [g for g in govs if g['class'] != 'waiting']
    want = (len(govs), len(on),
            sum(1 for g in on if g['class'] == 'official'),
            sum(1 for g in on if g['class'] == 'statement'),
            sum(1 for g in on if g['class'] == 'news'))
    plain_all = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s))
    m = re.search(r'([٠-٩0-9]+) محافظة، ([٠-٩0-9]+) أعلنت\s*:\s*([٠-٩0-9]+) عندهم جدول رسمي.*?([٠-٩0-9]+) عندهم بيان أو تغطية صحفية.*?([٠-٩0-9]+) عندهم خبر اعتماد', plain_all)
    if not m:
        bad.append(('العدّاد', 'مش موجود على الصفحة'))
    else:
        got = tuple(to_int(x) for x in m.groups())
        if got != want:
            bad.append(('العدّاد', 'على الصفحة %s · المحسوب من الداتا %s' % (got, want)))
    if bad:
        print('GATE FAIL: %d' % len(bad), file=sys.stderr)
        for b in bad[:20]:
            print('  ', b, file=sys.stderr)
        return 1
    print(json.dumps({'gate': 'ok', 'blocks': len(blocks), 'counter': want}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
