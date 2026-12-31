#!/usr/bin/env python3
"""build_gov_all — صفحة لكل محافظة من الملفين المجمّعين.

⛔ متشغّلوش على /dates/gov/ — المولّد ده متجمّد من ٣١ ديسمبر ٢٠٢٦.

الصفحات الحيّة أغنى منه: صور المستندات (٧ صور في البحيرة والقليوبية والمنيا بس)،
وصفوف جدول مش في المولّد (القليوبية ١٤٥ صف حيّ مقابل ١٣٨)، وقسم كامل
«المرحلة الابتدائية — تغطية صحفية» في القليوبية. أي `--apply` هنا بيمسحهم بصمت.

عشان تشغّله: زوّد --force-live-is-richer، واعرف إنك بتخسر اللي فوق.

الشكل واللافتة من البيانات، مش من الكود:
  gov-summary.csv      → لافتة المحافظة + «اللي مش عندنا»
  gov-schedules-all.csv → بلوك لكل قسم (مدى: فئة · من · إلى · المصدر)
  <slug>-rows.csv      → صفوف يوم بيوم لو موجودة (القاهرة، أسيوط)
اليوم بيتحسب من التاريخ، والسنة «٢٠٢٦/٢٠٢٧» ملفوفة bdi ltr.
"""
import csv, datetime, html, os, re, sys

FORCE = '--force-live-is-richer' in sys.argv
if '--apply' in sys.argv and not FORCE:
    print('FAIL: build_gov_all متجمّد — الصفحات الحيّة أغنى منه (صور مستندات وصفوف وقسم '
          'في القليوبية مش في المولّد). شوف تعليق الملف. لو متأكد: --force-live-is-richer')
    sys.exit(1)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

GOV_NOTE = ("بنعدّ كل امتحان في الجدول — بما فيها المواد غير المضافة للمجموع زي التربية الدينية. "
            "بعض المواقع بتعدّ المواد الأساسية بس، فبتلاقي أول امتحان عندها بعد التاريخ اللي عندنا. "
            "الرقمين صح، بس بيقيسوا حاجة مختلفة.")

S = 'data/gov/'
FULL_SLUGS = {'qalyubia'}  # محافظات ليها جداول كاملة لازم تفضل في صفحة /dates/gov/
AD_SLOT = ('<div class="ad-slot"><div class="ad-inner"><script>\n'
           "  atOptions = { 'key' : '48ccd67ad2223a1a03cfc9fc9bf06224', 'format' : 'iframe', "
           "'height' : 250, 'width' : 300, 'params' : {} };\n"
           '</script>\n'
           '<script data-cfasync="false" src="https://bauval.org/22/48ccd67ad2223a1a03cfc9fc9bf06224">'
           '</script></div></div>')
def gov_xlinks(slug):
    """٥ لينكات لمحافظات تانية — الصفحة اللي الهايب بس بيوصلها على بعد خطوة من الضياع."""
    rows = sorted(csv.DictReader(open(S+'summary.csv', encoding='utf-8-sig')), key=lambda r: r['slug'])
    slugs = [r['slug'] for r in rows]
    names = {r['slug']: r['governorate'] for r in rows}
    if slug not in slugs:
        return ''
    i = slugs.index(slug)
    picks = [slugs[(i + k) % len(slugs)] for k in range(1, 6)]
    lis = ''.join('<li><a href="/dates/gov/%s/">%s</a></li>' % (x, esc(names[x])) for x in picks)
    return ('<section class="related" id="other-govs"><h2>محافظات تانية</h2>'
            '<ul class="rel-nav">%s</ul></section>' % lis)
GRADES_BLOCK = ('<section class="related related--grades" aria-labelledby="grades-h">\n'
 '<h2 id="grades-h">ورق صفك</h2>\n<ul class="rel-nav">\n' +
 ''.join('    <li><a href="/g/%s/">كل ورق %s</a></li>\n' % (sl, nm) for sl, nm in
         [('p1','الأول الابتدائي'),('p2','الثاني الابتدائي'),('p3','الثالث الابتدائي'),
          ('p4','الرابع الابتدائي'),('g5p','الخامس الابتدائي'),('g6p','السادس الابتدائي'),
          ('g1p','الأول الإعدادي'),('g2p','الثاني الإعدادي'),('g3p','الثالث الإعدادي'),
          ('g1s','الأول الثانوي'),('g2s','الثاني الثانوي'),('g3s','الثالث الثانوي')]) +
 '</ul>\n</section>')
