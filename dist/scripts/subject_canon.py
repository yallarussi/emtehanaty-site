#!/usr/bin/env python3
"""مقارنة المادة بالمعنى مش بالحروف.

«أحياء» و«احياء» مادة واحدة. «فيزياء (إنجليزي)» و«فيزياء (بالانجليزية)» مادة
واحدة. «الصف الأول الثانوي 2020-2021» مش جزء من المادة. الفرق الحقيقي بس هو
اللي لازم البوابة تفشل عنده.
"""
import re

GRADE = (r'(?:الصف\s+)?(?:الأول|الثاني|الثالث|الرابع|الخامس|السادس)\s*'
         r'(?:الابتدائي|الإعدادي|الثانوي|الاعدادي|الثانوى)')

LANG = [
    ('EN', r'(?:إنجليزي|انجليزي|الإنجليزية|الانجليزية|إنجليزية|انجليزية|بالانجليزية|بالإنجليزية|انجلش|إنجليزى)'),
    ('FR', r'(?:فرنسي|الفرنسية|بالفرنسية|فرنساوى|فرنساوي)'),
    ('DE', r'(?:ألماني|الالمانية|الألمانية|بالألمانية|بالالمانية)'),
    ('IT', r'(?:إيطالي|الايطالية|الإيطالية)'),
    ('ES', r'(?:إسباني|الاسبانية|الإسبانية)'),
    ('ZH', r'(?:الصينية|صيني)'),
    ('TR', r'(?:التركية|تركي)'),
    ('AR', r'(?:عربي|العربية)'),
]


def arnorm(t):
    t = re.sub(r'[\u064B-\u0652\u0670\u0640]', '', t)
    for a, b in (('أ', 'ا'), ('إ', 'ا'), ('آ', 'ا'), ('ٱ', 'ا'), ('ة', 'ه'),
                 ('ى', 'ي'), ('ئ', 'ي'), ('ؤ', 'و')):
        t = t.replace(a, b)
    out = []
    for w in t.split():
        if w == 'و':
            continue
        if w.startswith('و') and len(w) > 4:
            w = w[1:]
        if w.startswith('بال') and len(w) > 5:
            w = w[3:]
        elif w.startswith('ال') and len(w) > 4:
            w = w[2:]
        elif w.startswith('لل') and len(w) > 4:
            w = w[2:]
        out.append(w)
    return tuple(out)


def canon(s):
    """(كلمات المادة, وسوم اللغة) — الاتنين لازم يتقارنوا."""
    s = re.sub(r'[\u2010-\u2015\-]', ' ', s or '')
    s = re.sub(r'\b(?:19|20)\d\d\s*/\s*(?:19|20)?\d\d\b', ' ', s)
    s = re.sub(r'\b(?:19|20)\d\d\b', ' ', s)
    s = re.sub(GRADE, ' ', s)
    s = re.sub(r'لغة\s+أجنبية\s+(?:أولى|ثانية|اولي|ثانيه)', ' ', s)
    s = re.sub(r'لغة\s+(?:أولى|ثانية|اولي|ثانيه)', ' ', s)
    tags = []
    for tag, pat in LANG:
        if re.search(pat, s):
            tags.append(tag)
            s = re.sub(pat, ' ', s)
    s = re.sub(r'[()\[\]{}·|/,:؛;.،…«»"\'’\-–—]', ' ', s)
    s = re.sub(r'\b(?:باللغة|اللغة|لغة)\b', ' ', s)
    return arnorm(s), tuple(sorted(tags))


def same(a, b):
    return canon(a) == canon(b)


def contains(hay, needle):
    """نص «hay» بيحمل مادة «needle» جوّاه؟"""
    hb, ht = canon(hay)
    nb, nt = canon(needle)
    if nt and not set(nt) <= set(ht):
        return False
    if not nb:
        return True
    return all(t in hb for t in nb)
