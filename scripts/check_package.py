# -*- coding: utf-8 -*-
"""بوابة الحزمة: تشتغل مستقلة على الملفات التلاتة. أي فشل = البناء يفشل."""
import json, sys, os

D = os.path.dirname(os.path.abspath(__file__))
pages = json.load(open(os.path.join(D, "pages.json"), encoding="utf-8"))
hubs = json.load(open(os.path.join(D, "hubs.json"), encoding="utf-8"))
sn = json.load(open(os.path.join(D, "special-needs.json"), encoding="utf-8"))
wall = open("/downloads/sib/wall1438.tsv", encoding="utf-8").read() if os.path.isfile("/downloads/sib/wall1438.tsv") else ""

f = []
if len(pages) != 22: f.append("عدد الصفحات %d مش ٢٢" % len(pages))
if len({p["id"] for p in pages}) != len(pages): f.append("id مكرر")
if len({p["title"] for p in pages}) != len(pages): f.append("عنوان مكرر")
if len({p["url_path"] for p in pages}) != len(pages): f.append("مسار مكرر")
if len(hubs) != 6: f.append("عدد بلوكات الصفوف %d مش ٦" % len(hubs))
if sum(h["count"] for h in hubs) != len(pages): f.append("مجموع بلوكات الصفوف مش ٢٢")
if sn["added"] != 4: f.append("قسم الاحتياجات مش ٤")
if sn["total_before"] != 442 or sn["total_after"] != 446: f.append("أرقام قسم الاحتياجات غلط")

for p in pages:
    for k in ("grade", "grade_label", "subject_label", "school_year", "year_source", "term",
              "admin", "governorate", "file_url", "archive_url", "source_page", "type_label", "title"):
        if not p.get(k): f.append("%s: فاضي %s" % (p["id"], k))
    if not p["file_bytes"] or p["file_bytes"] < 100000: f.append("%s: حجم الملف %s" % (p["id"], p["file_bytes"]))
    if p["year_source"] not in ("paper", "ministry_table"): f.append("%s: year_source غلط" % p["id"])
    if p["year_source"] == "ministry_table" and "من جدول الوزارة" not in p["year_note"] and "جدول الوزارة" not in p["year_note"]:
        f.append("%s: سنة من الجدول من غير ما الصفحة تقول" % p["id"])
    if p["year_source"] == "paper" and p["year_note"]:
        f.append("%s: سنة من الورقة وعليها ملاحظة جدول" % p["id"])
    if p["sn_category"] and not p["sn_variant"]: f.append("%s: فئة من غير الصيغة المطبوعة" % p["id"])
    if not p["url_path"].startswith("/w/"): f.append("%s: مسار بره /w/" % p["id"])
    if p["id"] in wall: f.append("%s: id موجود في الموقع قبل كده" % p["id"])

sig = {}
for p in pages:
    sig.setdefault((p["subject_label"], p["grade"], p["school_year"], p["term"], p["file_name"]), []).append(p["id"])
for k, v in sig.items():
    if len(v) > 1: f.append("بصمة مكررة %s" % (k,))

print(("PASS — %d صفحة · %d بلوك صف · احتياجات %d/%d" % (len(pages), len(hubs), sn["added"], sn["total_after"])) if not f else "FAIL\n- " + "\n- ".join(f))
sys.exit(0 if not f else 1)