YR = '<bdi dir="ltr">٢٠٢٦/٢٠٢٧</bdi>'
WD = ['الاثنين','الثلاثاء','الأربعاء','الخميس','الجمعة','السبت','الأحد']
MON = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']


def ar_num(n):
    return ''.join('٠١٢٣٤٥٦٧٨٩'[int(c)] if c.isdigit() else c for c in str(n))


def esc(s):
    return html.escape(s or '', quote=True)


# خلية المصدر بتسمّي نوع المصدر بدل ما تسمّي كل حاجة «صورة»: الصف اللي مصدره بيان
# أو خبر مكتوب مش صورة، والقارئ بيفرق. النوع من source_kind في ملف البيانات.
# لافتة نوع المصدر (قرار المكتب ٢٨ ديسمبر ٢٠٢٦): النوع بيتسمّى باسمه في جملة الافتتاح
KIND_LABEL = {'official': 'الجدول الرسمي', 'statement': 'بيان منشور', 'image': 'صورة جدول منشورة',
              'press': 'تغطية صحفية', 'approval_news': 'خبر اعتماد'}

SRC_LABEL = {'image': 'صورة', 'statement': 'خبر بالتواريخ', 'news': 'خبر بالتواريخ', 'press': 'خبر بالتواريخ'}


def src_label(kind):
    # النوع الفاضي معناه «مش معروف» — والسلوك القديم «صورة» بيفضل زي ما هو
    return SRC_LABEL.get((kind or '').strip(), 'صورة')


def src_cell(url, kind, fallback=''):
    if (url or '').strip():
        return '<a href="%s" rel="nofollow noopener">%s</a>' % (esc(url), esc(src_label(kind)))
    return esc(fallback or '—')


def parse_day(txt):
    # «السبت 9 يناير» → تاريخ 2027، واليوم بيتحسب من التاريخ مش منقول
    m = re.search(r'(\d{1,2})\s+(\S+)', txt or '')
    if not m:
        return None
    return datetime.date(2027, MON.index(m.group(2))+1, int(m.group(1)))


def day_of(txt):
    dt = parse_day(txt)
    return '%s %d %s %d' % (WD[dt.weekday()], dt.day, MON[dt.month-1], dt.year) if dt else (txt or '')


def day(d):
    dt = datetime.date.fromisoformat(d)
    return '%s %d %s %d' % (WD[dt.weekday()], dt.day, MON[dt.month-1], dt.year)


# قاعدة: أي تيست للمولّد يشتغل في مجلد مؤقت أو clone نضيف، و--apply ممنوع في التيست.
# ٢٩ ديسمبر ٢٠٢٦: تيست شغّل --apply على شجرة العمل وعدّل ١٨ صفحة، واترجعت بـgit checkout.
def drift_guard(apply_):
    """الكتابة في الشجرة ممنوعة من غير ما تشوف الانحراف الأول.

    البوابة اليومية بتصرخ، لكن ده مش كفاية: اللي بيشغّل المولّد بالإيد مش بيفتح CI.
    فالرفض هنا — والاستثناء الوحيد --force، وبيطبع نفس الجدول قبل ما يكتب.
    """
    import subprocess
    if not apply_ or os.environ.get('GEN_DRIFT_INNER') == '1' or only_slugs():
        return
    r = subprocess.run([sys.executable, 'scripts/check-gen-drift.py'],
                       capture_output=True, text=True)
    out = (r.stdout or '').strip()
    if out:
        print(out)
    if r.returncode != 0 and '--force' not in sys.argv:
        print('FAIL: المولّد رفض يكتب. الفرق فوق — شوفه، وبعدها --force لو قبلته.')
        sys.exit(1)
    if r.returncode != 0:
        print()
        print('!' * 72)
        print('تحذير: الحيّ فيه بيانات أكتر من المولّد — التوليد هيمسحها.')
        print('متكملش قبل ما مكتب نافذة يناير يقول أيها صح.')
        print('!' * 72)
        print()


def only_slugs():
    """--only <slug>[,<slug>]: اكتب الصفحات دي بس.

    السبب: أي إعادة توليد شاملة بتمسح اللي الخطوات اللي بعدها ضافته (الملاحظات،
    سطر الفرق، الجداول الكاملة). لما المطلوب صفحة واحدة جديدة، مفيش سبب نلمس ٢٣ صفحة.
    مع --only الانحراف مبيتحسبش، لأن اللي بيتكتب صفحات مش موجودة أصلًا.
    """
    for i, a in enumerate(sys.argv):
        if a == '--only' and i + 1 < len(sys.argv):
            return {x.strip() for x in sys.argv[i + 1].split(',') if x.strip()}
        if a.startswith('--only='):
            return {x.strip() for x in a.split('=', 1)[1].split(',') if x.strip()}
    return set()


