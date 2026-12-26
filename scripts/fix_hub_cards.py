#!/usr/bin/env python3
"""نص الكارت على صفحة هب لازم يفرّق بينه وبين أي كارت تاني على نفس الصفحة.

العيب: نص الكارت كان لقطة من h1 وقت ما الهبس اتبنى، فبيفضل قديم بعد أي تعديل على
العنوان، وأحيانًا بيتحسب من نوع/أسبوع/سنة من غير المادة واللغة — فكارتين على نفس
الصفحة بيقروا نفس الحاجة ومالك الموقع مش قادر يفرّق.

القاعدة (قرار المالك ٢٦ ديسمبر): الكارت بياخد اللي بيفرّقه عن الكروت التانية على
نفس الصفحة. مش لازم يساوي الـh1 — الـh1 شايل الصف والسنة لأن الصفحة محتاجاهم،
والكارت على هب صف مش محتاجهم، وسطر طويل بيضرّ المسح بالعين.

السكربت بيلمس المكرر بس (كارتين أو أكتر بنفس النص على نفس الصفحة): بياخد الـh1
وبيشيل منه جزء الصف لو الجزء ده واحد على كل كروت الصفحة، ولو لسه فيه تكرار
بيرجع للـh1 كامل. الكروت اللي نصها فريد مبتلمسش.

    python3 scripts/fix_hub_cards.py [--dry]
    python3 scripts/gate_hub_cards_unique.py dist
"""
import glob, html, os, re, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARD = re.compile(r'(<a class="file-t" href="/w/([^/]+)/">)(.*?)(</a>)', re.S)
GRADE = re.compile(r'\s*—\s*([^·—]+?)\s*(?=·|$)')


def h1_of(slug):
    p = os.path.join(ROOT, 'w', slug, 'index.html')
    if not os.path.exists(p):
        return ''
    s = open(p, encoding='utf-8').read()
    m = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', m.group(1)))).strip() if m else ''


def hubs(root):
    return sorted(set(glob.glob(os.path.join(root, 'g', '**', 'index.html'), recursive=True) +
                      glob.glob(os.path.join(root, 'assessments', '**', 'index.html'), recursive=True) +
                      glob.glob(os.path.join(root, 'special-needs', '**', 'index.html'), recursive=True) +
                      glob.glob(os.path.join(root, 'bac', '**', 'index.html'), recursive=True)))


def main(argv):
    dry = '--dry' in argv
    # صفحات اتحددت بالاسم: كل كارت نصه مش الـh1 بيتظبط (الكارت اللي لقط نسخة قديمة)
    spacing = '--fix-spacing' in argv
    refresh = set()
    for i, a in enumerate(argv):
        if a == '--refresh-pages' and i + 1 < len(argv):
            refresh = set(argv[i + 1].split(','))
    changed_cards = changed_pages = 0
    for p in hubs(ROOT):
        s = open(p, encoding='utf-8').read()
        cards = CARD.findall(s)
        if not cards:
            continue
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        forced = any(rel.startswith(r.strip('/') + '/') for r in refresh) if refresh else False
        if spacing:
            fixed = 0
            out = []
            last = 0
            for pre, slug, txt, post in cards:
                raw = txt
                new_txt = re.sub(r'(\S)·', r'\1 ·', raw)
                if new_txt != raw:
                    i = s.find(pre, last)
                    j = i + len(pre)
                    out.append(s[last:j])
                    out.append(new_txt)
                    last = j + len(raw)
                    fixed += 1
            if fixed:
                out.append(s[last:])
                if not dry:
                    open(p, 'w', encoding='utf-8').write(''.join(out))
                changed_cards += fixed
                changed_pages += 1
            continue
        txt_of = lambda t: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', t))).strip()
        counts = collections.Counter(txt_of(t) for _, _, t, _ in cards)
        h1s = {slug: h1_of(slug) for _, slug, _, _ in cards}
        # جزء الصف: واحد على كل كروت الصفحة؟ (هب صف) — يتشال من الكارت
        segs = set()
        for v in h1s.values():
            m = GRADE.search(v)
            segs.add(m.group(1).strip() if m else '')
        drop = segs.pop() if len(segs) == 1 else None
        new = {}
        for _, slug, txt, _ in cards:
            cur = txt_of(txt)
            if slug in new or (not forced and counts[cur] < 2):
                continue
            want = h1s[slug]
            if drop:
                want = re.sub(r'\s*—\s*' + re.escape(drop) + r'\s*(?=·|$)', '', want).strip()
                want = re.sub(r'\s*·\s*·', ' ·', want)
                want = re.sub(r'\s*·', ' ·', want)
            new[slug] = want
        # لو لسه فيه تصادم بعد الشيل، ارجع للـh1 كامل
        seen = collections.Counter(new.values())
        for slug, v in list(new.items()):
            if seen[v] > 1:
                new[slug] = h1s[slug]
        if not new:
            continue
        out = []
        last = 0
        n = 0
        for pre, slug, txt, post in cards:
            if slug not in new:
                continue
            i = s.find(pre, last)
            j = i + len(pre)
            out.append(s[last:j])
            out.append(html.escape(new[slug], quote=False))
            last = j + len(txt)
            n += 1
        out.append(s[last:])
        if not dry:
            open(p, 'w', encoding='utf-8').write(''.join(out))
        changed_cards += n
        changed_pages += 1
    print('كروت اتغيّر نصها: %d | صفحات: %d%s' % (changed_cards, changed_pages, ' (dry)' if dry else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
