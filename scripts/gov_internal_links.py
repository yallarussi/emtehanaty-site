import re, os
G = {'cairo':'القاهرة','giza':'الجيزة','qena':'قنا','beheira':'البحيرة','asyut':'أسيوط','minya':'المنيا','sharqia':'الشرقية'}
M = {
 'p1-p3':['cairo','giza','qena','beheira','minya','sharqia'],
 'p4':['cairo','giza','qena','beheira','sharqia'],
 'g5p-g6p':['cairo','giza','qena','beheira','sharqia'],
 'g1p':['cairo','giza','qena','beheira','sharqia'],
 'g2p':['cairo','giza','qena','beheira','sharqia'],
 'g1s':['cairo','giza','qena','beheira','asyut','sharqia'],
 'g2s':['cairo','giza','qena','beheira','asyut','sharqia'],
 'g3p':['giza','qena','beheira','sharqia'],
}
OPEN='<!-- govlinks:start -->'; CLOSE='<!-- govlinks:end -->'
total=0
for page,slugs in M.items():
    f='dates/%s/index.html'%page
    s=open(f,encoding='utf-8').read()
    pass
    lis=''.join('<li><a href="/dates/gov/%s/">جدول امتحانات محافظة %s</a></li>\n'%(x,G[x]) for x in slugs)
    blk=(OPEN+'\n<section class="gsec"><h2>صفحة المحافظة — الجدول كامل</h2>\n'
         '<p>لو بتدوّر على جدول محافظتك لوحدها:</p>\n<ul class="rel-nav">\n'+lis+'</ul></section>\n'+CLOSE+'\n')
    if blk in s:
        print(page,'موجود'); continue
    s=re.sub(re.escape(OPEN)+r'.*?'+re.escape(CLOSE)+r'\n?','',s,flags=re.S)
    m=re.search(r'<h2[^>]*>الصفحة الأم</h2>', s)
    if not m:
        print('SKIP no anchor',page); continue
    # ابدأ من بداية السكشن اللي فيه الصفحة الأم
    start=s.rfind('<section',0,m.start())
    s=s[:start]+blk+s[start:]
    open(f,'w',encoding='utf-8').write(s); total+=len(slugs)
    print(page,len(slugs))
print('لينكات الصفحات:',total)
# الرئيسية
p='index.html'; s=open(p,encoding='utf-8').read()
MARK='href="/dates/gov/"'
if MARK not in s:
    m=re.search(r'<h2[^>]*>صفحات تانية</h2>',s)
    if m:
        j=s.find('</section>',m.end())
        ins='<p><a href="/dates/gov/">جدول امتحانات محافظة القاهرة والمحافظات التانية</a></p>\n'
        s=s[:j]+ins+s[j:]
        open(p,'w',encoding='utf-8').write(s); total+=1; print('الرئيسية: ١')
    else: print('SKIP home anchor')
print('الإجمالي:',total)
