#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""هيدر صفحة الوحدة بيتولّد من العناصر اللي تحته، مش رقم مكتوب في الـHTML.

السبب (٢ يناير ٢٠٢٧): `special-needs/visual-impairment/g3s` كان هيدرها «١١٨ ورقة
امتحان · ٣ نماذج إجابة · ٢ حزمة دمج» والليستة فيها ١٠٧ ورقة و٦ نماذج إجابة و١٢ نموذج
استرشادي مش مذكورين. الطالب بيقرا ١١٨ ويلاقي ١٠٧ — رقم معروض مش متولّد من اللي تحته
غلط حتى لو عدّى البوابة.

القاعدة: العنصر = `<div class="file">` في ليستة الصفحة نفسها (تعريف gate_counts.items_of)،
والأنواع بتتجمّع بقواعد الدمج UNIT_KINDS. اللافتات اللي على الصفحة بتفضل زي ما هي؛
اللي بيتغيّر الأرقام. ونوع مالوش لافتة في الهيدر وموجود في الليستة بياخد لافتته من
UNIT_KINDS نفسها.

    python3 scripts/build_unit_header.py dist --apply [--only special-needs/]
    python3 scripts/build_unit_header.py dist            # يقول الفرق بس
"""
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AR = '٠١٢٣٤٥٦٧٨٩'
H2SUB = re.compile(r'(<p class="h2sub">)(.*?)(</p>)', re.S)
NUM_SEG = re.compile(r'^([٠-٩0-9]+)\s+(.+)$')


SINGULAR = {
    'نماذج استرشادية': 'نموذج استرشادي',
    'نماذج استرشادية (غير رسمي)': 'نموذج استرشادي (غير رسمي)',
    'حزم ملفات': 'حزمة ملفات',
    'نماذج إجابة': 'نموذج إجابة',
    'ورق امتحان': 'ورقة امتحان',
}


def ar(n):
    return str(n).translate(str.maketrans('0123456789', AR))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def kinds_groups(bh):
    """مجموعات الأنواع المميزة: (kinds, لافتة قانونية). نفس الـkinds تحت أكتر من اسم = مجموعة واحدة."""
    seen = {}
    for lab, kinds in bh.UNIT_KINDS.items():
        if not kinds:
            continue
        seen.setdefault(frozenset(kinds), lab)
    return list(seen.items())


def header_parts(text):
    """يقطّع الهيدر: [('n', عدد, لافتة)] و[('raw', نص)] مع الحفاظ على الترتيب."""
    out = []
    for seg in text.split(' · '):
        m = NUM_SEG.match(seg.strip())
        if m:
            n = int(m.group(1).translate(str.maketrans(AR, '0123456789')))
            out.append(['n', n, m.group(2).strip()])
        else:
            out.append(['raw', seg])
    return out


def build(text, items, groups, bh):
    """يرجّع الهيدر الجديد + تفصيل التغيير."""
    parts = header_parts(text)
    types = {}
    for k in items.values():
        types[k] = types.get(k, 0) + 1
    used = set()
    catchall = False
    specific = 0
    changes = []
    for p in parts:
        if p[0] != 'n':
            continue
        lab = p[2]
        kinds = bh.UNIT_KINDS.get(lab)
        if not kinds:
            # لافتة «ملف/ملفات» = كل الملفات الفريدة، ولافتات مش معروفة للقواعد:
            # منسيبها زي ما هي. تحويلها لأنواع مفصّلة تغيير في المحتوى مش في العدّ.
            if kinds == () or lab in ('ملف', 'ملفات'):
                catchall = True
            continue
        specific += 1
        kinds = [k for k in kinds if k not in used]
        n = sum(types.get(k, 0) for k in kinds)
        used |= set(kinds)
        if n != p[1]:
            changes.append((lab, p[1], n))
        p[1] = n
    # أنواع في الليستة ومالهاش لافتة على الصفحة
    added = []
    # مفيش إضافة سيجمنت لصفحة معندهاش هيدر عدد أصلاً: ده تغيير محتوى مش تصليح رقم.
    for kinds, lab in ([] if (catchall or not specific) else groups):
        if set(kinds) & used or not set(kinds) & set(types):
            continue
        n = sum(types.get(k, 0) for k in kinds)
        if n:
            used |= set(kinds)
            added.append((lab, n))
    out = []
    for p in parts:
        if p[0] == 'raw':
            if p[1].strip():
                out.append(p[1])
        elif p[1]:
            out.append('%s %s' % (ar(p[1]), p[2]))
    for lab, n in added:
        word = lab
        if (n == 1 or n > 10) and lab in SINGULAR:
            word = SINGULAR[lab]
        out.append('%s %s' % (ar(n), word))
    # الجزء الخام (زي «من ٢٠١٨ لـ٢٠٢٢») يفضل آخر حاجة
    raws = [x for x in out if ' · ' not in x and re.search(r'من\s', x)]
    for r in raws:
        if out and out[-1] != r:
            out.remove(r)
            out.append(r)
    return ' · '.join(out), changes, added


def main(argv):
    root = argv[0] if argv else 'dist'
    apply_ = '--apply' in argv
    only = None
    if '--only' in argv:
        only = argv[argv.index('--only') + 1]
    gc = load('gc', 'gate_counts.py')
    bh = load('bh', 'build_hub_counts.py')
    groups = kinds_groups(bh)
    pages = 0
    touched = 0
    report = []
    for dirpath, _, files in os.walk(root):
        if 'index.html' not in files:
            continue
        rel = os.path.relpath(os.path.join(dirpath, 'index.html'), root)
        if only and not rel.startswith(only):
            continue
        # المرحلة (أ): صفحات الوحدة بس. الهاب بيعدّ شجرته (قرار المكتب)، وتعريف
        # items_of على هاب ليه كروت بيرجّع كروته — فالخلط هنا بيسفّر الرقم لصفر.
        if bh.is_hub(root, rel):
            continue
        items = gc.items_of(root, rel)
        if not items:
            continue
        s = open(os.path.join(root, rel), encoding='utf-8', errors='replace').read()
        m = H2SUB.search(s)
        if not m:
            continue
        pages += 1
        new, changes, added = build(m.group(2), items, groups, bh)
        if not changes and not added:
            continue
        total = sum(p[1] for p in header_parts(new) if p[0] == 'n')
        report.append((rel, len(items), total, changes, added))
        touched += 1
        if apply_:
            s2 = s[:m.start(2)] + new + s[m.end(2):]
            open(os.path.join(root, rel), 'w', encoding='utf-8').write(s2)
    print('%s: صفحات فيها عناصر %d · هيدرها اتغيّر %d' % ('APPLY' if apply_ else 'DRY', pages, touched))
    for rel, n, total, changes, added in report[:25]:
        bits = ', '.join('%s %d→%d' % (l, a, b) for l, a, b in changes)
        if added:
            bits += (' | اتضاف: ' + ', '.join('%s %d' % (l, c) for l, c in added))
        print('  %s | عناصر %d · مجموع الهيدر بعد التعديل %d | %s' % (rel, n, total, bits))
    if len(report) > 25:
        print('  … و%d صفحة كمان' % (len(report) - 25))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
