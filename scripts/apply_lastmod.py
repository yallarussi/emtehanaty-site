#!/usr/bin/env python3
"""Write <lastmod> into the sitemap, and only from the file of real file dates.

    python3 scripts/apply_lastmod.py sitemap.xml <lastmod.json>

A date we guessed is worse than no date: Google learns to distrust the whole sitemap.
So a URL whose path is not in the map gets no <lastmod> at all — never the build date,
never one date for everything.
"""
import json, re, sys

def main(xml_path, map_path):
    dates = json.load(open(map_path, encoding='utf-8'))
    xml = open(xml_path, encoding='utf-8').read()
    # start from a clean slate so a second run cannot double a tag
    xml = re.sub(r'<lastmod>[^<]*</lastmod>', '', xml)
    used, missing = 0, []
    def one(m):
        nonlocal used
        loc = m.group(1)
        path = loc.replace('https://emtehanaty.com', '')
        if not path.endswith('/'):
            path += '/'
        d = dates.get(path)
        if d:
            used += 1
            return '<url><loc>%s</loc><lastmod>%s</lastmod></url>' % (loc, d)
        return m.group(0)
    xml = re.sub(r'<url><loc>([^<]+)</loc></url>', one, xml)
    open(xml_path, 'w', encoding='utf-8').write(xml)
    print('%s: %d lastmod written from %d known dates, %d URLs left without one'
          % (xml_path, used, len(dates), len(re.findall(r'<url>', xml)) - used))
    return 0 if used == len(dates) else 1

if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2]))
