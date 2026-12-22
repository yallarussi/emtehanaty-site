#!/usr/bin/env python3
"""يحط «نص الورقة» على الصفحة: نص مستخرج من الملف نفسه، من غير أي تعديل.

    python3 scripts/build_paper_text.py slug1 slug2 ...

قواعد الشيل (حتمية): زخرفة، سطور ترويسة، سطور كلها أرقام ورموز.
الحد: ١٥٠ كلمة بعد الشيل، وإلا مفيش قسم خالص.
"""
import os, re, sys

MARK = '<!-- paper text (extracted) -->'
SKIP_WORDS = ('وزارة', 'نموذج', 'الصف', 'الثانوى', 'الثانوي', 'دور', 'العام الدراسي')
DISCLAIMER = 'النص مستخرج آليًا من الملف، ولو فيه كلمة مش واضحة يبقى ده سببها.'


def extract(path):
    import pypdf
    r = pypdf.PdfReader(path)
    return '\n'.join((p.extract_text() or '') for p in r.pages)


def clean(t):
    out = []
    for line in t.splitlines():
        s = line.strip()
        if not s:
            continue
        if re.fullmatch(r'[=\-_*~·.\s]+', s):          # زخرفة
            continue
        if any(w in s for w in SKIP_WORDS):            # ترويسة
            continue
        if not re.search(r'[\u0600-\u06FFA-Za-z]', s):  # أرقام ورموز بس
            continue
        out.append(re.sub(r'[ \t]+', ' ', s))
    return out


def main(slugs):
    done, skipped = [], []
    for slug in slugs:
        p = f'w/{slug}/index.html'
        pdf = f'files/moe/{slug}.pdf'
        if not (os.path.exists(p) and os.path.exists(pdf)):
            skipped.append((slug, 'no page or no file'))
            continue
        s = open(p, encoding='utf-8').read()
        if MARK in s:
            skipped.append((slug, 'already has text'))
            continue
        try:
            lines = clean(extract(pdf))
        except Exception as e:
            skipped.append((slug, 'unreadable pdf: ' + type(e).__name__))
            continue
        words = sum(len(re.findall(r'\S+', l)) for l in lines)
        if words < 150:
            skipped.append((slug, f'only {words} words'))
            continue
        body = '\n'.join(f'<p>{l}</p>' for l in lines)
        block = (f'{MARK}\n<section class="paper-text">\n<h2>نص الورقة</h2>\n{body}\n'
                 f'<p class="small">{DISCLAIMER}</p>\n</section>\n')
        anchor = '<h2>بيانات الملف</h2>'
        s = s.replace(anchor, block + anchor, 1) if anchor in s else s.replace('</main>', block + '</main>', 1)
        open(p, 'w', encoding='utf-8').write(s)
        done.append((slug, words))
    print('done:', len(done), done)
    print('skipped:', skipped)


if __name__ == '__main__':
    main(sys.argv[1:])
