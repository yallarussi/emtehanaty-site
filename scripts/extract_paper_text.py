#!/usr/bin/env python3
"""يستخرج نص الورقة من ملفها المستضاف عندنا ويحفظه في data/paper-text/<slug>.json.

الصفحات دي بتتقري في البحث كقوالب رقيقة: ٢٥٤–٤٣٣ كلمة، مفيش صور، ومفيش نص للورقة
نفسها — المحتوى كله ورا لينك PDF. النص هنا هو المادة اللي بتتحوّل محتوى في الصفحة.

النطاق: ملفاتنا المستضافة فقط (`/files/…`). ملفات طرف تالت مبتتنزّلش ومبتتلمسش.

    python3 scripts/extract_paper_text.py [--limit N] [--only slug1,slug2]
"""
import glob, hashlib, json, os, re, subprocess, sys

OUT = 'data/paper-text'


def pages():
    out = []
    for f in sorted(glob.glob('w/*/index.html')):
        s = open(f, encoding='utf-8', errors='replace').read()
        m = re.search(r'href="(/files/[^"]+\.pdf)"', s)
        if m:
            out.append((f.split('/')[1], m.group(1)))
    return out


def clean(t):
    t = t.replace('\f', '\n')
    lines = []
    for ln in t.split('\n'):
        ln = re.sub(r'[ \t]+', ' ', ln).strip()
        if ln:
            lines.append(ln)
    # سطور متكررة بلا معنى (ترويسات الصفحات) بتتشال لو اتكررت أكتر من ٣ مرات
    seen = {}
    for ln in lines:
        seen[ln] = seen.get(ln, 0) + 1
    lines = [ln for ln in lines if seen[ln] < 4 or len(ln) > 60]
    return '\n'.join(lines)


def main(argv):
    limit = None
    only = None
    for i, a in enumerate(argv):
        if a == '--limit' and i + 1 < len(argv):
            limit = int(argv[i + 1])
        if a == '--only' and i + 1 < len(argv):
            only = set(argv[i + 1].split(','))
    os.makedirs(OUT, exist_ok=True)
    done = 0
    empty = 0
    skipped = 0
    for slug, path in pages():
        if only and slug not in only:
            continue
        dst = os.path.join(OUT, slug + '.json')
        if os.path.exists(dst):
            skipped += 1
            continue
        if limit is not None and done + empty >= limit:
            break
        tmp = '/tmp/pt_%s.pdf' % slug
        r = subprocess.run(['curl', '-sL', '--max-time', '60', '-o', tmp,
                            'https://emtehanaty.com' + path], capture_output=True)
        txt = ''
        if os.path.exists(tmp) and os.path.getsize(tmp) > 2000:
            p = subprocess.run(['pdftotext', '-q', tmp, '-'], capture_output=True, text=True)
            txt = clean(p.stdout or '')
        try:
            os.remove(tmp)
        except OSError:
            pass
        body = re.sub(r'\s+', '', txt)
        if len(body) < 200:
            empty += 1
            json.dump({'slug': slug, 'path': path, 'chars': len(body), 'text': '',
                       'note': 'مفيش طبقة نص — سكان'},
                      open(dst, 'w', encoding='utf-8'), ensure_ascii=False)
        else:
            done += 1
            json.dump({'slug': slug, 'path': path, 'chars': len(body),
                       'sha': hashlib.sha256(body.encode()).hexdigest()[:16],
                       'text': txt}, open(dst, 'w', encoding='utf-8'), ensure_ascii=False)
    print('بنص: %d | من غير نص: %d | متخطّي (متسجّل قبل كده): %d' % (done, empty, skipped))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
