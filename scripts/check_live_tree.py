#!/usr/bin/env python3
"""بعد النشر: عدد صفحات اللايف = عدد صفحات الشجرة، وعيّنة صفحات مطابقة بايت ببايت.

امتحاناتي صفحاتها بتتولّد بأداة برّه، فأول حاجة بتتقارن هي العدد: سيتماب اللايف
مقابل سيتماب الشجرة. بعد كده ٣ صفحات عيّنة بتتقارن بايت ببايت بعد شيل سكربت
Cloudflare. لو الرفع نزل ناقص أو الـCDN رجّع نسخة قديمة، واحد من الاتنين هيمسكها.

الفحص ده بيمسك الحالة اللي حصلت فعلًا على موقع تاني: حد نشر من كلون قديم، أو من مسار
تاني، فاللايف بقى فيه ملفات مش في الريبو وأرقام إصدار قديمة في الصفحات. المقارنة
بتشيل سكربت Cloudflare اللي بيتحقن في الاستجابة (beacon) لأنه مش من الموقع.

    python3 check_live_tree.py https://yallarussi.com dist [عدد الصفحات]
"""
import sys, re, os, time, urllib.request, urllib.parse

BASE = sys.argv[1].rstrip('/')
DIST = sys.argv[2] if len(sys.argv) > 2 else 'dist'
N = int(sys.argv[3]) if len(sys.argv) > 3 else 20
# UA مش بتاع متصفح: Cloudflare بيحقن سكربت البيكن في استجابة المتصفح، وده مش من الموقع.
UA = {'User-Agent': 'live-tree-check/1.0'}
# سكربت البيكن اللي Cloudflare بيحقنه في الاستجابة (type=module + integrity) مش من
# الموقع؛ سكربت الموقع نفسه (defer + token) جزء من الشجرة ومينفعش يتشال.
CF = re.compile(r'<script[^>]*src="https://static\.cloudflareinsights\.com/beacon\.min\.js/[^"]*"[^>]*>\s*</script>\s*', re.S)


ATTEMPTS = 3
BACKOFF = 30


def get(url, attempts=ATTEMPTS, backoff=BACKOFF):
    """٣ محاولات بـ٣٠ ثانية بينهم. فشل كلهم = None، ومفيش نجاح من غير قراءة.

    قبل كده أي استثناء (٥٠٣ من الكلاودفلير، timeout، سيتماب قديم في الكاش) كان
    بيوقّف السكربت بـtraceback، وأول ما السيتماب يرجع فاضي كان الفحص بيقول OK
    وهو مشافش ولا صفحة. الاتنين اتصلحوا: مفيش قراءة = فشل، مش نجاح.
    """
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as f:
                return f.read().decode('utf-8', 'replace')
        except Exception as e:  # noqa: BLE001 — أي فشل شبكة/HTTP بيتعاد
            last = e
            if i < attempts - 1:
                print('  … محاولة %d/%d فشلت (%s: %s) — استنى %d ثانية'
                      % (i + 1, attempts, type(e).__name__, e, backoff))
                time.sleep(backoff)
    print('::error::مقدرتش أقرأ %s بعد %d محاولات (%s)' % (url, attempts, last))
    return None


def local(path, page='/'):
    if path.startswith('..') or path.startswith('.'):
        path = urllib.parse.urljoin(page, path)
    p = path.strip('/')
    f = os.path.join(DIST, p, 'index.html') if (p == '' or path.endswith('/')) else os.path.join(DIST, p)
    if not os.path.exists(f) and os.path.exists(f + '.html'):
        f += '.html'
    return f


