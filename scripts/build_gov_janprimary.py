#!/usr/bin/env python3
"""المرحلة الابتدائية لتلات محافظات — بلوك واحد من مصدر واحد، في صفحة المحافظة وفي /dates/.

القرار (٢٨ ديسمبر): النص من البوابة نيوز بسطر مصدر بالحرف + «لسه ما اتأكدتش من صورة
جدول المديرية». الغربية ليها سطر منفصل «تقييم نهائي — مش امتحان ترم» ميتخلطش بالجدول،
وسطر تناقض جوه المصدر. القليوبية ليها سطر المواد الأساسية حسب البوابة نيوز.

البيانات: data/gov/jan-primary-3govs.json (نفس اللي اتضاف لـall-blocks.csv)

    python3 scripts/build_gov_janprimary.py [--apply] [dist]
"""
import html, json, os, re, sys

START = '<!-- janprimary:start -->'
END = '<!-- janprimary:end -->'
DATA = 'data/gov/jan-primary-3govs.json'


def esc(x):
    return html.escape(x or '', quote=True)


def block_for(pk):
    out = [START, '<section class="gsec"><h2>المرحلة الابتدائية — تغطية صحفية</h2>',
           '<p class="muted" style="font-size:13px">%s</p>' % esc(pk['source_line'])]
    trs = []
    for r in pk['rows']:
        trs.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
                   % (esc(r['label']), esc(r['first_ar']), esc(r['last_ar']), esc(r.get('note') or '')))
    out.append('<table class="tbl" data-sched="press"><tbody><tr><td><b>الصف</b></td><td><b>من</b></td>'
               '<td><b>إلى</b></td><td><b>المواد يوم بيوم</b></td></tr>%s</tbody></table>' % ''.join(trs))
    sep = pk.get('separate_line')
    if sep:
        out.append('<p><b>%s:</b> %s <span class="muted">(%s)</span></p>'
                   % (esc(sep['label']), esc(sep['text']), esc(sep.get('src', ''))))
    if pk.get('contradiction'):
        out.append('<p><b>تناقض جوه المصدر:</b> %s</p>' % esc(pk['contradiction']))
    if pk['slug'] == 'qalyubia':
        out.append('<p><b>المواد الأساسية حسب البوابة نيوز:</b> ٩–١١ يناير (رياضيات · عربي · إنجليزي) — '
                   'الترتيب عندنا في جدول المواد مختلف، والاتنين مش ممكن يكونوا صح.</p>')
        out.append('<p class="muted" style="font-size:13px">%s</p>' % esc(pk['conflict']))
    out.append('</section>')
    out.append(END)
    return '\n'.join(out)


def put(path, blk, anchor):
    s = open(path, encoding='utf-8').read()
    if START in s and END in s:
        new = s[:s.index(START)] + blk + s[s.index(END) + len(END):]
    elif anchor in s:
        i = s.index(anchor)
        new = s[:i] + blk + '\n' + s[i:]
    else:
        i = s.find('</main>')
        if i < 0:
            return False
        new = s[:i] + blk + '\n' + s[i:]
    if new != s:
        open(path, 'w', encoding='utf-8').write(new)
        return True
    return False


def main(apply_, root='.'):
    data = json.load(open(os.path.join(root, DATA), encoding='utf-8'))
    changed = []
    for pk in data['packages']:
        blk = block_for(pk)
        gov = os.path.join(root, 'gov/%s/index.html' % pk['slug'])
        if not os.path.exists(gov):
            gov = os.path.join(root, 'dates/gov/%s/index.html' % pk['slug'])
        if os.path.exists(gov) and apply_ and put(gov, blk, '<h2>ورق صفك</h2>'):
            changed.append(gov)
        hub = os.path.join(root, 'dates/index.html')
        s = open(hub, encoding='utf-8').read()
        # حدود الأقسام بتتحسب من الملف الحالي في كل مرة: أي بلوك بيتحط قبل
        # بداية القسم اللي بعده مباشرة، فمفيش إزاحة بتزحّف بلوك لقسم تاني.
        heads = [(m.start(), m.group(1)) for m in re.finditer(r'<h2 id="([a-z]+)"', s)]
        for k, (pos, slug) in enumerate(heads):
            if slug != pk['slug']:
                continue
            end = heads[k + 1][0] if k + 1 < len(heads) else len(s)
            a0 = s.find(START, pos)
            nxt = s.find('<h2 id="', pos + 1)
            if a0 != -1 and (nxt == -1 or a0 < nxt):
                a1 = s.find(END, a0) + len(END)
                if s[a0:a1] != blk:
                    s = s[:a0] + blk + s[a1:]
                    if apply_:
                        open(hub, 'w', encoding='utf-8').write(s)
                        changed.append(hub)
            else:
                sec = s[pos:end]
                j = sec.find('<section class="related"')
                insert_at = pos + (j if j > 0 else len(sec))
                s = s[:insert_at] + blk + '\n' + s[insert_at:]
                if apply_:
                    open(hub, 'w', encoding='utf-8').write(s)
                    changed.append(hub)
            break
            j = sec.find('<section class="related"')
            insert_at = pos + (j if j > 0 else len(sec))
            s = s[:insert_at] + blk + '\n' + s[insert_at:]
            if apply_:
                open(hub, 'w', encoding='utf-8').write(s)
                changed.append(hub)
            break
    for c in changed:
        print('اتكتب:', c)
    print('%d ملف · %s' % (len(changed), 'APPLY' if apply_ else 'تقرير فقط'))


if __name__ == '__main__':
    main('--apply' in sys.argv, sys.argv[sys.argv.index('dist')] if 'dist' in sys.argv else '.')
