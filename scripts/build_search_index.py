#!/usr/bin/env python3
"""يبني assets/data/search-index.json من الشجرة نفسها.

الفهرس اللي كان في الموقع اتبنى من أرشيف الملفات بس، فصفحات زي نماذج امتحانات
المدارس (٢٢ ورقة) وصفحات ذوي الاحتياجات وصفحات الصفوف كانت لايف ومش موجودة فيه،
والبحث مكانش بيلاقيها. السكربت ده بياخد الأرشيف (pages.json و special-needs.json)
كأدق مصدر، وبعدين يكمّل أي صفحة في السيتماب لسه ناقصة من الـHTML بتاعها هي.

قائمة الاستثناءات مكتوبة هنا بالاسم: صفحات تنقّل/قانونية مالهاش ملف ولا محتوى
يبحث عنه الزائر. أي صفحة تانية في السيتماب لازم تبقى في الفهرس، و
scripts/check_search_index.py بيفشل النشر لو واحدة غابت.
"""
import json, os, re, glob, html, urllib.parse, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib_render
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from grademap import normalize_path  # noqa: E402

ROOT = '.'
OUT = 'assets/data/search-index.json'
SITEMAP = 'sitemap.xml'
EXCEPT = {
    '/',          # صفحة الصفوف: البوابة نفسها
    '/about/',    # عن الموقع
    '/contact/',  # اتصل بنا
    '/rights/',   # حقوق الملفات
    '/dates/',    # مواعيد الامتحانات
    # صفحات فهرس المواد (/idx/<صف>/<مادة>/): تنقّل، مش محتوى. مربوطة من صفحات
    # الصفوف ومن كل ورقة، وموجودة في السيتماب؛ البحث بيرجّع الورقة نفسها.
    '/idx/',
}

# صفحة فهرس القسم: مسارها جزء واحد. نوعها «صفحة …» مش نوع محتوى — صفحة
# /assessments/ مش تقييم، وعدّها جوه القسم بيغلط أرقام القسم.
INDEX_KIND = {
    '/assessments/': 'صفحة تقييمات',
    '/year/': 'صفحة سنة',
    '/en/': 'صفحة',
}

SECTION_KIND = [
    # صفحات مواعيد الصفوف (/dates/g1p/ …): نوعها «صفحة صف». العنوان بيفصل
    # بشرطة وبينتهي بـ«كل المحافظات»، فاشتقاق النوع من آخر جزء في العنوان كان
    # بيحط «كل المحافظات» في خانة النوع.
    ('/dates/', 'صفحة صف'),
    ('/assessments/', 'تقييم أسبوعي'),
    ('/prep/specs/', 'مواصفات الورقة'),
    ('/year/', 'صفحة سنة'),
    ('/en/', 'صفحة'),
    ('/study/', 'دليل الورقة'),
]

GRADE_RX = re.compile(r'/(?:.*-)?(g\d+p|g\d+s|p\d+)(?:/|-)')
YEAR_RX = re.compile(r'(20\d\d)\s*[-–]\s*(20\d\d)')


def clean(s):
    return re.sub(r'\s+', ' ', html.unescape(s or '')).strip()


def page_file(path):
    f = path.strip('/')
    return os.path.join(ROOT, f, 'index.html') if f else os.path.join(ROOT, 'index.html')


def read_page(path):
    try:
        return open(page_file(path), encoding='utf-8', errors='replace').read()
    except OSError:
        return ''


def derive(path):
    """مدخل من الصفحة نفسها لما مفيش أرشيف يوصفه."""
    t = read_page(path)
    m = re.search(r'<title>(.*?)</title>', t, re.S)
    title = clean(m.group(1)).replace('| امتحاناتي', '').strip() if m else path
    title = re.sub(r'\s*\|\s*$', '', title)
    gm = GRADE_RX.search(path)
    grade = gm.group(1) if gm else ''
    ym = YEAR_RX.search(title)
    year = '%s-%s' % ym.groups() if ym else ''
    parts = [clean(x) for x in re.split(r'\s+—\s+', title) if clean(x)]
    subject = parts[0] if len(parts) > 1 else ''
    if path.startswith('/g/'):
        kind = 'صفحة صف'
    elif path.startswith('/special-needs/'):
        kind = 'صفحة ذوي احتياجات'
    elif path.startswith('/bac/'):
        kind = 'صفحة بكالوريا'
    elif path.startswith('/en/'):
        kind = 'Page'
    elif path.startswith('/w/'):
        # صفحة ورقة: النوع من خانة «نوع الملف» في الصفحة نفسها، مش من العنوان.
        # العنوان بيفصل بكلمة «·» مش بشرطة، فالصفحات دي كانت بتاخد نوع «صفحة» —
        # يعني الفهرس يقول «صفحة» والصفحة تقول «ورقة امتحان».
        km = re.search(r'<th>نوع الملف</th>\s*<td>(.*?)</td>', t, re.S)
        kind = clean(re.sub('<[^>]+>', '', km.group(1))) if km else 'صفحة'
    elif len(parts) > 1:
        kind = parts[-1]
    else:
        kind = 'صفحة'
    u = ''
    um = re.search(r'href="(https://[^"]*(?:moe\.gov\.eg|blob\.core\.windows\.net)[^"]*)"', t)
    if um:
        u = um.group(1)
    return {'t': title, 's': subject, 'g': grade, 'y': year, 'k': kind,
            'u': u, 'p': path, 'v': '', 'a': ''}