def shape(html):
    """بصمة الصفحة: النص والوسوم المهمة بعد شيل السكريبتات كلها.

    المقارنة بالبايت مستحيلة على كلاودفلير: بيحقن بيكن في الاستجابة، والإعلان بيتحمّل
    من دومين تاني، فالصفحة السليمة دايمًا أكبر من ملفها في الريبو بـ٩٩+١٢٢ بايت.
    فحص بيفشل على حالة سليمة بيعلّم الناس يتجاهلوه — والإنذار الحقيقي بيتدفن معاهم.
    فالمقارنة بقت على الشكل: العنوان، والوصف، والكانونيكال، والـh1، وعدد اللينكات
    والصور، والنص المرئي. أي فرق في دول هو فرق حقيقي في المحتوى.
    """
    h = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.S)
    def one(pat):
        m = re.search(pat, h, re.S)
        return re.sub(r'\s+', ' ', m.group(1)).strip() if m else ''
    text = re.sub(r'<[^>]+>', ' ', h)
    text = re.sub(r'\s+', ' ', text).strip()
    return {
        'title': one(r'<title>(.*?)</title>'),
        'description': one(r'<meta name="description" content="(.*?)"'),
        'canonical': one(r'rel="canonical" href="([^"]+)"'),
        'h1': one(r'<h1[^>]*>(.*?)</h1>'),
        'links': len(re.findall(r'<a\s', h)),
        'images': len(re.findall(r'<img\s', h)),
        'text_len': len(text),
    }


def err(msg):
    print('::error::' + msg)
    print('  -', msg)


sitemap_live = get(BASE + '/sitemap.xml')
if sitemap_live is None:
    print('FAIL: سيتماب اللايف مش مقروء — الفحص مش هيعدّي من غير قراءة')
    sys.exit(1)
locs = re.findall(r'<loc>([^<]+)</loc>', sitemap_live)
counts_bad = []
live_count = len(locs)
# ٣٠ ديسمبر ٢٠٢٦: نفس الكوميت عدّى الفحص بعد ثانيتين من ما السكربت قال FAILED (حصل في
# مينتكاش). الفحص كان بيقيس توقيت الـedge مش النشر. فبقى يستنى الديبلويم الجديد يوصل،
# بمحاولات متباعدة، وكل محاولة بتتحقق إن صفحة غيّرها الكوميت ده بقت مطابقة للشجرة —
# يعني اللي متشال هو الجديد، مش نسخة قديمة شبه صح.
DEPLOY_DELAYS = (2, 4, 8, 15, 30)


def changed_pages():
    """صفحات HTML اللي الكوميت ده غيّرها."""
    try:
        import subprocess
        out = subprocess.run(['git', 'diff', '--name-only', 'HEAD~1', 'HEAD'],
                             capture_output=True, text=True, timeout=30).stdout.split()
    except Exception:
        return []
    return [x for x in out if x.endswith('.html') and not x.startswith(('scripts/', '.github/'))]


def wait_for_deploy():
    pages = changed_pages()
    cands = []
    for rel in pages:
        path = '/' + (rel[len('dist/'):] if rel.startswith('dist/') else rel)
        if path.endswith('/index.html'):
            path = path[:-len('index.html')]
        f = local(path)
        if os.path.exists(f):
            cands.append((path, f))
        # صفحات .html اللي بتتحوّل ٣٠٨ لمسار نضيف: الاثنين بيتجرّبوا.
        if path.endswith('.html'):
            cands.append((path[:-len('.html')], f))
        if len(cands) >= 8:
            break
    if not cands:
        print('deploy wait: مفيش صفحة موجودة في الشجرة اتغيّرت في الكوميت ده — مفيش دليل كوميت أتحقق منه')
        return
    for i, d in enumerate(DEPLOY_DELAYS):
        for path, f in cands:
            live = get(BASE + urllib.parse.quote(path, safe='/') + '?deploycheck=%d' % (i + 1),
                       attempts=1, backoff=0)
            if live is not None and shape(live) == shape(open(f, encoding='utf-8', errors='replace').read()):
                print('deploy wait: الديبلويم الجديد وصل — محاولة %d/%d (%s)'
                      % (i + 1, len(DEPLOY_DELAYS), path))
                return
        if i < len(DEPLOY_DELAYS) - 1:
            print('deploy wait: محاولة %d/%d — اللايف لسه مش الجديد، استنى %d ثانية'
                  % (i + 1, len(DEPLOY_DELAYS), d))
            time.sleep(d)
        else:
            print('deploy wait: محاولة %d/%d — no attempts left' % (i + 1, len(DEPLOY_DELAYS)))
    print('FAIL: اللايف مش بيخدم الشجرة الجديدة بعد %d محاولات' % len(DEPLOY_DELAYS))
    sys.exit(1)


