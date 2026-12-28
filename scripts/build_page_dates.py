#!/usr/bin/env python3
"""build_page_dates — تاريخ أول ظهور وتاريخ آخر تغيير لكل صفحة، من git نفسه.

المشكلة اللي عملت السكربت: `sitemap.xml` كان فيه ٣٢٤٦ رابط وكل `lastmod` فيهم
بنفس الثانية — وقت البناء. يعني كل بناء بيقول لجوجل إن الموقع كله اتغيّر في نفس
اللحظة، فالـlastmod بقى بلا معنى، ومفيش صفحة واحدة فيها تاريخ نشر.

القاعدة: تاريخ حقيقي من git أو مفيش تاريخ. ممنوع وقت البناء.
  * first = أول كوميت فيه المسار (أول ظهور للرابط).
  * last  = آخر كوميت لمس الملف.

المصدر: `git log --diff-filter=AMR --name-only` مرة واحدة (مش git log لكل ملف —
٣٢٤٧ ملف × subprocess = دقايق). المستودع لازم يكون كامل التاريخ (fetch-depth: 0)،
وإلا كل ملف هيرجع كوميت واحد = تاريخ البناء، وده بالظبط العيب اللي بنصلحه.

    python3 scripts/build_page_dates.py
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'data/page-dates.json')


def main():
    try:
        depth = subprocess.run(['git', '-C', ROOT, 'rev-list', '--count', 'HEAD'],
                               capture_output=True, text=True, check=True).stdout.strip()
    except Exception as e:
        print('FAIL: مش قادر أقرا تاريخ git (%s)' % e, file=sys.stderr)
        return 1
    shallow = os.path.exists(os.path.join(ROOT, '.git/shallow'))
    if shallow:
        # مستودع ضحل: كل ملف هيرجع كوميت واحد. التاريخ الناتج كدب، فبنرفض.
        print('FAIL: المستودع shallow — التاريخ هيكون وقت البناء. محتاج fetch-depth: 0', file=sys.stderr)
        return 1
    out = subprocess.run(['git', '-C', ROOT, 'log', '--format=%x00%cI', '--name-only',
                          '--diff-filter=AMR'], capture_output=True, text=True)
    if out.returncode != 0:
        print('FAIL: git log فشل: %s' % out.stderr.strip()[:200], file=sys.stderr)
        return 1
    first, last, cur = {}, {}, None
    for line in out.stdout.splitlines():
        if line.startswith('\x00'):
            cur = line[1:].strip()
            continue
        p = line.strip()
        if not p or not cur or not p.endswith('.html'):
            continue
        d = cur[:10]
        if p not in first or d < first[p]:
            first[p] = d
        if p not in last or d > last[p]:
            last[p] = d
    if not first:
        print('FAIL: مفيش ولا مسار .html في تاريخ git', file=sys.stderr)
        return 1
    dates = {p: {'first': first[p], 'last': last.get(p, first[p])} for p in sorted(first)}
    json.dump({'source': 'git log --diff-filter=AMR --name-only (%s commits)' % depth,
               'paths': dates}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    tree = 0
    for dp, dirs, fn in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ('.git', 'dist', 'node_modules', 'scripts')]
        tree += sum(1 for f in fn if f.endswith('.html'))
    print(json.dumps({'paths': len(dates), 'tree_html': tree,
                      'earliest': min(first.values()), 'latest': max(first.values())}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