def redirect_sources():
    """مسارات ليها ٣٠١ في _redirects. مدخل في البحث بيقفز لمكان تاني أسوأ من
    مدخل مش موجود: النتيجة بتبان شغالة وبتنقل الزائر. المصدر واحد: _redirects."""
    out = set()
    try:
        for line in open('_redirects', encoding='utf-8'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split()
            if len(parts) >= 2 and parts[0].startswith('/') and '301' in parts:
                out.add(parts[0].rstrip('/') + '/')
    except OSError:
        pass
    return out


def main():
    entries = json.load(open(OUT, encoding='utf-8'))
    by_path = {}
    for e in entries:
        by_path.setdefault(e.get('p', ''), e)
    added = []

    # ٠) الفهرس بيحتفظ بالمدخل القديم، فعنوان صفحة اتصلح بعد بناء الفهرس بيفضل
    #    في البحث بالعنوان القديم. العنوان بيتقرا من الصفحة نفسها كل مرة.
    #    scripts/check_search_index.py بيفشل النشر على الفرق ده.
    gone = redirect_sources()
    for path in [p for p in by_path if p in gone]:
        del by_path[path]
    # صفحة ملفها مش متاح على الموقع: صفحة صادقة بس مش وجهة محتوى — تخرج من البحث
    # زي ما خرجت من السيتماب، وإلا البحث بيدفع الزائر لحاجة مش موجودة.
    unavailable = 0
    for path in [p for p in by_path if p.startswith('/w/')]:
        if '<p class="panel__t">الملف مش متاح للعرض</p>' in read_page(path):
            del by_path[path]
            unavailable += 1
    refreshed = 0
    for e in by_path.values():
        path = e.get('p', '')
        if not path:
            continue
        t = read_page(path)
        m = re.search(r'<title>(.*?)</title>', t, re.S)
        if not m:
            continue
        short = clean(m.group(1)).replace('| امتحاناتي', '').strip().rstrip('|').strip()
        if short and short != (e.get('t') or '').strip():
            e['t'] = short
            refreshed += 1

    # ٠ب) النوع كمان بيتقرا من الصفحة، زي العنوان بالظبط. الفهرس كان بيسيب `k`
    #     زي ما هو للأبد، فصفحة اتصلّح نوعها تفضل في البحث بنوع مش مكتوب عليها.
    #     المصدر هو خانة «نوع الملف» في الصفحة نفسها. scripts/gate_index_type.py
    #     بيفشل النشر لو الفهرس اختلف عن الصفحة.
    kfixed = 0
    ufixed = 0
    for e in by_path.values():
        path = e.get('p', '')
        t = read_page(path)
        m = re.search(r'<th>نوع الملف</th>\s*<td>(.*?)</td>', t, re.S)
        cell = clean(re.sub('<[^>]+>', '', m.group(1))) if m else ''
        if path.count('/') == 2:  # مسار جزء واحد: /x/
            cell = INDEX_KIND.get(path, 'صفحة')
        if not cell:
            # صفحات مالهاش خانة نوع في الصفحة: النوع بيتحدد من القسم، مش من
            # آخر جزء في العنوان. العنوان «تقييمات الصينية — الأول الإعدادي»
            # آخر جزء فيه «الأول الإعدادي» — صف مش نوع، وكان بيتحط في خانة النوع.
            for pref, kind in SECTION_KIND:
                if path.startswith(pref):
                    cell = kind
                    break
        if not cell:
            continue
        old_k = e.get('k') or ''
        suffix = ' — ' + old_k.split(' — ', 1)[1] if ' — ' in old_k else ''
        new_k = cell + suffix
        if new_k != old_k:
            e['k'] = new_k
            kfixed += 1
        # المادة في الفهرس بتتاخد من حقل «المادة» في الصفحة — مش من مسار الملف.
        # الاشتقاق من المسار (_AR/_EN) كان بيحط اللغة مكان المادة.
        # لينك التحميل كمان بيتقرا من الصفحة: أرشيف ذوي الاحتياجات اتولد من غير
        # حقل ملف، فـ١٨ ورقة كانوا بيظهروا في البحث من غير تحميل وصفحاتهم فيها الملف.
        if not (e.get('u') or '').strip():
            mf = re.search(r'href="(/files/[^"]+\.pdf)"', t)
            if mf:
                e['u'] = mf.group(1)
                ufixed += 1
            else:
                # ملف الوزارة على blob أو moe: الرابط في الصفحة، والفهرس كان بيطلع
                # من غيره — يعني نتيجة بحث بتوعد بملف ومفيهاش رابط (اليابانية).
                mb = re.search(r'href="(https://[^"]*(?:blob\.core\.windows\.net|moe\.gov\.eg)[^"]*)"', t)
                if mb:
                    e['u'] = mb.group(1)
                    ufixed += 1
        ms = re.search(r'<th>المادة</th>\s*<td>(.*?)</td>', t, re.S)
        if ms:
            subj = clean(re.sub('<[^>]+>', '', ms.group(1)))
            if subj and subj != (e.get('s') or '').strip():
                e['s'] = subj
                refreshed += 1
        # النوع كمان بيتقرا من الصفحة. `k` = النوع — الفئة — الصف، والنوع هو
        # الجزء الأول. الأرشيف بيفضل مصدر الفئة والصف، لكن النوع لازم يطابق
        # اللي الزائر شايفه في خانة «نوع الملف»، وإلا البحث بيلاقي الصفحة بكلمة
        # مش مكتوبة عليها.
        mt = re.search(r'<th>نوع الملف</th>\s*<td>(.*?)</td>', t, re.S)
        if mt:
            typ = clean(re.sub('<[^>]+>', '', mt.group(1)))
            old_k = (e.get('k') or '').strip()
            tail = old_k.split(' — ', 1)[1] if ' — ' in old_k else ''
            new_k = typ + (' — ' + tail if tail else '')
            if typ and new_k != old_k:
                e['k'] = new_k
                refreshed += 1

    # ١) أرشيف نماذج امتحانات المدارس: أدق وصف موجود للورقة
    for p in json.load(open('scripts/pages.json', encoding='utf-8')):
        path = p['url_path']
        if path in by_path:
            continue
        e = {'t': clean(p['title']).replace('| امتحاناتي', '').strip().rstrip('|').strip(),
             's': p.get('subject_label', ''), 'g': p.get('grade', ''),
             'y': p.get('school_year', ''), 'k': 'نموذج امتحان مدرسة',
             'u': p.get('file_url', ''), 'p': path, 'v': '',
             'a': ' '.join(x for x in (p.get('school'), p.get('governorate'), p.get('admin')) if x)}
        by_path[path] = e
        added.append(e)

    def file_of(url_path):
        """لينك التحميل اللي الصفحة نفسها بتعرضه. أرشيف ذوي الاحتياجات مفيهوش حقل ملف،
        فبنقراه من الصفحة — ١٨ ورقة كانت بتظهر في البحث من غير تحميل."""
        pg = os.path.join('.', url_path.strip('/'), 'index.html')
        if not os.path.exists(pg):
            return ''
        m = re.search(r'href="(/files/[^"]+\.pdf)"', open(pg, encoding='utf-8', errors='replace').read())
        return m.group(1) if m else ''

    # ٢) أرشيف ذوي الاحتياجات
    sn = json.load(open('scripts/special-needs.json', encoding='utf-8'))
    for it in sn.get('items', []):
        path = it['url_path']
        if path in by_path:
            continue
        e = {'t': '%s — %s — %s' % (it.get('subject', ''), it.get('grade_label', ''), it.get('category', '')),
             's': it.get('subject', ''), 'g': it.get('grade', ''), 'y': '', 'k': 'ذوي احتياجات',
             'u': file_of(path), 'p': path, 'v': 'special_needs', 'a': it.get('variant_printed', '')}
        by_path[path] = e
        added.append(e)

    # ٣) أي صفحة في السيتماب لسه ناقصة
    sm = open(SITEMAP, encoding='utf-8').read()
    paths = [urllib.parse.urlparse(u).path for u in re.findall(r'<loc>([^<]+)', sm)]
    for path in paths:
        if path in by_path or path in EXCEPT:
            continue
        e = derive(path)
        by_path[path] = e
        added.append(e)

    out = sorted(by_path.values(), key=lambda e: (e.get('p', ''), e.get('t', '')))
    # ٠) كل صفحة ورقة: المادة في الفهرس = حقل «المادة» في الصفحة نفسها.
    #    أي مسار تاني (عنوان، مسار ملف، أرشيف) بيشتق المادة من حاجة تانية،
    #    فأي حقل فيه شرطة كان بيتقصّ ويطلع فهرس يقول حاجة والصفحة تقول تانية.
    for e in by_path.values():
        path = e.get('p') or ''
        if not path.startswith('/w/'):
            continue
        t = read_page(path)
        if not t:
            continue
        # السنة في الفهرس من صف «العام الدراسي» في الصفحة نفسها. صفحة السنة بتاعتها اتشالت
        # (مصدرين رسميين اتعارضوا، فالسنة اتشالت بدل ما تتخمّن) لازم يبقى الفهرس من غير سنة
        # كمان — وإلا البحث هيلاقي ورقة بسنة الصفحة بتقول إنها مش عارفاها.
        ys = re.search(r'<th>العام الدراسي</th>\s*<td>(.*?)</td>', t, re.S)
        if not ys and e.get('y'):
            # الصفحة مالهاش سنة (اتشالت لأن مصدرين اتعارضوا) — الفهرس ميسيبش سنة قديمة.
            # مش بنكتب سنة من الصفحة هنا: كده الفهرس كان هيغيّر ٩٩٧ صف مرة واحدة، وده تغيير
            # أوسع من المطلوب. اللي بيتصلح: السنة اللي الصفحة بتقول إنها مش عارفاها.
            e['y'] = ''
            refreshed += 1
        ms = re.search(r'<th>المادة</th>\s*<td>(.*?)</td>', t, re.S)
        if not ms:
            # الصفحة من غير مادة خالص (حزمة دمج اسمها الإعاقة بس). الفهرس لازم يبقى زيها: فاضي،
            # مش شايل مادة قديمة من بناء سابق. الصفحة والفهرس لازم يقولوا نفس الحاجة، وهنا
            # الحاجة دي هي «مفيش».
            if e.get('s'):
                e['s'] = ''
                refreshed += 1
            continue
        subj = clean(re.sub('<[^>]+>', '', ms.group(1)))
        if subj and subj != (e.get('s') or '').strip():
            e['s'] = subj
            refreshed += 1

    # صفحة `noindex` مبتظهرش في البحث. الصفحة اللي بنقول لجوجل متفهرسهاش
    # مينفعش تبقى نتيجة بحث عند الزائر — التناقض بيضر الاتنين.
    kept, dropped = [], []
    for e in out:
        t = read_page(e.get('p') or '')
        if t and 'noindex' in (re.search(r'<meta\s+name="robots"\s+content="([^"]*)"', t).group(1).lower()
                               if re.search(r'<meta\s+name="robots"\s+content="([^"]*)"', t) else ''):
            dropped.append(e.get('p'))
            continue
        kept.append(e)
    out = kept
    if dropped:
        print('اتشال من البحث (noindex): %d — %s' % (len(dropped), ', '.join(dropped[:6])))

    # مدخل بيقفز لـ٣٠١ أسوأ من مدخل مش موجود: النتيجة بتبان شغالة وبتنقل الزائر.
    # القايمة من _redirects نفسها — نفس مصدر build_sitemap.
    rs = redirect_sources()
    if rs:
        before = len(out)
        out = [e for e in out if (e.get('p') or '').rstrip('/') + '/' not in rs]
        if before != len(out):
            print('اتشال من البحث (٣٠١): %d' % (before - len(out)))

    # ٣) التطبيع والتنضيف قبل الكتابة:
    #    - أي مسار بادئته عربية (‏/idx/الثالث الثانوي/…) بيتحوّل لكوده (‏/idx/g3s/…).
    #    - أي مسار مش موجود في الشجرة بيخرج: مدخل بيرجّع ٤٠٤ أسوأ من مدخل مش موجود.
    seen_paths = set()
    norm_out = []
    dup = dead = 0
    for e in out:
        p0 = e.get('p') or ''
        p1 = normalize_path(p0)
        if p1 != p0:
            e['p'] = p1
            dup += 1
        fp = os.path.join(ROOT, p1.strip('/'), 'index.html') if p1.endswith('/') else os.path.join(ROOT, p1.lstrip('/'))
        if not os.path.exists(fp):
            dead += 1
            continue
        if p1 in seen_paths:
            dead += 1
            continue
        seen_paths.add(p1)
        norm_out.append(e)
    out = norm_out
    if dup or dead:
        print('اتطبّع: %d مسار عربي · اتشال: %d مدخل (مش في الشجرة أو مكرر بعد التطبيع)' % (dup, dead))

    # نص البحث والمعروض في الواجهة: أرقام عربية زي الصفحات (الروابط والـslug لاتينية)
    for e in out:
        if isinstance(e, dict) and e.get('t'):
            e['t'] = lib_render.to_arabic_digits(e['t'])
        if isinstance(e, dict) and e.get('s'):
            e['s'] = lib_render.to_arabic_digits(e['s'])
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('sitemap pages: %d | index entries: %d | pages covered: %d | added this run: %d | titles refreshed: %d | kinds refreshed: %d'
          % (len(paths), len(out), len({e['p'] for e in out}), len(added), refreshed, kfixed))


if __name__ == '__main__':
    main()
