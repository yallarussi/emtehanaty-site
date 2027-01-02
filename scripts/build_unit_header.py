#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""هيدر الصفحة بيتولّد من العناصر اللي تحته — بشكل أجزاء، مش جملة.

التعريفان (قرار المكتب، ٢ يناير ٢٠٢٧):
  - **الهاب** = عدد روابط `/w/` الفريدة في شجرته (بلا تكرار).
  - **الوحدة** = عدد `<div class="file">` في ليستة صفحتها.
الاتنين في `gate_counts.items_of`، ونوع الصفحة صريح في `data/page-types.json`.
التصنيف من `scripts/lib_units.py` — مصدر واحد للبوابة والمولّد والمانيفست.

ليه أجزاء: الجملة اللي فيها أرقام («٥ ورق امتحان و٣ كتب · نموذج اختبار») مفيش بوابة
تقدر تقارنها بالعناصر، فبترجع drift بعد شهر. الأجزاء ميكانيكية، فالبوابة بتمسكها.

    python3 scripts/build_unit_header.py dist [--apply] [--prose] [--only special-needs/]
"""
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import lib_units as LU                      # noqa: E402

AR = '٠١٢٣٤٥٦٧٨٩'
H2SUB = re.compile(r'(<p class="h2sub">)(.*?)(</p>)', re.S)
NUM_SEG = re.compile(r'^(?:<bdi dir="ltr">)?([٠-٩0-9]+)(?:</bdi>)?\s+(.+)$')


def ar(n):
    return str(n).translate(str.maketrans('0123456789', AR))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def header_parts(text):
    out = []
    for seg in text.split(' · '):
        m = NUM_SEG.match(seg.strip())
        if m:
            n = int(m.group(1).translate(str.maketrans(AR, '0123456789')))
            out.append(['n', n, m.group(2).strip(), seg])
        else:
            out.append(['raw', seg])
    return out


def phrase(lab, n):
    word = LU.SINGULAR.get(lab, lab) if (n == 1 or n > 10) else lab
    return '%s %s' % (ar(n), word)


def segments(items):
    """الأجزاء من العناصر، بترتيب ORDER. يرجّع (نص, عدد الأنواع المجهولة)."""
    counts, unknown = {}, 0
    for kind in items.values():
        unit = LU.unit_of(kind)
        if unit is None:
            unknown += 1
            continue
        counts[unit] = counts.get(unit, 0) + 1
    out = [phrase(lab, counts[lab]) for lab in LU.ORDER if counts.get(lab)]
    return ' · '.join(out), unknown


def is_clean_parts(text):
    """أجزاء ميكانيكية سليمة: كل جزء رقم + لافتة وحدة، واللافتة مفيهاش أرقام ولا HTML."""
    if not text.strip():
        return False
    for seg in text.split(' · '):
        m = NUM_SEG.match(seg.strip())
        if not m:
            return False
        lab = m.group(2)
        if re.search(r'[٠-٩0-9]', lab) or '<' in lab:
            return False
        # «٦ نموذج اختبار شهري وكتاب واحد» رقم + كلام، مش جزء ميكانيكي: اللافتة
        # لازم تكون وحدة معروفة، وإلا يبقى الهيدر جملة بتتولّد من الأول.
        if not (LU.canon(lab) or LU.unit_of(lab)):
            return False
    return True


def is_prose(text):
    for seg in text.split(' · '):
        t = re.sub(r'<[^>]+>', '', seg).strip()
        if not t or NUM_SEG.match(seg.strip()):
            continue
        if re.fullmatch(r'[٠-٩0-9/]+|[٠-٩0-9]+ [ء-ي]+ [٠-٩0-9]+', t):
            continue
        if re.fullmatch(r'من\s+[٠-٩0-9]{4}\s+لـ[٠-٩0-9]{4}', t):
            continue          # مدى سنين، مش جملة
        return True
    return False


def rewrite(text, items):
    """يرجّع (نص جديد, تغييرات, حالة). الحالة: None أو 'unknown'.

    الطريقة: بنمشي على الأجزاء بترتيبها. الجزء اللي لافتته وحدة معروفة بياخد رقمه من
    العناصر (وبيفضل بنصه الأصلي لو الرقم زي ما هو). الجزء اللي مش وحدة (سنة، «N مادة»،
    «N ملف») بيفضل في مكانه زي ما هو. أي وحدة موجودة في العناصر ومش في الهيدر بتتضاف
    قبل الأجزاء الخام. مفيش حذف.
    """
    counts, unknown = {}, 0
    for kind in items.values():
        unit = LU.unit_of(kind)
        if unit is None:
            unknown += 1
            continue
        counts[unit] = counts.get(unit, 0) + 1
    # هيدر «N ملف» بيعدّ كل الملفات، فمش محتاج نوع كل عنصر — ينفع يتصلّح حتى مع
    # عناصر نوعها مش معروف. غيره لأ: التصنيف لازم يبقى معروف.
    _catch = any(p[0] == 'n' and p[2].strip() in ('ملف', 'ملفات')
                 for p in header_parts(text))
    if unknown and not _catch and '--skip-unknown' not in sys.argv:
        return text, [], 'unknown'

    parts = header_parts(text)
    catchall = any(p[0] == 'n' and p[2].strip() in ('ملف', 'ملفات') for p in parts)
    if (is_prose(text) or not is_clean_parts(text)) and not catchall:
        # جملة: الأرقام بتتحول لأجزاء، والنص اللي مش رقم بيتساب في آخره (مش بنحذف جملة)
        out = [phrase(lab, counts[lab]) for lab in LU.ORDER if counts.get(lab)]
        for p in parts:      # سنة/مدى سنين بس بتفضل؛ أي كلام تاني بيتشال
            t = re.sub(r'<[^>]+>', '', p[1]).strip() if p[0] == 'raw' else ''
            if t and (re.fullmatch(r'من\s+[٠-٩0-9]{4}\s+لـ[٠-٩0-9]{4}', t)
                      or re.fullmatch(r'[٠-٩0-9/]+', t)):
                out.append(p[1])
        return ' · '.join(out), [], None

    if not any(p[0] == 'n' for p in parts):
        # هيدر مفيهوش ولا رقم (أو فاضي): بيتولّد من العناصر
        new, _ = segments(items)
        tail = [p[1] for p in parts if p[0] == 'raw' and re.sub(r'<[^>]+>', '', p[1]).strip()
                and re.fullmatch(r'من\s+[٠-٩0-9]{4}\s+لـ[٠-٩0-9]{4}', re.sub(r'<[^>]+>', '', p[1]).strip())]
        return ' · '.join([x for x in [new] + tail if x]), [], None

    changes = []
    seen = set()
    head, tail = [], []
    for p in parts:
        if p[0] == 'raw':
            t = re.sub(r'<[^>]+>', '', p[1]).strip()
            if re.fullmatch(r'من\s+[٠-٩0-9]{4}\s+لـ[٠-٩0-9]{4}', t) or re.fullmatch(r'[٠-٩0-9/]+', t):
                tail.append(p[1])
            continue
        # اللافتة ممكن تكون مفرد («ورقة رسمية») — canon بيقبل الجمع بس، فنكمّل بـunit_of
        lab = LU.canon(p[2]) or LU.unit_of(p[2])
        if lab is None:
            head.append(p[3])          # مش وحدة: يفضل بنصه
            continue
        if lab in seen:
            continue                   # لافتتين لنفس الوحدة: واحدة بس
        seen.add(lab)
        n = counts.get(lab, 0)
        if n != p[1]:
            changes.append((lab, p[1], n))
            head.append(phrase(lab, n))
        else:
            head.append(p[3])
    added = []
    if not catchall:
        for lab in LU.ORDER:
            if lab in seen or not counts.get(lab):
                continue
            added.append((lab, counts[lab]))
            head.append(phrase(lab, counts[lab]))
    # السنة/المدى آخر حاجة
    out = ' · '.join([x for x in head if x.strip()] + [x for x in tail if x.strip()])
    return out, changes, None


def main(argv):
    root = argv[0] if argv else 'dist'
    apply_ = '--apply' in argv
    prose_ok = '--prose' in argv
    only = argv[argv.index('--only') + 1] if '--only' in argv else None
    gc = load('gc', 'gate_counts.py')
    types = json.load(open(os.path.join(ROOT, 'data', 'page-types.json'), encoding='utf-8'))
    pages = touched = 0
    report, prose_skipped, unknown_pages, missing = [], [], [], []
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in ('dist', '.git', 'node_modules'))
        if 'index.html' not in files:
            continue
        rel = os.path.relpath(os.path.join(dirpath, 'index.html'), root)
        if only and not rel.startswith(only):
            continue
        if rel not in types:
            missing.append(rel)
            continue
        pth = os.path.join(root, rel)
        s = open(pth, encoding='utf-8', errors='replace').read()
        m = H2SUB.search(s)
        if not m:
            continue
        items = gc.items_of(root, rel)
        if not items:
            continue
        pages += 1
        old = m.group(2)
        new, changes, state = rewrite(old, items)
        if state == 'unknown':
            unknown_pages.append(rel)
            continue
        if is_prose(old) and not prose_ok:
            prose_skipped.append(rel)
            continue
        if new == old:
            continue
        touched += 1
        report.append((rel, types[rel], len(items), old, new, changes))
        if apply_:
            open(pth, 'w', encoding='utf-8').write(s[:m.start(2)] + new + s[m.end(2):])
    print('%s: صفحات %d · اتغيّر %d · جمل (محتاجة --prose) %d · نوع مش معروف %d · مش في page-types %d'
          % ('APPLY' if apply_ else 'DRY', pages, touched, len(prose_skipped),
             len(unknown_pages), len(missing)))
    for rel in missing[:5]:
        print('   مش في page-types: %s' % rel)
    for rel, t, n, old, new, changes in report:
        print('  %s [%s] عناصر %d' % (rel, t, n))
        print('      قبل: %s' % old)
        print('      بعد: %s' % new)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
