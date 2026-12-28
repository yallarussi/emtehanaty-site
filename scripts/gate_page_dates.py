#!/usr/bin/env python3
"""gate_page_dates — أي تاريخ على صفحة أو في السيتماب لازم يكون تاريخ حقيقي من git.

البوابة بتمنع تلات حالات:
  1. صفحة معاها datePublished مش مطابق لأول ظهور ليها (أو مخترع لصفحة ملهاش تاريخ).
  2. صفحة ليها أول ظهور ومفيش عليها datePublished.
  3. lastmod في السيتماب مش مطابق لآخر كوميت لمس الصفحة — وده اللي كان بيخلّي ٣٢٤٦
     رابط بنفس وقت البناء.

    python3 scripts/gate_page_dates.py dist
Exit 0 = كل تاريخ مطابق للمصدر. 1 = فيه تاريخ مخترع أو وقت بناء.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
LOC = re.compile(r'<loc>([^<]+)</loc>(?:<lastmod>([^<]*)</lastmod>)?')
YEAR = re.compile(r'^(19|20)\d\d$')
sys.path.insert(0, HERE)
from build_published_dates import expected, load  # noqa: E402


def page_value(html):
    for m in LD.finditer(html):
        try:
            obj = json.loads(m.group(1))
        except Exception:
            continue
        if isinstance(obj, dict) and 'datePublished' in obj:
            return str(obj['datePublished'])
    return None


def main(root='dist'):
    dates, years = load()
    if not dates:
        print('FAIL: data/page-dates.json فاضي — الفحص مش هيعدّي من غير مصدر', file=sys.stderr)
        return 1
    missing, wrong, invented, ok = [], [], [], 0
    for dp, dirs, fn in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules')]
        for f in sorted(fn):
            if not f.endswith('.html'):
                continue
            rel = os.path.relpath(os.path.join(dp, f), root).replace(os.sep, '/')
            exp = expected(rel, dates, years)
            got = page_value(open(os.path.join(dp, f), encoding='utf-8', errors='replace').read())
            if exp is None:
                if got is not None:
                    invented.append((rel, got))
                continue
            if got is None:
                missing.append((rel, exp))
            elif got != exp:
                wrong.append((rel, got, exp))
            else:
                ok += 1
    sm = os.path.join(root, 'sitemap.xml')
    if not os.path.isfile(sm):
        print('FAIL: مفيش sitemap.xml في %s' % root, file=sys.stderr)
        return 1
    xml = open(sm, encoding='utf-8').read()
    lm_ok, lm_wrong, lm_absent = 0, [], 0
    for loc, lm in LOC.findall(xml):
        path = re.sub(r'^https?://[^/]+', '', loc).lstrip('/')
        rel = path.rstrip('/') + '/index.html' if path else 'index.html'
        d = dates.get(rel)
        exp = d['last'] if d else None
        if exp is None:
            lm_absent += 1
            if lm:
                lm_wrong.append((path or '/', lm, 'مفيش تاريخ git للصفحة'))
        elif not lm:
            lm_wrong.append((path or '/', '∅', exp))
        elif lm[:10] != exp[:10]:
            lm_wrong.append((path or '/', lm, exp))
        else:
            lm_ok += 1
    for rel, got in invented[:10]:
        print('  FAIL %s — datePublished %s وصفحة ملهاش تاريخ ظهور في git' % (rel, got), file=sys.stderr)
    for rel, exp in missing[:10]:
        print('  FAIL %s — مفيش datePublished والمتوقع %s' % (rel, exp), file=sys.stderr)
    for rel, got, exp in wrong[:10]:
        print('  FAIL %s — datePublished %s والمتوقع %s' % (rel, got, exp), file=sys.stderr)
    for path, got, exp in lm_wrong[:10]:
        print('  FAIL lastmod %s — %s والمتوقع %s' % (path, got, exp), file=sys.stderr)
    if missing or wrong or invented or lm_wrong:
        print('FAIL: %d بلا تاج · %d تاج غلط · %d تاريخ مخترع · %d lastmod غلط'
              % (len(missing), len(wrong), len(invented), len(lm_wrong)), file=sys.stderr)
        return 1
    print(json.dumps({'date_published_ok': ok, 'no_known_first_seen': len(dates) and sum(
        1 for dp, dirs, fn in os.walk(root) for f in fn if f.endswith('.html')) - ok,
        'lastmod_ok': lm_ok, 'lastmod_absent_no_git': lm_absent}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
