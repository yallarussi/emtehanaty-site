#!/usr/bin/env python3
"""المادة في العنوان = المادة في الـbreadcrumb = المادة في فهرس البحث.

تلات حقول على نفس الصفحة لازم يقولوا نفس الحاجة. لو اختلفوا، الصفحة بتقول
للزائر حاجة وللبحث حاجة تانية، وده تناقض داخلي مش مسألة رأي.

    python3 scripts/gate_subject_consistency.py <site-dir>
"""
import json, os, re, sys, html


GRADE = r'(?:الصف\s+)?(?:الأول|الثاني|الثالث|الرابع|الخامس|السادس)\s*(?:الابتدائي|الإعدادي|الثانوي|الاعدادي|الثانوى)'


def clean(s):
    """الفرق اللي مش فرق مادة: الشرطة · الصف · السنة · «باللغة X» · «لغة أجنبية أولى/ثانية»."""
    s = re.sub(r'[\u2010-\u2015\-]', ' ', html.unescape(s or ''))
    s = re.sub(r'\b(?:19|20)\d\d\s*/\s*(?:19|20)?\d\d\b', ' ', s)
    s = re.sub(r'\b(?:19|20)\d\d\b', ' ', s)
    s = re.sub(GRADE, ' ', s)
    s = re.sub(r'لغة\s+أجنبية\s+(?:أولى|ثانية|اولي|ثانيه)', ' ', s)
    s = re.sub(r'لغة\s+(?:أولى|ثانية|اولي|ثانيه)', ' ', s)
    s = re.sub(r'باللغة\s+\S+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def title_subject(title):
    t = re.sub(r'\s*\|\s*امتحاناتي\s*$', '', title).strip()
    if '·' in t:
        return clean(t.rsplit('·', 1)[1])
    if ' — ' in t:
        return clean(t.split(' — ', 1)[0])
    return ''


def main(root):
    idx = {}
    try:
        for e in json.load(open(os.path.join(root, 'assets/data/search-index.json'), encoding='utf-8')):
            idx[e.get('p', '')] = clean(e.get('s', ''))
    except OSError:
        pass
    bad = []
    for d in sorted(os.listdir(os.path.join(root, 'w'))):
        p = os.path.join(root, 'w', d, 'index.html')
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf-8').read()
        t = re.search(r'<title>(.*?)</title>', s, re.S)
        crumbs = re.findall(r'<div class="crumbs2">(.*?)</div>', s, re.S)
        bc = ''
        if crumbs:
            links = re.findall(r'<a[^>]*>(.*?)</a>', crumbs[0], re.S)
            if links:
                bc = clean(re.sub('<[^>]+>', '', links[-1]))
        ts = title_subject(clean(t.group(1))) if t else ''
        isub = idx.get('/w/%s/' % d, '')
        reasons = []
        if bc and isub and bc != isub:
            reasons.append('breadcrumb "%s" != index "%s"' % (bc, isub))
        if bc and ts and bc not in ts and ts not in bc:
            reasons.append('breadcrumb "%s" != title "%s"' % (bc, ts))
        if reasons:
            bad.append((d, reasons))
    if bad:
        print('FAIL: %d pages disagree with themselves about the subject' % len(bad))
        for d, r in bad[:10]:
            print('  /w/%s/  %s' % (d, ' | '.join(r)))
        return 1
    print('OK: title, breadcrumb and search index agree on the subject for every paper')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '.'))
