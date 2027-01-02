#!/usr/bin/env bash
# نشر مباشر على Cloudflare Pages — من غير GitHub Actions.
#
# ليه: ٣٠ ديسمبر ٢٠٢٦، Actions وقف على الريبو ده والريبو التاني برسالة
# «recent account payments have failed or your spending limit needs to be increased».
# الريبوهات الخاصة بتستهلك دقايق من حصة الخطة المجانية، ولما تخلص مفيش نشر.
# السكربت ده بيعمل نفس اللي بيعمله الـworkflow: يبني staging، يشغّل المولّدات،
# يشغّل البوابات، ينشر، ويتحقق من الدومين. أي بوابة تفشل = مفيش نشر.
#
# الاستخدام:  bash scripts/deploy-direct.sh [--check-only]
#
# التوكن: من CLOUDFLARE_API_TOKEN، وإلا من الملف اللي في CLOUDFLARE_TOKEN_FILE.
set -euo pipefail
cd "$(dirname "$0")/.."

ACCOUNT="${CLOUDFLARE_ACCOUNT_ID:-8c551e84b4d76e31e0f0634dee2ad4a7}"
PROJECT="${PAGES_PROJECT:-emtehanaty}"
DOMAIN="${PAGES_DOMAIN:-https://emtehanaty.com}"
AD_KEY="48ccd67ad2223a1a03cfc9fc9bf06224"
TOKEN="${CLOUDFLARE_API_TOKEN:-}"
# مسار ملف التوكن بيتحدد من CLOUDFLARE_TOKEN_FILE — مش مكتوب في الريبو.
if [ -z "$TOKEN" ] && [ -n "${CLOUDFLARE_TOKEN_FILE:-}" ] && [ -f "$CLOUDFLARE_TOKEN_FILE" ]; then
  TOKEN="$(cat "$CLOUDFLARE_TOKEN_FILE")"
fi
[ -n "$TOKEN" ] || { echo "FAIL: مفيش توكن كلاودفلير (CLOUDFLARE_API_TOKEN)"; exit 1; }

say() { printf '%s\n' "$*"; }

say "١) الإصلاحات والمولّدات (نفس ترتيب الـworkflow)"
python3 scripts/build_page_dates.py >/dev/null
python3 scripts/gov_notes.py --apply >/dev/null
python3 scripts/render_paper_text.py --apply >/dev/null
python3 scripts/render_block_only.py --apply >/dev/null
python3 scripts/gen_faq_all.py --apply >/dev/null
python3 scripts/gov_page_rows.py --apply >/dev/null
python3 scripts/fix_paper_file_urls.py --write >/dev/null
# الفهرس بيتكتب في الشجرة نفسها، فلازم يتعمل قبل نسخ staging
python3 scripts/build_search_index.py >/dev/null
say "٢) بناء staging من الشجرة (نسخة، مش نقل)"
rm -rf dist && mkdir dist
tar -c --exclude=./.git --exclude=./dist --exclude=./.github \
        --exclude=./.assetsignore --exclude=./DECISIONS.md --exclude=./README.md \
        --exclude=./.gitignore --exclude=./scripts --exclude=./gen --exclude=./docs . | tar -x -C dist
for p in .git .github .assetsignore DECISIONS.md README.md scripts gen docs; do
  [ -e "dist/$p" ] && { echo "FAIL: $p دخل staging"; exit 1; }
done
[ -e dist/index.html ] || { echo "FAIL: index.html مش موجود"; exit 1; }
say "   ملفات: $(find dist -type f | wc -l)"

python3 scripts/build_bac_page.py --apply >/dev/null
python3 scripts/build_subject_index.py dist | tail -1
# الفهرس بيتولّد من الشجرة النهائية: صفحات /idx/ بتتكتب في الخطوة اللي فوق، فالفهرس
# اللي اتعمل قبلها كان ناقصها (٦ صفحات sng3s). الترتيب هنا جزء من القاعدة.
python3 scripts/build_search_index.py >/dev/null
cp assets/data/search-index.json dist/assets/data/search-index.json
python3 scripts/append_idx_to_index.py dist
python3 scripts/build_published_dates.py dist
python3 scripts/build_sitemap.py dist | head -1
python3 scripts/build_hub_counts.py dist | tail -1
python3 scripts/build_gov_desc.py dist >/dev/null
python3 scripts/build_gov_nonadded.py --apply dist >/dev/null
python3 scripts/bump_asset_version.py dist >/dev/null
python3 scripts/ad-slot.py apply dist --key "$AD_KEY" --insert-if-missing | tail -1
# «آخر تحديث للبيانات» على /dates/ بيتولّد من sources_reviewed. قبل التحويل عشان
# الأرقام تطلع عربية-هندية من المولّد نفسه، والبوابة (check-gen-drift) بتقارن بالداتا.
python3 scripts/build_dates.py | tail -1
# نوع كل صفحة صريح (هاب/وحدة) — البوابات بتقراه، ومفيش افتراضي (قرار ٢ يناير ٢٠٢٧)
python3 scripts/build_page_types.py dist | tail -1
# هيدر الوحدة من عناصرها، أجزاء مش جملة (قرار ٢ يناير ٢٠٢٧) — بعد آخر مولّد
# محتوى وقبل تحويل الأرقام، عشان الأرقام تطلع عربية من المولّد نفسه.
python3 scripts/build_unit_header.py dist --prose --apply | tail -1
python3 scripts/apply_arabic_digits.py dist
# BreadcrumbList من نفس مصفوفة الكرامب الظاهر (قرار ٢ يناير ٢٠٢٧)
python3 scripts/build_breadcrumbs.py dist --apply | tail -1

