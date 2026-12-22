#!/usr/bin/env python3
"""بوابة العناوين: تمنع عنوان بيتكلم بلغة مش موجودة.

تلات عيوب ظهرت في عناوين الموقع في يوم واحد، وكلهم من نفس العيلة — نص اتجمّع أو اتقص
من غير ما حد يبص عليه:

  1. كلمتين عربيتين ملزوقتين: «الاوليالألمانية»، «الاوليالإنجليزية».
  2. قوس اتفتح وقفل في مكان تاني (أو مقفلش): «الكيمياء (ب — الصف الثاني».
  3. رقم ملزوق بحرف: «عربية 2اولى ثانوى».

الفحص اللي لقاهم كان بحث يدوي في قايمة كلمات. البحث اليدوي بيتنسي، والبواية لأ.
البواية دي بتقرا <title> و<h1> في كل صفحة، وبتفشل لو أي واحد من التلاتة أكبر من صفر.

    python3 scripts/gate_title_glue.py <dir>     # dist أو الشجرة

exit 0 لو التلاتة صفر، 1 لو فيه حاجة.
"""
import glob, os, re, sys

AR = '\u0621-\u064A'
# كلمة عربية أطول من ٥ حروف وبتتقسم لكلمتين معروفتين = كلمتين ملزوقتين. القايمة دي
# الكلمات اللي بتتكرر في الموقع، مش قاموس عربي كامل: اللي بيهمنا إن الاتنين يكونوا
# كلمتين الموقع بيستخدمهم، لأن الغلطة بتحصل بين كلمتين من عنوان، مش بين كلمة ونادرة.
COMMON = {
    'اللغة', 'الاولي', 'الأولى', 'الثانية', 'الثانيه', 'الاجنبية', 'الأجنبية',
    'الإنجليزية', 'الإنجليزية', 'الفرنسية', 'الألمانية', 'الإيطالية', 'الإسبانية',
    'الكيمياء', 'الفيزياء', 'الأحياء', 'الاحياء', 'الرياضيات', 'الجيولوجيا',
    'الجغرافيا', 'التاريخ', 'الفلسفة', 'المنطق', 'النفس', 'الاجتماع',
    'التربية', 'الدينية', 'الإسلامية', 'المسيحية', 'الوطنية', 'العربية',
    'نموذج', 'استرشادي', 'امتحان', 'ورقة', 'كتاب', 'الطالب', 'اجابه', 'إجابة',
    'الصف', 'الثاني', 'الثالث', 'الرابع', 'الخامس', 'السادس', 'الابتدائي',
    'الإعدادي', 'الثانوي', 'الدمج', 'شلل', 'دماغي', 'ضعاف', 'السمع', 'كفيف',
    'مكفوفين', 'بالانجليزية', 'بالفرنسية', 'بالالمانية', 'بالألمانية', 'الكيمياء',
}


def blocks(path):
    s = open(path, encoding='utf-8', errors='ignore').read()
    out = []
    for m in re.finditer(r'<title>(.*?)</title>', s, re.S):
        out.append(('title', re.sub('<[^>]+>', ' ', m.group(1))))
    for m in re.finditer(r'<h1[^>]*>(.*?)</h1>', s, re.S):
        out.append(('h1', re.sub('<[^>]+>', ' ', m.group(1))))
    return out


def glued_arabic(text):
    """كلمتين عربيتين ملزوقتين: القسمة بتطلع كلمتين الموقع بيستخدمهم الاتنين."""
    hits = []
    for w in re.findall('[%s]{6,}' % AR, text):
        for i in range(3, len(w) - 2):
            a, b = w[:i], w[i:]
            if a in COMMON and b in COMMON:
                hits.append(w)
                break
    return hits


def main(root):
    pages = [p for p in glob.glob(os.path.join(root, '**', 'index.html'), recursive=True)
             if os.sep + 'dist' + os.sep not in p]
    if not pages:
        print('FAIL  no pages under %s — a gate that cannot run is not a pass' % root)
        return 2
    glued, unbalanced, digit = [], [], []
    for p in pages:
        for field, text in blocks(p):
            g = glued_arabic(text)
            if g:
                glued.append((p, field, g[0]))
            if text.count('(') != text.count(')'):
                unbalanced.append((p, field, text.strip()[:70]))
            if re.search('[0-9\u0660-\u0669][%s]|[%s][0-9\u0660-\u0669]' % (AR, AR), text):
                digit.append((p, field, text.strip()[:70]))
    total = len(glued) + len(unbalanced) + len(digit)
    if total:
        for p, f, t in glued[:10]:
            print('FAIL  %s %s: كلمتين ملزوقتين «%s»' % (p, f, t))
        for p, f, t in unbalanced[:10]:
            print('FAIL  %s %s: قوس مش متوازن — %s' % (p, f, t))
        for p, f, t in digit[:10]:
            print('FAIL  %s %s: رقم ملزوق بحرف — %s' % (p, f, t))
        print('\n%d titles are not clean language (%d glued, %d unbalanced parentheses, %d digit-glued).'
              % (total, len(glued), len(unbalanced), len(digit)))
        print('Nothing was deployed.')
        return 1
    print('OK: %d pages — no glued words, no unbalanced parentheses, no digit stuck to a letter' % len(pages))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
