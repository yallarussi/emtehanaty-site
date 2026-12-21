#!/usr/bin/env python3
"""يحدّد <lastmod> لصفحات اتغيّر محتواها فعلًا في النشر ده.

    python3 scripts/set_lastmod.py sitemap.xml <paths.txt> <timestamp>

التاريخ بييجي من وقت النشر ومن قايمة الصفحات اللي اتغيّر HTML بتاعها — مش من
تاريخ ثابت ومش من تاريخ البناء لكل حاجة. الباقي بيفضل زي ما هو.
"""
import re, sys


def main(xml_path, paths_path, stamp):
    paths = {p.strip() for p in open(paths_path, encoding='utf-8') if p.strip()}
    xml = open(xml_path, encoding='utf-8').read()
    hit = 0

    def one(m):
        nonlocal hit
        loc, rest = m.group(1), m.group(2)
        path = loc.replace('https://emtehanaty.com', '')
        if not path.endswith('/'):
            path += '/'
        if path not in paths:
            return m.group(0)
        hit += 1
        rest = re.sub(r'<lastmod>[^<]*</lastmod>', '', rest)
        return '<url><loc>%s</loc><lastmod>%s</lastmod>%s</url>' % (loc, stamp, rest)

    xml = re.sub(r'<url><loc>([^<]+)</loc>(.*?)</url>', one, xml, flags=re.S)
    open(xml_path, 'w', encoding='utf-8').write(xml)
    print('paths given: %d | updated in sitemap: %d' % (len(paths), hit))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3])