def main(apply=False):
    summ = list(csv.DictReader(open(S+'summary.csv', encoding='utf-8-sig')))
    leads = {}
    if os.path.exists(S+'lead.csv'):
        for r in csv.DictReader(open(S+'lead.csv', encoding='utf-8-sig')):
            leads[r['slug']] = r
    blocks = list(csv.DictReader(open(S+'all-blocks.csv', encoding='utf-8-sig')))
    shell = open('dates/gov/cairo/index.html', encoding='utf-8').read()
    head = shell.split('<main', 1)[0]
    tail = '</main>' + shell.split('</main>', 1)[1]
    out = []
    for g in summ:
        slug, name, label = (g.get('slug') or '').strip(), g['governorate'], g['label']
        slug = slug or {'القاهرة':'cairo','أسيوط':'asyut','الجيزة':'giza','قنا':'qena',
                        'البحيرة':'beheira','الشرقية':'sharqia','المنيا':'minya'}.get(name)
        # الهيد كله من بيانات المحافظة دي، مش من هيد القاهرة. الشل هو قالب الشكل بس:
        # canonical وog:url وog:title وtwitter والوصف كانوا بيفضلوا بتوع القاهرة،
        # فستة صفحات كانت بتقول لجوجل إنها القاهرة.
        H1 = (g.get('h1') or '').strip() or (TITLE % name)
        OGT = (g.get('og_title') or '').strip() or ('جدول امتحانات %s الترم الأول ٢٠٢٦/٢٠٢٧ — المواعيد المعلنة' % name)
        DESC = (g.get('description') or '').strip() or ('جدول امتحانات %s الترم الأول ٢٠٢٦/٢٠٢٧ — المواعيد الرسمية اللي أعلنتها المحافظة.' % name)
        rows = [b for b in blocks if b['governorate'] == name]
        # صف مكرر على نفس الجدول = الصفحة بتبان مهملة للطالب ولجوجل. المفتاح هو اللي
        # الطالب بيشوفه (الفئة + من + إلى + المصدر)، والتنضيف في البناء نفسه عشان أي
        # إعادة توليد تنضّف معاها.
        _seen, _u = set(), []
        for _r in rows:
            _k = (_r.get('section_title',''), _r.get('label',''), _r.get('shift',''),
                  _r.get('date_from',''), _r.get('date_to',''), _r.get('source_url',''))
            if _k in _seen:
                continue
            _seen.add(_k); _u.append(_r)
        rows = _u
        dayrows = []
        p = S+'%s-rows.csv' % slug
        if os.path.exists(p):
            dayrows = list(csv.DictReader(open(p, encoding='utf-8-sig')))
            _s2, _u2 = set(), []
            for _r in dayrows:
                _k = (_r.get('grade',''), _r.get('date',''), _r.get('subject',''),
                      _r.get('duration',''), _r.get('time',''))
                if _k in _s2:
                    continue
                _s2.add(_k); _u2.append(_r)
            dayrows = _u2
        if slug in ('cairo','giza','qena'):
            continue
        ONLY = only_slugs()
        if ONLY and slug not in ONLY:
            continue
        if not rows and not dayrows:
            out.append((name, slug, 0, 0, 0)); continue
        TITLE = 'جدول امتحانات محافظة %s الترم الأول ٢٠٢٦/٢٠٢٧ — المواعيد الرسمية المعلنة'
        b = ['<h1>%s</h1>' % esc(H1)]
        # السطر الأول: إجابة في سطر واحد، وتاريخها في attribute عشان البوابة تقارن
        # تواريخ مش نثر. غياب data-lead-most معناه مفيش شق تاني.
        L = leads.get(slug)
        if L and (L.get('lead_date') or '').strip():
            attrs = ' data-lead-date="%s"' % esc(L['lead_date'].strip())
            if (L.get('lead_most') or '').strip():
                attrs += ' data-lead-most="%s"' % esc(L['lead_most'].strip())
            b.append('<p class="lead"%s>%s</p>' % (attrs, esc(L.get('one_line') or '')))
            # سطر التحفّظ: من نفس الليد في ملف البيانات، مش مكتوب في الـHTML
            if (L.get('disclaimer') or '').strip():
                b.append('<p class="muted" style="font-size:13px">%s</p>' % esc(L['disclaimer'].strip()))
        _intro = (L.get('intro') or '').strip() if L else ''
        if _intro:
            b.append('<p>%s</p>' % esc(_intro))
        elif not dayrows:
            # الجملة القديمة كانت بتقول «المواعيد الرسمية اللي أعلنها المحافظ» — وده
            # كلام مش صحيح لما المصدر بيان صحفي أو صورة جدول أو الجدول الموحّد من
            # الوزارة (السويس). بنسمّي المصدر زي ما هو بدل ما ندّعي اعتماد المحافظ.
            # لافتة نوع المصدر: كل نوع بيتسمّى باسمه، مش «مصدر منشور» لكل حاجة.
            # القايمة من قرار المكتب ٢٨ ديسمبر ٢٠٢٦.
            _kinds = {(r.get('source_kind') or '').strip() for r in rows}
            _known = {k: KIND_LABEL[k] for k in _kinds if k in KIND_LABEL}
            if len(_known) == 1:
                _src = list(_known.values())[0]
            elif _known:
                _src = 'مصادر منشورة'
            else:
                _src = 'مصدر منشور'
            b.append('<p>مديرية %s ما نشرتش جدول مواد يوم بيوم. اللي تحت هو المواعيد اللي في '
                     '%s، %d فئات بالمدى.</p>' % (esc(name), esc(_src), len({r['category'] for r in rows})))
        b.append('<p class="muted">اللافتة: <b>%s</b> · %s</p>' % (esc(label), esc(g['coverage_note'])))
        h2 = 0; nsrc = 0
        # بلوكات المدى، مجموعة بالقسم
        seen = []
        shifts_by_title = {}
        for r in rows:
            shifts_by_title.setdefault(r['section_title'], set()).add((r.get('shift','') or '').strip())
        for r in rows:
            k = (r['section_title'], r['label'], r.get('shift',''))
            if k not in seen:
                seen.append(k)
        for k in seen:
            t = k[0]
            grp = [r for r in rows if (r['section_title'], r['label'], r.get('shift','')) == k]
            SH = {'ص':'صباحي','م':'مسائي','ص+م':'صباحي ومسائي','':' '}
            raw_sh = (grp[0].get('shift','') or '').strip()
            sh = SH.get(raw_sh, raw_sh)
            ttl = (t + ' — ' + sh) if (len(shifts_by_title.get(t, set())) > 1 and sh.strip()) else t
            b.append('<section class="gsec"><h2>%s — %s</h2>' % (esc(ttl), esc(grp[0]['label'])))
            b.append('<div class="tw"><table class="tbl"><tbody><tr><td><b>الفئة</b></td><td><b>من</b></td>'
                     '<td><b>إلى</b></td><td><b>المصدر</b></td></tr>')
            # قاعدة المكتب: صف واحد لكل (فئة + من + إلى)، وكل لينكات المصادر على الصف
            # الواحد. صف تاني بنفس الفئة وتواريخ مختلفة = تعارض مصادر، مش تكرار،
            # فبيفضل مع علامة عليه.
            by_span = []
            for r in grp:
                key = ((r.get('date_from') or '').strip(), (r.get('date_to') or '').strip())
                for e in by_span:
                    if e[0] == key:
                        if r['source_url'] and r['source_url'] not in e[1]:
                            e[1].append(r['source_url'])
                        break
                else:
                    by_span.append([key, [r['source_url']] if r['source_url'] else []])
            conflict = len(by_span) > 1
            for (f_, t_), srcs in by_span:
                to = day(t_) if t_ else '—'
                _kinds = {}
                for _r in grp:
                    if (_r.get('source_url') or '').strip():
                        _kinds[_r['source_url']] = _r.get('source_kind', '')
                links = ' · '.join(src_cell(u, _kinds.get(u, '')) for u in srcs) or '—'
                mark = ' <span class="muted" style="font-size:12px">(مصادر بتواريخ مختلفة)</span>' if conflict else ''
                b.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s%s</td></tr>'
                         % (esc(ttl), esc(day(f_)), esc(to), links, mark))
                nsrc += 1
            notes = []
            for r in grp:
                if (r.get('notes') or '').strip() and r['notes'] not in notes:
                    notes.append(r['notes'])
            b.append('</tbody></table></div>')
            for nt in notes:
                b.append('<p class="muted" style="font-size:12px">%s</p>' % esc(nt))
            b.append('</section>')
            h2 += 1
        # صفوف يوم بيوم لو موجودة
        GMAP = {'g1s':'الأول الثانوي','g2s':'الثاني الثانوي (نظام قديم)','g1p':'الأول الإعدادي','g2p':'الثاني الإعدادي',
                'g3p':'الثالث الإعدادي','p1':'الأول الابتدائي','p2':'الثاني الابتدائي','p3':'الثالث الابتدائي','p4':'الرابع الابتدائي'}
        if dayrows and any((r.get('grade') or '') in GMAP for r in dayrows):
            for r in dayrows:
                if (r.get('grade') or '') in GMAP:
                    r['_grade_name'] = GMAP[r['grade']]
                    r['_shift'] = (r.get('section') or '').strip()
                    r['section'] = ''
                else:
                    r['_grade_name'] = r.get('grade') or ''
                    r['_shift'] = (r.get('shift') or '').strip()
        if dayrows and not any(r.get('grade') for r in dayrows):
            def seckey_old(r):
                return r.get('section') or ''
            order = []
            for r in dayrows:
                k = (seckey_old(r), (r.get('source_status') or '').split(' — ')[0].strip())
                if k not in order: order.append(k)
            for sec, lab in order:
                grp = [r for r in dayrows if (seckey_old(r), (r.get('source_status') or '').split(' — ')[0].strip()) == (sec, lab)]
                b.append('<section class="gsec"><h2>%s — %s</h2>' % (esc(sec), esc(lab)))
                b.append('<div class="tw"><table class="tbl"><tbody><tr><td><b>اليوم والتاريخ</b></td><td><b>المادة</b></td>'
                         '<td><b>الزمن</b></td><td><b>الوقت</b></td><td><b>المصدر</b></td></tr>')
                for r in sorted(grp, key=lambda x: (parse_day(x['date']) or datetime.date(2099, 1, 1))):
                    b.append('<tr><td>%s</td><td>%s</td><td>%s</td><td><bdi dir="ltr">%s</bdi></td>'
                             '<td>%s</td></tr>'
                             % (esc(day_of(r['date'])), esc(r['subject']), esc(r['duration']), esc(r['time']),
                                src_cell(r.get('source_url'), r.get('source_kind'),
                                         (r.get('source_status') or '').split(' — ')[0].strip())))
                    nsrc += 1
                b.append('</tbody></table></div></section>')
                h2 += 1
        elif dayrows:
            def seclabel(r):
                return (r.get('source_status') or r.get('label') or '').split(' — ')[0].strip()
            grades = []
            for r in dayrows:
                gname = r.get('_grade_name') or r.get('grade') or r.get('section') or ''
                if gname not in grades: grades.append(gname)
            for gname in grades:
                grp_g = [r for r in dayrows if (r.get('_grade_name') or r.get('grade') or r.get('section') or '') == gname]
                shifts = []
                for r in grp_g:
                    sh = (r.get('_shift') or r.get('shift') or '').strip()
                    if sh and sh not in shifts: shifts.append(sh)
                for sh in (shifts or ['']):
                    grp_s = [r for r in grp_g if (r.get('_shift') or r.get('shift') or '').strip() == sh]
                    ttl = gname + ((' — ' + SH.get(sh, sh)) if len(shifts) > 1 else '')
                    b.append('<section class="gsec"><h2>%s</h2>' % esc(ttl))
                    has_sec = any((r.get('section') or '').strip() for r in grp_s)
                    for section in (['خارج المجموع', 'داخل المجموع'] if has_sec else ['']):
                        grp = [r for r in grp_s if (r.get('section') or '') == section] if has_sec else list(grp_s)
                        if not grp: continue
                        if has_sec:
                            b.append('<h4>%s</h4>' % esc(section))
                        lab = seclabel(grp[0])
                        b.append('<p class="muted" style="font-size:13px">اللافتة: <b>%s</b> · <a href="%s" rel="nofollow noopener">المصدر — شبابيك 23 ديسمبر 2026</a></p>' % (esc(lab), esc(grp[0]['source_url'])))
                        b.append('<div class="tw"><table class="tbl"><tbody><tr><td><b>اليوم والتاريخ</b></td><td><b>المادة</b></td>'
                                 '<td><b>الزمن</b></td><td><b>الوقت</b></td><td><b>المصدر</b></td></tr>')
                        for r in sorted(grp, key=lambda x: (parse_day(x['date']) or datetime.date(2099, 1, 1))):
                            b.append('<tr><td>%s</td><td>%s</td><td>%s</td><td><bdi dir="ltr">%s</bdi></td>'
                                     '<td><a href="%s" rel="nofollow noopener">صورة</a></td></tr>'
                                     % (esc(day_of(r['date'])), esc(r['subject']), esc(r['duration']), esc(r['time']), esc(r['source_url'])))
                            nsrc += 1
                        b.append('</tbody></table></div></section>')
                    h2 += 1
        # بلوك «ورق صفك»: من غيره الصفحة بتخلص عند الجدول ومفيش طريق لصفحة الصف.
        # كان بيتضاف بسكربت تاني، فأي إعادة توليد بتمسحه.
        b.append(GRADES_BLOCK)
        b.append(gov_xlinks(slug))
        b.append('<section class="gsec"><h2>اللي مش عندنا</h2><p>%s</p></section>' % esc(g['what_we_dont_have']))
        # وحدة الإعلان جزء من الصفحة المولّدة: كانت بتتحط بسكربت تاني وبعدين
        # إعادة التوليد بتمسحها، والبوابة كانت هتفشل الديبلوي.
        b.append(AD_SLOT)
        h2 += 1
        STYLE = ('<style id="govfit">main{max-width:100%;overflow-wrap:anywhere}'
                 'main h1,main h2,main p{overflow-wrap:anywhere;word-break:break-word}'
                 '.tbl{max-width:100%;display:block;overflow-x:auto}'
                 '.tw{max-width:100%;overflow-x:auto}'
                 '@media(max-width:700px){.tw .tbl{min-width:560px}'
                 '.tw::after{content:"اسحب الجدول لليسار تشوف المصدر";display:block;font-size:11px;'
                 'color:#8a6d3b;margin:2px 0 10px;text-align:center}}'
                 'main{padding-inline:12px}</style>')
        head2 = head.replace('</head>', STYLE + '</head>', 1)
        page = head2 + '<main>' + '\n'.join(b) + tail
        page = re.sub(r'<title>.*?</title>', '<title>%s | امتحاناتي</title>' % esc(TITLE % name), page, count=1)
        own = 'https://emtehanaty.com/dates/gov/%s/' % slug
        def sub1(html, pat, val):
            # html بتمرير صريح: القيمة الافتراضية بتتقفل وقت التعريف، فكان كل استبدال
            # بيبدأ من الصفحة الأصلية ويمسح اللي قبله.
            return re.sub(pat, lambda m: m.group(1) + esc(val) + m.group(3), html, count=1)
        page = re.sub(r'(<link rel="canonical" href=")[^"]*(")', lambda m: m.group(1) + own + m.group(2), page, count=1)
        page = re.sub(r'(property="og:url" content=")[^"]*(")', lambda m: m.group(1) + own + m.group(2), page, count=1)
        page = sub1(page, r'(property="og:title" content=")(.*?)(")', OGT)
        page = sub1(page, r'(property="twitter:title" content=")(.*?)(")', OGT)
        page = sub1(page, r'(name="description" content=")(.*?)(")', DESC)
        page = sub1(page, r'(property="og:description" content=")(.*?)(")', DESC)
        page = sub1(page, r'(property="twitter:description" content=")(.*?)(")', DESC)
        # القليوبية: الجداول الكاملة بتتحقن في الصفحة وقت التوليد. لو اتسابت
        # كخطوة بعد التوليد، أول إعادة توليد بتمسحها.
        if slug in FULL_SLUGS:
            from build_gov_fulltables import block_for
            page = page.replace('<div class="ad-slot">', block_for(slug) + '\n<div class="ad-slot">', 1)
        # سطر فرق التواريخ (حزمة v20، ٢٩ ديسمبر): تحت جدول المواعيد، مرة واحدة على الصفحة.
        # مكانه في المولّد مش خطوة بعده — أي إعادة توليد كانت هتمسحه.
        if GOV_NOTE not in page and '</table>' in page:
            page = page.replace('</table>', '</table>\n<p class="muted" style="font-size:13px;margin:.6rem 0 .2rem">' + GOV_NOTE + '</p>', 1)
        dst = 'dates/gov/%s/index.html' % slug
        if apply:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'w', encoding='utf-8').write(page)
        out.append((name, slug, len(rows) + len(dayrows), h2, nsrc))
    for o in out:
        print('%s | %s | صفوف %d | h2 %d | بمصدر %d' % o)
    print('APPLY' if apply else 'DRY')


if __name__ == '__main__':
    drift_guard('--apply' in sys.argv)
    main('--apply' in sys.argv)
