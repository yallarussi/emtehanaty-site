import re, glob
MON={'يناير':1,'فبراير':2,'مارس':3,'أبريل':4,'مايو':5,'يونيو':6,'يوليو':7,'أغسطس':8,'سبتمبر':9,'أكتوبر':10,'نوفمبر':11,'ديسمبر':12}
def dkey(t):
    t=re.sub(r'\s+',' ',t).strip()
    m=re.search(r'(\d{4})/(\d{1,2})/(\d{1,2})',t)
    if m: return (int(m.group(1)),int(m.group(2)),int(m.group(3)))
    m=re.match(r'\S+\s+(\d{1,2})\s+(\S+)\s+(\d{4})',t)
    if m and m.group(2) in MON: return (int(m.group(3)),MON[m.group(2)],int(m.group(1)))
    m=re.match(r'(\d{1,2})\s+(\S+)\s+(\d{4})',t)
    if m and m.group(2) in MON: return (int(m.group(3)),MON[m.group(2)],int(m.group(1)))
    return None
def fix_file(f):
    s=open(f,encoding='utf-8').read(); orig=s
    sorted_tables=0; dup=0; glue=0
    # 1) نظافة bdi المتكرر
    while '<bdi dir="ltr"><bdi dir="ltr">' in s:
        s=s.replace('<bdi dir="ltr"><bdi dir="ltr">','<bdi dir="ltr">'); dup+=1
    s=re.sub(r'(</bdi>)</bdi>',r'\1',s) if '</bdi></bdi>' in s else s
    # 2) فاصل بين التاريخ و«نطاق»
    n=s.count('<br><small class="muted">'); s=s.replace('<br><small class="muted">','<br> <small class="muted">'); glue+=n
    # 3) ترتيب صفوف كل جدول
    def fix_table(m):
        nonlocal sorted_tables
        body=m.group(2)
        rows=re.findall(r'<tr>.*?</tr>',body,re.S)
        if len(rows)<3: return m.group(0)
        head=[r for r in rows if '<b>' in r][:1]
        data=[r for r in rows if r not in head]
        keys=[]
        for r in data:
            c=re.search(r'<td[^>]*>(.*?)</td>',r,re.S)
            keys.append(dkey(re.sub(r'<[^>]+>','',c.group(1))) if c else None)
        valid=[k for k in keys if k]
        if len(valid)<2 or valid==sorted(valid): return m.group(0)
        order=sorted(range(len(data)), key=lambda i: (keys[i] is None, keys[i] or (9999,99,99)))
        sorted_tables+=1
        pre=body[:body.find(rows[0])]; post=body[body.rfind(rows[-1])+len(rows[-1]):]
        return m.group(1)+pre+''.join(data[i] for i in order)+post+m.group(3)
    s=re.sub(r'(<table class="tbl"[^>]*><tbody>)(.*?)(</tbody>)',fix_table,s,flags=re.S)
    if s!=orig: open(f,'w',encoding='utf-8').write(s)
    return sorted_tables,glue,dup
tot=[0,0,0]
for f in ['dates/index.html']+sorted(glob.glob('dates/*/index.html')):
    a,b,c=fix_file(f)
    if a or b or c: print(f,'| جداول اترتبت:',a,'| فواصل:',b,'| bdi مكرر:',c)
    tot[0]+=a; tot[1]+=b; tot[2]+=c
print('الإجمالي: جداول',tot[0],'| فواصل',tot[1],'| bdi',tot[2])
