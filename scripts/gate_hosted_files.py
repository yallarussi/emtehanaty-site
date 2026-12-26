#!/usr/bin/env python3
"""ملف على مضيف بيرفض سيرفرنا لازم يتستضاف عندنا.

القاعدة: مضيف الوزارة (*.blob.core.windows.net) بيفضل زي ما هو. أي مضيف تاني —
زي moe.gov.eg اللي بيرجّع 403 لسيرفرنا — لازم الملف يتنزّل ويتستضاف عندنا
(/files/)، لأن الصفحة ممكن تبقى فاضية عند الزائر ومحدش يعرف.

    python3 scripts/gate_hosted_files.py <site-dir> [--paths FILE]
    python3 scripts/gate_hosted_files.py <site-dir> --report   # صورة الموقع كله
"""
import glob, json, os, re, sys

PDF = re.compile(r'(?:href|src|content)="(https?://[^"]+?\.pdf)"', re.I)
OK_HOST = re.compile(r'(\.blob\.core\.windows\.net|^(www\.)?emtehanaty\.com)$')
EXEMPT = set()
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hosted-exempt.txt')
if os.path.exists(_p):
    EXEMPT = {l.split()[0] for l in open(_p, encoding='utf-8') if l.strip() and not l.startswith('#')}
# الصفحات اللي ملفها مش موجود في أي أرشيف: سجلها في data/unarchived.json
# (pid + العناوين اللي اتجربت + السبب). الاستثناء بيتقرا من السجل ده نفسه،
# فمفيش قائمة يدوية بتخفي حاجة، والعدد بيتطبع كل تشغيل.
_un = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'unarchived.json')
if os.path.exists(_un):
    for _r in json.load(open(_un, encoding='utf-8')):
        if _r.get('pid'):
            EXEMPT.add(_r['pid'])


def pages(root, paths_file):
    if paths_file:
        for line in open(paths_file, encoding='utf-8'):
            p = line.strip().strip('/')
            if p:
                yield os.path.join(root, p, 'index.html')
    else:
        yield from sorted(glob.glob(os.path.join(root, 'w', '*', 'index.html')))


def main(root):
    args = sys.argv[2:]
    paths_file = None
    report = '--report' in args
    if '--paths' in args:
        paths_file = args[args.index('--paths') + 1]
    bad, hosts = [], {}
    for f in pages(root, paths_file):
        if not os.path.exists(f):
            bad.append((f, 'MISSING PAGE'))
            continue
        s = open(f, encoding='utf-8').read()
        # سطر «المصدر» لينك خارجي مقصود: بيشاور على الأصل، مش على الملف اللي بيتعرض
        s = re.sub(r'<th>المصدر</th>\s*<td>.*?</td>', '', s, flags=re.S)
        pid = os.path.basename(os.path.dirname(f))
        if pid in EXEMPT:
            continue
        for m in PDF.finditer(s):
            h = m.group(1).split('/')[2]
            if OK_HOST.search(h):
                continue
            hosts[h] = hosts.get(h, 0) + 1
            bad.append((os.path.basename(os.path.dirname(f)), h))
    if not bad:
        print('OK: كل ملف على مضيف الوزارة أو على ملفاتنا')
        return 0
    pages_hit = len({pid for pid, _ in bad})
    print('%s: %d link(s) on %d page(s) point at a host that is not a ministry blob'
          % ('REPORT' if report else 'FAIL', len(bad), pages_hit))
    for h, c in sorted(hosts.items(), key=lambda x: -x[1]):
        print('  %-42s %d' % (h, c))
    if EXEMPT:
        _ex = sorted(EXEMPT)
        print('  exempt (no copy exists anywhere): %d — %s%s'
              % (len(_ex), ', '.join(_ex[:5]), ' …' if len(_ex) > 5 else ''))
    for pid, h in bad[:4]:
        print('   e.g.', pid, h)
    return 0 if report else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
