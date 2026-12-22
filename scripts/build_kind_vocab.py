#!/usr/bin/env python3
"""قايمة أنواع الملفات تتولّد من البيانات، مش تتكتب بالإيد.

البوابة كانت بتقارن الشيب بقايمة مكتوبة بالإيد، فأي نوع جديد يتولد في البيانات
ويغيب عن القايمة بيعدّي التعارض اللي المفروض البوابة تمسكه. القايمة دلوقتي
بتتقرا من نفس المصدر اللي بيغذّي خانة «نوع الملف»: data/doctype-verified.json.

    python3 scripts/build_kind_vocab.py
"""
import json, os, collections

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(HERE, 'data/doctype-verified.json')
OUT = os.path.join(HERE, 'data/kind-vocab.json')


def main():
    ver = json.load(open(SRC, encoding='utf-8'))
    c = collections.Counter(v for v in ver.values() if v)
    kinds = sorted(c)
    json.dump({'generated_from': 'data/doctype-verified.json', 'kinds': kinds,
               'counts': dict(c)}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('أنواع في القايمة: %d — %s' % (len(kinds), ', '.join(kinds)))


if __name__ == '__main__':
    main()