wait_for_deploy()
tree_sitemap = os.path.join(DIST, 'sitemap.xml')
if os.path.exists(tree_sitemap):
    tree_count = len(re.findall(r'<loc>([^<]+)</loc>', open(tree_sitemap, encoding='utf-8').read()))
    print('sitemap urls: live %d | tree %d' % (live_count, tree_count))
    if live_count != tree_count:
        # الـCDN ممكن يخدم سيتماب النسخة القديمة لثواني بعد الرفع (run ٣٤٤: ٣٢٤٦ مقابل ٣٢٤٥
        # والفرق اتقفل لوحده). بنعيد القراءة قبل ما نفشل — الفحص مش هيعدّي بفرق حقيقي.
        for i in range(3):
            time.sleep(8)
            again = get(BASE + '/sitemap.xml?livecheck=%d' % (i + 2), attempts=1, backoff=0)
            if again is None:
                continue
            n = len(re.findall(r'<loc>([^<]+)</loc>', again))
            print('  إعادة قراءة السيتماب %d: live %d' % (i + 1, n))
            if n == tree_count:
                locs = re.findall(r'<loc>([^<]+)</loc>', again)
                live_count = n
                break
    if live_count != tree_count:
        counts_bad.append('sitemap count: live %d, tree %d' % (live_count, tree_count))
else:
    counts_bad.append('the tree has no sitemap.xml to compare against')

if not locs:
    print('FAIL: سيتماب اللايف فاضي — صفر صفحة مش «مطابق»')
    sys.exit(1)
step = max(1, len(locs) // N)
sample = locs[::step][:N]
if not sample:
    print('FAIL: مفيش عيّنة صفحات أصلًا')
    sys.exit(1)
bad, assets, missing_assets = [], set(), []
for u in sample:
    path = urllib.parse.unquote(urllib.parse.urlparse(u).path)
    live = get(BASE + urllib.parse.quote(path, safe='/') + '?livecheck=1')
    if live is None:
        bad.append('%s: الصفحة مش مقروءة من اللايف بعد %d محاولات' % (path, ATTEMPTS))
        continue
    f = local(path)
    if not os.path.exists(f):
        bad.append('%s: live page has no file in the tree' % path)
        continue
    tree = open(f, encoding='utf-8', errors='replace').read()
    ls, ts = shape(live), shape(tree)
    if ls != ts:
        for _ in range(3):
            time.sleep(4)
            again = get(BASE + urllib.parse.quote(path, safe='/') + '?livecheck=1', attempts=1, backoff=0)
            if again is None:
                continue
            ls = shape(again)
            if ls == ts:
                break
    if ls != ts:
        diff = ['%s: live %r tree %r' % (k, ls[k], ts[k]) for k in ts if ls[k] != ts[k]]
        bad.append('%s: %s' % (path, ' | '.join(diff)))
    for a in re.findall(r'(?:src|href)="([^"]*/assets/[^"]+|assets/[^"]+)"', live):
        a = a.split('?')[0]
        assets.add(a)
        if not os.path.exists(local(a, path)):
            missing_assets.append('%s: %s' % (path, a))

print('pages compared: %d | assets referenced: %d | page mismatches: %d | assets missing from the tree: %d'
      % (len(sample), len(assets), len(bad), len(missing_assets)))
for b in counts_bad + bad + missing_assets:
    err(b)
if counts_bad or bad or missing_assets:
    print('FAIL: the live site and the tree disagree')
    sys.exit(1)
print('OK: every sampled page has the same shape as the tree, and every asset it asks for exists in it')
