#!/usr/bin/env bash
# emtehanaty deploy, with its gates wired in.
#
# A gate that the deploy does not call is a file, not a gate. Everything here runs before anything
# ships, and any failure stops the deploy:
#
#   1. gate_title_glue.py        - titles and h1s are real language: no glued words, no unbalanced
#                                  parentheses, no digit stuck to a letter.
#   2. the six tree gates        - doctype, index type, index sync, subject consistency, year
#                                  ranges, hosted files.
#
# Usage: bash /tmp/emts-deploy2.sh
set -euo pipefail
cd /tmp/e3

echo "== build: ?v= على style.css من هاش الملف"
python3 scripts/bump_asset_version.py dist

echo "== build: كل ملف غير HTML في dist يبقى نسخة من المصدر"
python3 scripts/sync_dist_static.py dist

echo "== build: sitemap + search index من الشجرة"
python3 scripts/sync_desc_meta.py dist
python3 scripts/build_kind_vocab.py
python3 scripts/build_sitemap.py dist || { echo "STOP: sitemap build failed. Nothing was deployed."; exit 1; }
cp sitemap.xml dist/sitemap.xml
python3 scripts/build_search_index.py | tail -2 || { echo "STOP: search index build failed. Nothing was deployed."; exit 1; }
cp assets/data/search-index.json dist/assets/data/search-index.json

echo "== build: حلقة الصف والبلوكين على كل /w/"
python3 scripts/build_related.py

echo "== build: المواعيد والتقييمات على صفحات الصفوف"
python3 scripts/build_grade_nav.py | tail -2

echo "== build: /g/ — كل الصفوف"
python3 scripts/build_g_hub.py

echo "== build: الفهرس يعرض كل ولاده"
python3 scripts/build_index_complete.py | tail -3

echo "== build: /assessments/ index"
python3 scripts/build_assessments_index.py dist || { echo "STOP: assessments index build failed. Nothing was deployed."; exit 1; }

echo "== build: بلوك لينكات المحافظات + سطور الإلزام (idempotent — أي rebuild بيمسحهم)"
python3 scripts/gov_internal_links.py | tail -1
python3 scripts/gov_notes.py | tail -1

echo "== report (not a gate yet): pages whose year their own file does not show"
python3 scripts/check_year_evidence.py dist --limit=20 || true

echo "== gate 1/2: titles"
python3 scripts/gate_title_glue.py dist || { echo "STOP: gate_title_glue failed. Nothing was deployed."; exit 1; }
python3 scripts/gate_titles.py dist scripts/title-rewrite.csv || { echo "STOP: gate_titles failed. Nothing was deployed."; exit 1; }
python3 scripts/gate_faq_consistency.py || { echo "STOP: the FAQ answer is not the same on all 9 pages. Nothing was deployed."; exit 1; }
python3 scripts/build_dates.py --check || { echo "STOP: the /dates/ date is not generated from the data. Nothing was deployed."; exit 1; }
python3 scripts/gate_dates_labels.py dist || { echo "STOP: gate_dates_labels failed. Nothing was deployed."; exit 1; }
python3 scripts/gate_counts.py dist || { echo "STOP: gate_counts failed. Nothing was deployed."; exit 1; }
echo "== تحذير العدّادات مقابل المعروض (strict — مش حاجز)"
python3 scripts/gate_counts.py dist --strict || { echo "STOP: عدّاد بيخالف المعروض في صفحة مش في قايمة التحذير. مفيش نشر."; exit 1; }

echo "== تحذير bidi (مش حاجز بعد): قيم أرقام+رموز بره bdi ltr"
python3 scripts/gate_bidi_values.py dist/dates || true

echo "== gate 2/2: the tree"
for g in gate_doctype gate_orphans gate_index_type gate_index_sync gate_subject_consistency gate_year_ranges gate_hosted_files gate_paper_years gate_assessment_links gate_paper_has_file gate_ops_guard gate_special_answer_pages gate_paper_text gate_kind_vocab gate_desc_quality gate_index_cover gate_desc_meta_sync gate_perf gate_dates_dupes gate_rights_claims gate_asset_version gate_links_subject gate_pdf_complete gate_source_link gate_type_title gate_links_language gate_grade_tables gate_sched_rows gate_sitemap_hub_parity gate_panel_consistency gate_dist_sync gate_g_hub gate_internal_links gate_index_complete gate_gov_links gate_desc_type_sync gate_dates_to_library; do
  if ! out=$(python3 "scripts/$g.py" dist 2>&1); then
    echo "FAIL $g: $out" | head -3
    echo "STOP: $g failed. Nothing was deployed."
    exit 1
  fi
done
echo "OK: all tree gates passed"

export CLOUDFLARE_API_TOKEN="${CLOUDFLARE_API_TOKEN:-$(cat /home/sandbox/.vault/cloudflare-api-token-mintkash-reliability-d1-pages-workers-72cace/password)}"
export CLOUDFLARE_ACCOUNT_ID="${CLOUDFLARE_ACCOUNT_ID:-8c551e84b4d76e31e0f0634dee2ad4a7}"

npx --yes wrangler@4 pages deploy dist --project-name=emtehanaty --branch=main \
  --commit-hash="$(git rev-parse HEAD)" --commit-message="$(git log -1 --format=%s)" 2>&1 | tail -3
echo "== post-deploy: every sitemap URL answers 200 with no redirect"
python3 scripts/gate_sitemap_live.py || { echo "STOP: gate_sitemap_live failed after the deploy. The deploy is not finished."; exit 1; }

echo "== post-deploy: /w/ pages linked from a grade page are in the sitemap, and every sitemap URL is 200"
python3 scripts/check_w_orphans.py --strict --sitemap-file dist/sitemap.xml || { echo "STOP: check_w_orphans failed after the deploy. The deploy is not finished."; exit 1; }

echo DONE
