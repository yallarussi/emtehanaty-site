#!/usr/bin/env python3
"""تقرير عن كل ورقة ملفها على مخزن نقدر نضمّه: هل بتتعرض جوه الموقع ولا لأ.

التحذير مش فشل، وده مقصود: ملف ١٤١ ميجا مش ممكن يتعرض في العارض المدمج، والصفحة
بتقول كده للزائر بصراحة. الفحص بيطبع العدد والسبب عشان الرقم يفضل معروف، وبيفشل
بس لو صفحة على مخزن قابل للتضمين مفيهاش إطار ومش مكتوب عليها السبب.

    python3 scripts/check_embeds.py dist
"""
import os, re, sys, glob

root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
SKIP = {'.git', 'dist', 'docs', 'scripts', '.github'}
STORES = ('blob.core.windows.net',)
LIMIT = 25 * 1000 * 1000   # حد العارض المدمج: فوقه بيرفض الملف (اتجرّب على ٢٥.١ ميجا)

with_iframe = on_demand = without = ministry = 0
unexplained = []
for f in sorted(glob.glob(os.path.join(root, 'w', '*', 'index.html'))):
    t = open(f, encoding='utf-8', errors='replace').read()
    rel = os.path.relpath(f, root).replace(os.sep, '/')
    # الإطار اللي جوه سكربت مش إطار: بيتشال السكربت قبل العد
    body = re.sub(r'<script[^>]*>.*?</script>', '', t, flags=re.S)
    has_if = '<iframe' in body
    has_button = 'id="show-here"' in t
    m = re.search(r'<a class="openbtn" href="([^"]+)"', t) or re.search(r'<iframe[^>]*src="([^"]+)"', t)
    url = m.group(1) if m else ''
    if 'moe.gov.eg' in url:
        ministry += 1
        continue
    if not any(s in url for s in STORES):
        continue
    if has_if:
        with_iframe += 1
    elif has_button:
        on_demand += 1
    else:
        without += 1
        # السبب لازم يكون مكتوب ومقروء: عنوان بانل + شرح تحته. الصياغة مش مهمة،
        # المهم إن الزائر يعرف ليه الملف مش جوّه الصفحة.
        # التفسير بيتقبل بشكلين: بانل قديم (`panel__t` + فقرة) أو سطر الكارت الجديد
        # (`pcard__hint`) — الشرط زي ما هو: نص مقروء ≥٣٠ حرف. الشكل اتغيّر، الشرط لأ.
        panel = re.search(r'<p class="panel__t">(.+?)</p>\s*<p>(.+?)</p>', t, re.S)
        hint = re.search(r'<span class="pcard__hint">(.+?)</span>', t, re.S)
        body = panel.group(2) if panel else (hint.group(1) if hint else '')
        if len(re.sub(r'<[^>]+>', '', body).strip()) < 30:
            unexplained.append(rel)

print('paper pages on a store we can embed: %d | shown straight away: %d | shown when the reader asks: %d | link only: %d'
      % (with_iframe + on_demand + without, with_iframe, on_demand, without))
print('paper pages on the ministry host (mirror work, not this check): %d' % ministry)
for u in unexplained[:20]:
    print('  - %s: on a store, no iframe, and the page does not say why' % u)
if unexplained:
    print('FAIL: %d pages hide the reason they do not embed' % len(unexplained))
    sys.exit(1)
print('OK: every page that cannot embed says why')
