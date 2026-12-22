#!/usr/bin/env python3
"""المادة في الصفحة = المادة في الـbreadcrumb = المادة في فهرس البحث = المادة في العنوان.

صفحة من غير مادة خالص مسموحة (ورقة الوزارة بتسمّي الإعاقة بس)، بشرط إن الفهرس ميفترضش
مادة من عنده. اللي مش مسموح إن الاتنين يختلفوا.

المادة بتيجي من حقل «المادة» في الصفحة، وكل حاجة تانية بتقرا منه:
- فهرس البحث: حقل «s» لازم يساوي المادة.
- الـbreadcrumb: آخر عنصر لازم يقول المادة.
- العنوان: لازم يحمل المادة جوّاه (العنوان بيحمل النوع والصف والمادة واللغة،
  فالمادة مش لازم تكون في خانة واحدة ثابتة — لازم تكون موجودة).

المقارنة بالمعنى مش بالحروف: راجع subject_canon.py.

    python3 scripts/gate_subject_consistency.py <site-dir>
"""
import html, json, os, re, sys

from subject_canon import canon, contains, same


def field_of(s):
    m = re.search(r'<th>المادة</th>\s*<td>(.*?)</td>', s, re.S)
    return re.sub('<[^>]+>', '', m.group(1)).strip() if m else None


def crumb_last(s):
    """آخر عنصر في الـbreadcrumb — نص أو رابط، المهم إنه آخر حاجة."""
    m = re.search(r'<div class="crumbs2">(.*?)</div>', s, re.S)
    if not m:
        return None
    text = re.sub('<[^>]+>', '', m.group(1))
    parts = [p.strip() for p in re.split(r'\s+/\s+', text)]
    parts = [p for p in parts if p]
    return parts[-1] if parts else None


def main(root):
    idx = {}
    try:
        for e in json.load(open(os.path.join(root, 'assets/data/search-index.json'), encoding='utf-8')):
            idx[e.get('p', '')] = e.get('s', '')
    except OSError:
        pass
    bad = {'index': [], 'breadcrumb': [], 'title': []}
    for d in sorted(os.listdir(os.path.join(root, 'w'))):
        p = os.path.join(root, 'w', d, 'index.html')
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf-8').read()
        field = field_of(s)
        if not field:
            # A paper page can have no subject at all: the ministry sheet names only the disability
            # (a «حزمة دمج» bundle with no subject on it). An empty field is honest; what is not
            # allowed is the index inventing a subject the page does not have.
            isub = idx.get('/w/%s/' % d)
            if isub:
                bad['index'].append((d, isub, ''))
            continue
        isub = idx.get('/w/%s/' % d)
        if isub is not None and not same(isub, field):
            bad['index'].append((d, isub, field))
        bc = crumb_last(s)
        if bc and not same(bc, field):
            bad['breadcrumb'].append((d, bc, field))
        t = re.search(r'<title>(.*?)</title>', s, re.S)
        if t:
            title = re.sub(r'\s*\|\s*امتحاناتي\s*$', '', t.group(1))
            if not contains(title, field):
                bad['title'].append((d, title, field))
    total = sum(len(v) for v in bad.values())
    if not total:
        print('OK: المادة واحدة في الصفحة والفهرس والـbreadcrumb والعنوان لكل ورقة')
        return 0
    print('FAIL: %d disagreement(s) about the subject' % total)
    names = {'index': 'فهرس البحث', 'breadcrumb': 'الـbreadcrumb', 'title': 'العنوان'}
    for k in ('index', 'breadcrumb', 'title'):
        if not bad[k]:
            continue
        print('  %s: %d' % (names[k], len(bad[k])))
        for d, got, want in bad[k][:8]:
            print('    /w/%s/  %r != المادة %r' % (d, got[:70], want[:70]))
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '.'))
