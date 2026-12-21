#!/usr/bin/env python3
"""يفشل النشر لو أي صفحة بتحيل على هوست بيرجع ٤٠٣.

moeadminportal.moe.gov.eg بيرجع 403 للبريوزر ولـcurl، ونفس الـfile-id شغال على
moe.gov.eg/media/<id>/. التلات صفحات اللي كانت بتحيل عليه كان زرار «افتح الملف»
فيها بيفتح صفحة خطأ. القايمة دي بتكبر كل ما هوست يموت، والفحص بيمنع رجوعه.
"""
import os, sys, glob

root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
DEAD = ['moeadminportal.moe.gov.eg']
SKIP = {'.git', 'dist', 'docs', 'scripts', '.github'}

hits = []
pages = 0
for f in glob.glob(os.path.join(root, '**', '*.html'), recursive=True):
    rel = os.path.relpath(f, root).replace(os.sep, '/')
    if rel.split('/')[0] in SKIP:
        continue
    pages += 1
    t = open(f, encoding='utf-8', errors='replace').read()
    for host in DEAD:
        if host in t:
            hits.append('%s: %d x %s' % (rel, t.count(host), host))
print('pages checked: %d | pages pointing at a dead host: %d' % (pages, len(hits)))
for h in hits[:20]:
    print('  -', h)
if hits:
    print('FAIL: a page sends its reader to a host that answers 403')
    sys.exit(1)
print('OK: no page points at a dead host')
