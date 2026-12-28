#!/usr/bin/env python3
"""gate_gov_labels — بلوكين بلافتة واحدة على نفس صفحة المحافظة = فشل بناء.

العيب اللي عمل البوابة (٢٨ ديسمبر، القليوبية): الصفحة كان فيها بلوكين لافتتهم
«تغطية صحيفية» — واحد بيوصف كل أيام الامتحان، والتاني بيوصف المواد الأساسية. الطالب
بيقرا سطرين لنفس الصف وميعرفش يفرّق. المكتب قال: لكل بلوك لافتة تخصه.

البوابة بتقرا `data/gov/all-blocks.csv` (المصدر اللي الصفحات بتتبني منه) وبتفشل لو
**نفس الصف** (نفس المحافظة + نفس اللافتة + نفس اسم الصف) جاي من نوعين مصدر مختلفين —
يعني الطالب بيقرا سطرين لنفس الصف تحت نفس اللافتة وميعرفش يفرّق.

مش بنفشل على لافتة واحدة بتغطي صفوف مختلفة (الغربية: «جدول رسمي» فيها صفوف من صورة
ومن مصدر رسمي — دي مش لبس، كل صف ليه اسمه). الفشل على تكرار نفس الصف.

    python3 scripts/gate_gov_labels.py
Exit 0 = مفيش لافتة واحدة بتغطي بلوكين مختلفين.
"""
import csv, os, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CSV = os.path.join(ROOT, 'data', 'gov', 'all-blocks.csv')


def main():
    rows = list(csv.DictReader(open(CSV, encoding='utf-8-sig')))
    kinds = defaultdict(set)
    for r in rows:
        kinds[(r['governorate_slug'], r['label'], r['section_title'])].add(
            (r.get('source_kind') or '').strip())
    bad = [(k, sorted(v)) for k, v in kinds.items() if len(v) > 1]
    for (gov, label, title), ks in bad:
        print('  FAIL %s — «%s» تحت لافتة «%s» جاي من نوعين مصدر (%s)'
              % (gov, title, label, ' · '.join(ks)), file=sys.stderr)
    if bad:
        print('FAIL: %d صف بيتكرر تحت نفس اللافتة بنوعين مصدر' % len(bad), file=sys.stderr)
        return 1
    print('OK: %d محافظة · %d لافتة · مفيش صف بيتكرر تحت نفس اللافتة بنوعين مصدر'
          % (len({r['governorate_slug'] for r in rows}), len({(r['governorate_slug'], r['label']) for r in rows})))
    return 0


if __name__ == '__main__':
    sys.exit(main())
