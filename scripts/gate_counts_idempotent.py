#!/usr/bin/env python3
"""gate_counts_idempotent — تشغيل كاتب العدّادات على الشجرة لازم ميغيّرش حاجة.

لو الكاتب غيّر صفحة واحدة، يبقى الكاتب شايف الصفحة غير اللي شافتها البوابة:
إما الحساب مختلف بين الاتنين، أو الصفحة بتتكتب بمصدر تاني. الحالة اللي عملت البوابة:
الكاتب كان بيكتب ٩٠ مكان ٩١ و١٠ مكان ٥ على g/g3s، والبوابة كانت بتفشل في كل ديبلوي
أو (أسوأ) الصفحة كانت بتترجع لرقم غلط في كل بناء.

الطريقة: نسخة من الشجرة في مجلد مؤقت، الكاتب بيشتغل عليها، وبعدين مقارنة بايت ببايت
مع الأصل. الشجرة الأصلية مابتتلمسش.

    python3 scripts/gate_counts_idempotent.py dist
Exit 0 = الكاتب مش بيغيّر ولا صفحة. 1 = فيه فرق (ومطبوع إيه هو).
"""
import filecmp, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def main(root='dist'):
    if not os.path.isdir(root):
        print('FAIL: مفيش شجرة في %s' % root, file=sys.stderr)
        return 1
    tmp = tempfile.mkdtemp(prefix='counts-idem-')
    try:
        copy = os.path.join(tmp, 'dist')
        shutil.copytree(root, copy)
        r = subprocess.run([sys.executable, os.path.join(HERE, 'build_hub_counts.py'), copy],
                           capture_output=True, text=True)
        if r.returncode != 0:
            print('FAIL: الكاتب نفسه فشل: %s' % (r.stderr.strip()[:300] or r.stdout.strip()[:300]), file=sys.stderr)
            return 1
        changed = []
        for dp, dirs, fn in os.walk(copy):
            dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules')]
            for f in fn:
                if not f.endswith('.html'):
                    continue
                a = os.path.join(dp, f)
                b = os.path.join(root, os.path.relpath(a, copy))
                if not os.path.exists(b) or not filecmp.cmp(a, b, shallow=False):
                    changed.append(os.path.relpath(a, copy).replace(os.sep, '/'))
        for rel in changed[:25]:
            print('  FAIL %s — الكاتب بيغيّرها في كل بناء' % rel, file=sys.stderr)
        if changed:
            print('FAIL: الكاتب والبوابة مش متفقين على %d صفحة' % len(changed), file=sys.stderr)
            return 1
        print('OK: تشغيل الكاتب على الشجرة غيّر ٠ صفحة')
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
