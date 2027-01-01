#!/usr/bin/env python3
"""gate_paper_file — الملف اللي الصفحة بتقوله هو الملف اللي بتعرضه، ومحدش بيخدم ألف صفحة.

العيب اللي عمل البوابة (٢٨ ديسمبر): ٩٣٨ صفحة الإطار فيها الورقة الصح، و`contentUrl` في
الـJSON-LD فيها `Islamic_Education_Prep1_T1.pdf`. الطالب بياخد الصح، وجوجل بياخد الغلط.
وعيب تاني في نفس القياس: ملف واحد مربوط بـ٩٣٩ صفحة — يعني الربط نفسه وقع على افتراضي.

القواعد (كلها فشل بناء، مش تحذير):
  ١. `contentUrl` = ملف الإطار على نفس الصفحة (لما الاتنين موجودين والإطار مش مبني بجافاسكريبت).
  ٢. مفيش ملف يخدم أكتر من ٥ صفحات.
  ٣. كل صفحة ليها ملف واحد بالظبط (مش صفر ولا اتنين) — بتاعنا أو مستضيف عند الوزارة.
     اللينك اللي جوه صف «المصدر» مش ملف تاني: بيقول الورقة جاية من فين.
  ٤. صفحة عندها ملف بتاعنا ولينك ملف برّه برّه صف «المصدر» = فشل: بنحوّل الطالب
     للوزارة بدل ما ينزّل ملفنا.
  (قاعدة contentUrl = ملف الإطار لسه في السكربت، وبتحرس من أول ما إطار يرجع.)

    python3 scripts/gate_paper_file.py
Exit 0 = كل صفحة بتقول نفس الملف اللي بتعرضه، ومفيش ملف متكرر.
"""
import glob, os, re, sys, urllib.parse
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAX_SHARED = 5
BASE = 'https://emtehanaty.com'
OUR_HOSTS = ('emtehanaty.com', 'www.emtehanaty.com')   # مصدر واحد: ده اللي بيحدد «ملف بتاعنا»


def file_of(html):
    """(الملف اللي الصفحة بتعرضه، ملف الـJSON-LD، هل الإطار مبني بجافاسكريبت)"""
    i = re.search(r'<iframe[^>]*src="([^"]+)"', html)
    c = re.search(r'contentUrl": "([^"]+)"', html)
    shown = None
    js = False
    if i:
        src = i.group(1)
        if "' + url + '" in src or '${' in src:
            js = True
        else:
            m = re.search(r'[?&]url=([^&]+)', src)
            shown = urllib.parse.unquote(m.group(1)) if m else src
    return shown, (c.group(1) if c else None), js


def stem(u):
    """اسم الملف من غير أرقام الصفحات: arabic_page1_1sec.pdf و arabic_page2_1sec.pdf ورقة واحدة."""
    n = os.path.basename(u)
    n = re.sub(r'(page|part|p)[-_]?\d+[-_]?', '', n, flags=re.I)
    return re.sub(r'[-_]?\d+(?=\.)', '', n).lower()


def source_spans(html):
    """أماكن صفوف «المصدر» في الصفحة — اللينك اللي جوه الصف ده بيقول الورقة جاية من فين،
    مش ملف تاني للصفحة. المكان بيتقاس بالـoffset، مش بالرابط: نفس الرابط ممكن يكون
    في الزرار وفي صف المصدر، والزرار هو اللي بيهمني."""
    return [(m.start(), m.end()) for m in re.finditer(r'<tr>.*?</tr>', html, re.S)
            if 'المصدر' in m.group(0)]