say "٢ب) كانونيكال الـ١٨٣ صفحة /idx/ المكرّرة — كلها أو مفيش حاجة"
python3 gen/run_idx_canonical.py --build-dir dist || { echo "FAIL: خطوة الكانونيكال وقفت — مفيش نشر"; exit 1; }

say "٣) البوابات — أي واحدة تفشل بتوقف النشر"
GATES=(
  "gate_sitemap_ascii.py dist"
  "gate_subject_links.py dist"
  "gate_counts_idempotent.py dist"
  "gate_counts.py dist --strict"
  # هيدر /g/: الرقم في الهيدر = عدد العناصر اللي تحته. القاعدة من check_counts (نفس قاعدة gate_counts).
  # gate_h2sub اتقاعدت ٢ يناير ٢٠٢٧: gate_header_counts بتشوف كل اللي بتشوفه وزيادة
  # (٤ عيوب من ٤ مقابل ٢ من ٤ على نفس الـbase) — ومتعرفش «أوراق رسمية».
  "gate_faq_visible.py dist"
  "gate_latin_digits.py dist"
  "gate_header_counts.py dist"
  "gate_internal_links.py dist"
  "gate_title_kind.py dist"
  "gate_paper_years.py dist"
  "check_years.py dist"
  "gate_year_block.py dist"
  "check_embeds.py dist"
  "gate_dates_gov_rows.py dist"
  "gate_page_numbers.py dist/dates/gov"
  "gate_doctype.py dist"
  "ad-slot.py check dist --key $AD_KEY"
  "gate_gov_meta.py --dir dist/dates/gov"
  "gate_gov_labels.py"
  "check_page_loss.py dist"
  "gate_h1_unique.py dist"
  "gate_hub_first_date.py dist"
  "gate_source_caveat.py dist/dates/gov"
  "gate_gov_xlinks.py dist"
  "gate_first_exam_line.py dist/dates/index.html"
  "gate_gov_inbound.py dist"
  "gate_gov_one_family.py dist"
  "gate_gov_dups.py dist"
  "gate_asset_version.py dist"
  "gate_paper_claims.py dist"
  "gate_paper_text.py dist"
  "gate_hub_cards_unique.py dist"
  "gate_search_paths.py dist"
  "gate_search_urls.py dist"
  "check_search_index.py dist"
  "build_app_data.py --check"
  "check_mirror_files.py dist"
  "apply_titles.py --check"
)
failed=0
for g in "${GATES[@]}"; do
  if out=$(python3 scripts/$g 2>&1); then
    say "   ok   $g"
  else
    say "   FAIL $g :: $(printf '%s' "$out" | tail -1)"
    failed=$((failed+1))
  fi
done
[ "$failed" -eq 0 ] || { echo "FAIL: $failed بوابة فشلت — مفيش نشر"; exit 1; }

if [ "${1:-}" = "--check-only" ]; then
  say "check-only: البوابات عدّت، والنشر ماتعملش"
  exit 0
fi

say "٤) النشر على Pages (project=$PROJECT)"
CLOUDFLARE_API_TOKEN="$TOKEN" CLOUDFLARE_ACCOUNT_ID="$ACCOUNT" \
  npx --yes wrangler@3 pages deploy dist --project-name "$PROJECT" --branch main --commit-dirty=true 2>&1 | tail -3

say "٥) تحقق من الدومين"
sleep 5
loc=$(curl -s "$DOMAIN/sitemap.xml?cb=$RANDOM" | grep -c '<loc>' || true)
say "   sitemap: $loc رابط"
say "   /dates/ سطر المصدر: $(curl -s "$DOMAIN/dates/?cb=$RANDOM" | grep -c 'كتاب الإحصاء السنوي' || true)"
say "   /bac/: $(curl -s "$DOMAIN/bac/?cb=$RANDOM" | grep -o '<bdi dir="ltr">[٠-٩]*</bdi> ملف' | head -1)"
say "٦) كانونيكال الـ١٨٣ على اللايف"
if ! python3 gen/verify_idx_canonical.py; then
  echo "FAIL: كانونيكال الـ١٨٣ مش مظبوط على اللايف"
  exit 1
fi

say "خلص. لو الأرقام مش زي المتوقع، اللايف مش الشجرة — قول كده."
