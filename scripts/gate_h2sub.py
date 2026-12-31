#!/usr/bin/env python3
"""gate_h2sub.py — جارد عدّادات `/g/` على نسخة البناء المحلية (`dist`).

القاعدة (ماين، ٢٥ ديسمبر ٢٠٢٦): أي عدّاد في هيدر أي صفحة `/g/` لازم يساوي عدد
العناصر اللي تحته، ووحدة العدّ لازم يقابلها قسم من نوعها.

⚠️ ليه ملفات مش HTTP: الإنتاج عليه سقف ١٥٠ طلب للسكربت، والفحص الكبير مكانه
`dist` أو الـpreview. الفحص المحلي على ١٩٧ صفحة مجاني، والفحص على الإنتاج عيّنة.

⚠️ السبب الجذري (يتكتب في NOTES عشان اللي يقرا بعد شهر): الهيدر `<p class="h2sub">`
كان **نص مكتوب بإيد**، والعناصر (`file-t`) بتتولّد من البيانات. مكانين للحقيقة،
فبيفضلوا صح وقت الكتابة ويبوظوا بعد أول إضافة أو حذف. الجارد ده بيمنع الرجوع.

⚠️ والقاعدة نفسها مش مكرّرة هنا: الجارد بينادي `check_counts.analyze()` — نفس
الدالة اللي بتفحص اللايف. لو القاعدة اتغيّرت، تتغيّر في مكان واحد.

الاستخدام:
    python3 gate_h2sub.py --dist /path/to/dist        # كل g/**/index.html
    python3 gate_h2sub.py --dist DIR --strict         # exit 1 لو فيه مخالفة
    python3 gate_h2sub.py --dist DIR --json
    python3 gate_h2sub.py --file page.html
"""
import argparse, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_counts


def iter_dist(dist):
    for root, _dirs, files in os.walk(dist):
        if "index.html" not in files:
            continue
        rel = os.path.relpath(root, dist).replace(os.sep, "/")
        if not (rel == "g" or rel.startswith("g/")):
            continue
        label = "/" + ("" if rel == "." else rel + "/")
        yield label, os.path.join(root, "index.html")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dist", help="مجلد dist")
    ap.add_argument("--file", help="صفحة HTML واحدة")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="exit 1 لو فيه مخالفة")
    args = ap.parse_args()
    if not args.dist and not args.file:
        ap.error("لازم --dist أو --file")

    targets = [("/" + os.path.basename(args.file), args.file)] if args.file else list(iter_dist(args.dist))
    violations, checked, skipped = [], 0, 0
    for label, fp in targets:
        try:
            with open(fp, encoding="utf-8") as f:
                s = f.read()
        except Exception as e:
            violations.append({"path": label, "error": str(e)[:80]})
            continue
        checked += 1
        try:
            r = check_counts.analyze(label, s)
        except Exception as e:
            violations.append({"path": label, "error": "analyze: " + str(e)[:70]})
            continue
        if r.get("error"):
            violations.append(r)
        elif r.get("problems"):
            violations.append(r)
        else:
            skipped += 1

    out = {"checked": checked, "clean": skipped, "violations": violations}
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        print(f"صفحات مفحوصة: {checked} · سليمة: {skipped} · مخالفات: {len(violations)}")
        for v in violations:
            if "error" in v:
                print(f"  ⚠️ {v['path']}: {v['error']}")
                continue
            print(f"  {v['path']}\n     الهيدر: {v.get('header')}\n     العناصر: {v.get('items')}  {v.get('types')}\n     {' · '.join(v['problems'])}")
    return 1 if (args.strict and violations) else 0


if __name__ == "__main__":
    sys.exit(main())
