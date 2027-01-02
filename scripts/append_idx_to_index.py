#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""كل مجلد /idx/ في الشجرة لازم يكون له مدخل في فهرس البحث.

صفحات sng3s بتتولّد في dist بعد ما الفهرس بيتعمل، ومش في الـsitemap،
فالفهرس كان ناقصها. السكربت ده بيقرا dist بعد التوليد ويضيف الناقص بس.
    python3 scripts/append_idx_to_index.py dist
"""
import glob, html, json, os, re, sys

def main(root='dist'):
    idx_path = os.path.join(root, 'assets/data/search-index.json')
    entries = json.load(open(idx_path, encoding='utf-8'))
    have = {e.get('p') for e in entries if isinstance(e, dict)}
    added = []
    for page in sorted(glob.glob(os.path.join(root, 'idx/*/*/index.html'))):
        url = '/' + os.path.dirname(os.path.relpath(page, root)) + '/'
        if url in have:
            continue
        s = open(page, encoding='utf-8', errors='replace').read()
        t = re.search(r'<title>(.*?)</title>', s, re.S)
        title = html.unescape(re.sub(r'\s+', ' ', t.group(1)).strip()) if t else url
        # نفس قاعدة بوابة الفهرس: لاحقة الموقع مش جزء من العنوان
        title = re.sub(r'\s*\|\s*امتحاناتي\s*$', '', title).strip()
        d = re.search(r'<meta\s+name="description"\s+content="([^"]*)"', s)
        desc = html.unescape(d.group(1)).strip() if d else title
        entries.append({'p': url, 't': title, 'd': desc})
        added.append(url)
    if added:
        json.dump(entries, open(idx_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('اتضاف للفهرس: %d صفحة /idx/' % len(added))
    return added

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'dist')
