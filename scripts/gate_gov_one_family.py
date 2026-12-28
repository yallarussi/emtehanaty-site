#!/usr/bin/env python3
"""gate_gov_one_family — محافظة واحدة = صفحة واحدة، في عائلة واحدة.

الخلل اللي عمل البوابة: الغربية والقليوبية كان لكل واحدة صفحتين — `/gov/<slug>/`
و`/dates/gov/<slug>/` — بأرقام وجداول مختلفة، والزائر بيوصل لنسخة منهم حسب الرابط
اللي معاه. الصفحة القديمة اتنقلت (301) لكن مفيش حاجة كانت بتمنع رجوعها.

القاعدة: اسم محافظة ميوصلش لصفحتين في عائلتين مختلفتين. ولو عائلة اتشالت، لازم
`_redirects` يحوّلها 301 للعائلة الباقية.

    python3 scripts/gate_gov_one_family.py dist
Exit 0 = كل محافظة في عائلة واحدة. 1 = فيه تكرار.
"""
import os, re, sys

def pages(root):
    out = []
    for dp, dirs, fn in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules', 'dist')]
        for f in fn:
            if f.endswith('.html'):
                out.append(os.path.relpath(os.path.join(dp, f), root).replace(os.sep, '/'))
    return out

def family(path):
    seg = path.split('/')
    if seg[0] == 'dates' and len(seg) > 1:
        return '/'.join(seg[:2])
    return seg[0]

def main(root='dist'):
    if not os.path.isdir(root):
        print('FAIL: مفيش شجرة في %s' % root, file=sys.stderr); return 1
    slugs = set()
    for fam in ('dates/gov', 'gov'):
        d = os.path.join(root, fam)
        if os.path.isdir(d):
            slugs |= {n for n in os.listdir(d) if os.path.isdir(os.path.join(d, n))}
    if not slugs:
        print('FAIL: مفيش صفحات محافظات في الشجرة — البوابة مشافتش حاجة', file=sys.stderr); return 1
    allp = pages(root)
    bad = []
    for slug in sorted(slugs):
        hits = [p for p in allp if slug in p.split('/')[:-1]]
        fams = {}
        for p in hits:
            fams.setdefault(family(p), []).append(p)
        if len(fams) > 1:
            bad.append((slug, fams))
    # مجلد عائلة قديمة فاضي (الصفحة اتنقلت) لازم يكون ليه 301 — مش مطلوب 301
    # لمحافظة ملهاش مجلد قديم أصلًا.
    red = ''
    for name in ('_redirects', 'netlify.toml', '_headers'):
        for base in (root, os.path.dirname(os.path.abspath(root))):
            f = os.path.join(base, name)
            if os.path.isfile(f):
                red += open(f, encoding='utf-8', errors='replace').read()
    missing = []
    oldfam = os.path.join(root, 'gov')
    if os.path.isdir(oldfam):
        for slug in sorted(os.listdir(oldfam)):
            d = os.path.join(oldfam, slug)
            if not os.path.isdir(d):
                continue
            if os.path.isfile(os.path.join(d, 'index.html')):
                continue
            if not re.search(r'^/gov/%s/\s+\S+\s+301' % re.escape(slug), red, re.M):
                missing.append('/gov/%s/ فاضي ومفيش 301' % slug)
    for slug, fams in bad:
        print('  FAIL %s — %s' % (slug, ' · '.join('%s (%d)' % (f, len(v)) for f, v in sorted(fams.items()))), file=sys.stderr)
    for m in missing:
        print('  FAIL محافظة في عائلة واحدة بس ومفيش 301 للقديمة: %s' % m, file=sys.stderr)
    if bad or missing:
        print('FAIL: %d محافظة في أكتر من عائلة · %d مجلد قديم من غير 301' % (len(bad), len(missing)), file=sys.stderr)
        return 1
    print('{"ok":true,"governorates":%d,"families":{"dates/gov":%d,"gov":%d}}' % (
        len(slugs),
        len([n for n in os.listdir(os.path.join(root, 'dates/gov')) if os.path.isdir(os.path.join(root, 'dates/gov', n))]) if os.path.isdir(os.path.join(root, 'dates/gov')) else 0,
        len([n for n in os.listdir(os.path.join(root, 'gov')) if os.path.isdir(os.path.join(root, 'gov', n))]) if os.path.isdir(os.path.join(root, 'gov')) else 0))
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
