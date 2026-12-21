#!/usr/bin/env python3
"""ملف على مضيف بيرفض سيرفرنا لازم يتستضاف عندنا.

أي لينك PDF في صفحة ورق لازم يكون على مضيف الوزارة (blob) أو على ملفاتنا
(/files/). أي مضيف تالت — زي moe.gov.eg اللي بيرجّع 403 لسيرفرنا — معناه إن
الصفحة ممكن تبقى فاضية عند الزائر ومحدش يعرف.

    python3 scripts/gate_hosted_files.py <site-dir>
"""
import glob, os, re, sys

BLOB = 'elearnningcontent.blob.core.windows.net'
PDF = re.compile(r'(?:href|src|content)="(https?://[^"]+?\.pdf)"', re.I)


def main(root):
    bad, hosts = [], {}
    for f in sorted(glob.glob(os.path.join(root, 'w', '*', 'index.html'))):
        s = open(f, encoding='utf-8').read()
        for m in PDF.finditer(s):
            u = m.group(1)
            h = u.split('/')[2]
            if h == BLOB:
                continue
            hosts[h] = hosts.get(h, 0) + 1
            bad.append((os.path.basename(os.path.dirname(f)), h))
    if not bad:
        print('OK: كل ملف في صفحات الورق على مضيف الوزارة أو على ملفاتنا')
        return 0
    print('FAIL: %d link(s) on %d page(s) point at a host that is not the ministry blob' % (len(bad), len(bad)))
    for h, c in sorted(hosts.items(), key=lambda x: -x[1]):
        print('  %-40s %d' % (h, c))
    for pid, h in bad[:5]:
        print('   e.g.', pid, h)
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