def main():
    strict = '--strict' in sys.argv
    mism, shared, multi, nodl = [], defaultdict(list), [], []
    leaks = []
    dead, local_rar, truncated, empty = [], [], [], []
    pages = 0
    for f in sorted(glob.glob(os.path.join(ROOT, 'w', '*', 'index.html'))):
        pid = os.path.basename(os.path.dirname(f))
        html = open(f, encoding='utf-8', errors='replace').read()
        pages += 1
        shown, said, js = file_of(html)
        if shown and said and not js and shown.strip() != said.strip():
            mism.append((pid, said.split('/')[-1], shown.split('/')[-1]))
        if shown:
            shared[shown.strip()].append(pid)
        elif not js:
            nodl.append(pid)
        # لينكات محلية: موجود؟ كامل؟ rar؟
        # اللينك بيتفكّ على أصل الموقع الأول — //moe.gov.eg/... مش محلي، و/viewer?file=...
        # مش اسم ملف. غير كده البوابة بتعدّ روابط الوزارة «ملفات ميتة عندنا».
        local_files = []
        for h in re.findall(r'(?:href|src)="([^"]+)"', html, re.I):
            pr = urllib.parse.urlparse(urllib.parse.urljoin(BASE, h))
            if pr.netloc not in OUR_HOSTS:
                continue
            path = urllib.parse.unquote(pr.path)
            if not re.search(r'\.(pdf|rar|zip|docx?)$', path, re.I):
                continue
            local_files.append(path)
            if path.lower().endswith('.rar'):
                local_rar.append((pid, path))
                continue
            if not os.path.exists(os.path.join(ROOT, path.lstrip('/'))):
                dead.append((pid, path))
                continue
            if path.lower().endswith('.pdf'):
                full = os.path.join(ROOT, path.lstrip('/'))
                size = os.path.getsize(full)
                with open(full, 'rb') as fh:
                    fh.seek(max(0, size - 4096))
                    if b'%%EOF' not in fh.read():
                        truncated.append((pid, path, size))
        any_file = local_files or [h for h in re.findall(r'(?:href|src)="([^"]+)"', html, re.I)
                                  if re.search(r'\.(pdf|rar|zip|docx?)(\?|$)', urllib.parse.urlparse(h).path, re.I)]
        if strict and not shown and not js and not any_file:
            empty.append(pid)
        # ورقة واحدة = ملف واحد، سواء الملف بتاعنا أو مستضيف عند الوزارة. اللينك اللي جوه
        # صف «المصدر» بيقول الورقة جاية من فين، ومش بيتعدّ ملف تاني للصفحة.
        # لينكات جوه <script> مش لينكات الطالب بيشوفها (نص الاحتياطي في الجافاسكريبت)،
        # وبتتمسح بمسافات بنفس الطول عشان أماكن الـoffset تفضل صح.
        visible = re.sub(r'<script[^>]*>.*?</script>',
                         lambda m: ' ' * (m.end() - m.start()), html, flags=re.S)
        spans = source_spans(visible)
        files, ours, outside = set(), set(), set()
        for href in re.finditer(r'href="([^"]+)"', visible):
            h = href.group(1)
            m = re.search(r'[?&]url=([^&]+)', h)
            t = urllib.parse.unquote(m.group(1)) if m else h
            pr = urllib.parse.urlparse(urllib.parse.urljoin(BASE, t))
            path = urllib.parse.unquote(pr.path)
            if not re.search(r'\.(pdf|rar|zip|docx?)$', path, re.I):
                continue
            if pr.netloc in OUR_HOSTS:
                ours.add(path)
                files.add(path)
            elif not any(a <= href.start() < b for a, b in spans):
                outside.add(h)
                files.add(h)
        if len({stem(u) for u in files}) > 1:
            multi.append((pid, len(files)))
        # عندنا الملف، واللينك البرّه مش في صف المصدر = بنحوّل الطالب للوزارة بدل ملفنا.
        if ours and outside:
            leaks.append((pid, sorted(outside)[0]))
    for u, ids in shared.items():
        if len(ids) > MAX_SHARED:
            shared[u] = ids
    # ٤. كل لينك ملف محلي لازم يكون ملف موجود على الشجرة (لينك ميت = ٤٠٤ للطالب).
    # ٥. مفيش rar مستضاف عندنا — قاعدة المكتب: مفيش rar على سيرفرنا.
    # ٦+٧ (--strict، لسه مش مربوط: ٧ صفحات معروفة): صفحة ورقة لازم لينك، والملف لازم يكون كامل.
    big = {u: ids for u, ids in shared.items() if len(ids) > MAX_SHARED}
    for pid, said, shown in mism[:20]:
        print('  FAIL %s — contentUrl: %s · الإطار: %s' % (pid, said, shown), file=sys.stderr)
    for u, ids in sorted(big.items(), key=lambda x: -len(x[1]))[:5]:
        print('  FAIL ملف واحد بيخدم %d صفحة: %s — %s' % (len(ids), u.split('/')[-1], ', '.join(ids[:4])), file=sys.stderr)
    for pid, n in multi[:10]:
        print('  FAIL %s — %d ملفات على الصفحة' % (pid, n), file=sys.stderr)
    for pid, u in leaks[:10]:
        print('  FAIL %s — عندنا الملف ودوّر الطالب برّه: %s' % (pid, u.split('/')[-1]), file=sys.stderr)
    for pid, path in dead[:20]:
        print('  FAIL %s — لينك محلي ملفه مش موجود: %s' % (pid, path), file=sys.stderr)
    for pid, path in local_rar[:20]:
        print('  FAIL %s — rar مستضاف عندنا: %s' % (pid, path), file=sys.stderr)
    for pid, path, size in truncated[:20]:
        print('  FAIL %s — ملف مقطوع (%d بايت، مفيش %%%%EOF): %s' % (pid, size, path), file=sys.stderr)
    for pid in empty[:20]:
        print('  FAIL %s — صفحة ورقة مفيهاش إطار ولا لينك ملف' % pid, file=sys.stderr)
    if dead or local_rar or truncated:
        print('FAIL: %d لينك محلي ميت · %d rar محلي · %d ملف مقطوع'
              % (len(dead), len(local_rar), len(truncated)), file=sys.stderr)
        return 1
    if strict and empty:
        print('FAIL(strict): %d صفحة ورقة مفيهاش إطار ولا لينك ملف — متتنشرش' % len(empty), file=sys.stderr)
        return 1
    if mism or big or multi or leaks:
        print('FAIL: %d صفحة بتقول ملف غير اللي بتعرضه · %d ملف بيخدم أكتر من %d صفحات · %d صفحة فيها أكتر من ملف · %d صفحة عندها ملف وبتودّي برّه'
              % (len(mism), len(big), MAX_SHARED, len(multi), len(leaks)), file=sys.stderr)
        return 1
    print('OK: %d صفحة، كل واحدة بتقول الملف اللي بتعرضه، ومفيش ملف بيخدم أكتر من %d صفحات' % (pages, MAX_SHARED))
    return 0


if __name__ == '__main__':
    sys.exit(main())
