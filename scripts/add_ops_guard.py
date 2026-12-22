#!/usr/bin/env python3
"""يستبدل سكريبت البيكن (بأي شكل) في كل صفحة HTML بحمّال محروس بكوكي.

    python3 scripts/add_ops_guard.py [--dry]

السبب: زياراتنا إحنا (متصفح سحابي من أمريكا) بتتحسب زوار حقيقيين في Web Analytics.
يلا روسي عنده استثناء كوكي `yr_ops`؛ امتحاناتي ماعندهوش. السكربت ده بيعمل نفس الحاجة:
لو كوكي `emt_ops=1` أو `yr_ops=1` موجود، البيكن مايتحمّلش خالص.

العلامة: `?ops=1` في الرابط بيحط الكوكي، فمتصفحنا يتعلّم مرة واحدة.
"""
import glob, os, re, sys

TOKEN = '683b8ec3cae1435eb88e68a5fa929f69'
MARK = '<!-- analytics (guarded) -->'
GUARD = MARK + """
<script>
(function () {
  try {
    if (/(?:^|;\\s*)(?:emt_ops|yr_ops)=1(?:;|$)/.test(document.cookie)) return;
    if (/[?&]ops=1(?:&|$)/.test(location.search)) {
      document.cookie = 'emt_ops=1;path=/;max-age=31536000;samesite=lax';
      return;
    }
  } catch (e) { /* كوكيز مقفولة: نعدّ عادي */ }
  var s = document.createElement('script');
  s.src = 'https://static.cloudflareinsights.com/beacon.min.js';
  s.setAttribute('data-cf-beacon', '{"token": "%s"}');
  s.defer = true;
  document.head.appendChild(s);
})();
</script>
""" % TOKEN

TAG = re.compile(r'<script[^>]*src=[\'"]https://static\.cloudflareinsights\.com/beacon\.min\.js[^\'"]*[\'"][^>]*>\s*</script>\s*', re.S)


def main(dry):
    files = [p for p in glob.glob('**/*.html', recursive=True) if not p.startswith('.git')]
    changed, already, untouched = 0, 0, 0
    for p in files:
        s = open(p, encoding='utf-8').read()
        if MARK in s:
            already += 1
            continue
        if 'cloudflareinsights.com/beacon.min.js' not in s:
            untouched += 1
            continue
        new, n = TAG.subn('', s)
        if n == 0:
            print('NO-TAG-BUT-MENTIONS', p)
            continue
        # ضع الحمّال مكان أول تاج اتشال (قبل </head> لو التاج كان في الهيد)
        new = new.replace('</head>', GUARD + '</head>', 1) if '</head>' in new else GUARD + new
        if not dry:
            open(p, 'w', encoding='utf-8').write(new)
        changed += 1
    print(f'files={len(files)} changed={changed} already={already} no_beacon={untouched} dry={dry}')


if __name__ == '__main__':
    main('--dry' in sys.argv)
