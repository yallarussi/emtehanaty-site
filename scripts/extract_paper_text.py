#!/usr/bin/env python3
"""يستخرج نص الورقة من ملفها المستضاف عندنا ويحفظه في data/paper-text/<slug>.json.

الصفحات دي بتتقري في البحث كقوالب رقيقة: ٢٥٤–٤٣٣ كلمة، مفيش صور، ومفيش نص للورقة
نفسها — المحتوى كله ورا لينك PDF. النص هنا هو المادة اللي بتتحوّل محتوى في الصفحة.

النطاق: ملفاتنا المستضافة فقط (`/files/…`). ملفات طرف تالت مبتتنزّلش ومبتتلمسش.

بيسجّل كمان `file_sha256` و`file_bytes` لكل ملف: البوابة بتقارن بصمة الملف نفسه،
مش النص المستخرج. نص واحد لملفين مختلفين حاجة عادية (الوزارة بتنشر نفس الأسئلة في
طبعتين)، فمقارنة النص بتفشّل على محتوى سليم.

    python3 scripts/extract_paper_text.py [--limit N] [--only slug1,slug2]
    python3 scripts/extract_paper_text.py --backfill   # يضيف البصمة للسجلات القديمة
"""
import glob, hashlib, json, os, re, subprocess, sys

OUT = 'data/paper-text'


def fingerprint(path):
    """بصمة الملف وحجمه — من نسختنا في الريبو لو موجودة، وإلا من الملف اللي اتنزّل."""
    local = path.lstrip('/')
    if os.path.exists(local):
        b = open(local, 'rb').read()
    elif os.path.exists('/tmp/pt_last.pdf'):
        b = open('/tmp/pt_last.pdf', 'rb').read()
    else:
        return None, None
    return hashlib.sha256(b).hexdigest(), len(b)


def pages():
    """صفحة → مسار ملفها المستضاف عندنا.

    الأولوية للينك `/files/` اللي في الصفحة نفسها. الصفحة اللي بتوصل للوزارة مباشرة
    (وملفها عندنا في الميرور) بتاخد مسار نسختنا من `data/mirror-map.json` — برضه
    ملفنا، مش ملف حد تاني. اللي مش عندنا خالص مبيتلمسش.
    """
    out = []
    for f in sorted(glob.glob('w/*/index.html')):
        slug = f.split('/')[1]
        s = open(f, encoding='utf-8', errors='replace').read()
        m = re.search(r'href="(/files/[^"]+\.pdf)"', s)
        if m:
            out.append((slug, m.group(1)))
            continue
        e = mirror().get(slug)
        if e and e.get('mirrored') and e.get('path') and os.path.exists(e['path'].lstrip('/')):
            out.append((slug, e['path']))
    return out


def mirror():
    p = 'data/mirror-map.json'
    if not os.path.exists(p):
        return {}
    d = json.load(open(p, encoding='utf-8'))
    return {x['page'].strip('/').split('/')[-1]: x for x in d.get('files', [])}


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


def backfill():
    """يضيف file_sha256/file_bytes للسجلات اللي اتكتبت قبل وجود الحقلين."""
    n = 0
    miss = []
    for f in sorted(glob.glob(os.path.join(OUT, '*.json'))):
        d = json.load(open(f, encoding='utf-8'))
        if d.get('file_sha256') and d.get('file_bytes'):
            continue
        sha, size = fingerprint(d['path'])
        if not sha:
            miss.append(d['slug'])
            continue
        d['file_sha256'] = sha
        d['file_bytes'] = size
        json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False)
        n += 1
    print('اتضافتبصمة لـ%d سجل | ملف مش موجود عندنا: %d' % (n, len(miss)))
    for m in miss[:10]:
        print('  ', m)
    return 0


def main(argv):
    if '--backfill' in argv:
        return backfill()
    limit = None
    only = None
    for i, a in enumerate(argv):
        if a == '--limit' and i + 1 < len(argv):
            limit = int(argv[i + 1])
        if a == '--only' and i + 1 < len(argv):
            only = set(argv[i + 1].split(','))
    inc = set()
    ip = 'data/incomplete-files.json'
    if os.path.exists(ip):
        inc = {x['slug'] for x in json.load(open(ip, encoding='utf-8'))['files']}
    os.makedirs(OUT, exist_ok=True)
    done = 0
    empty = 0
    skipped = 0
    for slug, path in pages():
        if only and slug not in only:
            continue
        if slug in inc:
            # مقطوع عند ١ ميجا ومفيش نسخة كاملة: بلوك «سكان» هنا كذب، والصفحة بتحوّل
            # للوزارة أصلاً. التسجيل بيتخطّى لحد ما تيجي نسخة كاملة.
            skipped += 1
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
        sha, size = fingerprint(path)
        try:
            os.remove(tmp)
        except OSError:
            pass
        body = re.sub(r'\s+', '', txt)
        if len(body) < 200:
            empty += 1
            json.dump({'slug': slug, 'path': path, 'chars': len(body), 'text': '',
                       'file_sha256': sha, 'file_bytes': size,
                       'note': 'مفيش طبقة نص — سكان'},
                      open(dst, 'w', encoding='utf-8'), ensure_ascii=False)
        else:
            done += 1
            json.dump({'slug': slug, 'path': path, 'chars': len(body),
                       'sha': hashlib.sha256(body.encode()).hexdigest()[:16],
                       'file_sha256': sha, 'file_bytes': size,
                       'text': txt}, open(dst, 'w', encoding='utf-8'), ensure_ascii=False)
    print('بنص: %d | من غير نص: %d | متخطّي (متسجّل قبل كده): %d' % (done, empty, skipped))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
