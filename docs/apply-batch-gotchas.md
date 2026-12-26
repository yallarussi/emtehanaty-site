# حزم `pages.json` — اللي بيتغيّر واللي بيتنسي

**التاريخ:** ٢٦ ديسمبر ٢٠٢٦ · **المصدر:** لفة تطبيق حزمة الـ٧ على `/w/`.

## `apply_batch.py` بيكتب في `w/` بس

`apply_batch.py <pkg>` بيعدّل **الصفحة المصدر** (`w/<slug>/index.html`) وبيكتب `data/doctype-verified.json` معاها.
**مش بيكتب في `dist/w/`.** أي تطبيق لازم معاه نسخ للـ`dist` قبل النشر:

```
python3 scripts/apply_batch.py /downloads/<pkg>
for s in $(jq -r '.[].p' /downloads/<pkg>/pages.json | sed 's|/w/||'); do cp w/$s/index.html dist/w/$s/index.html; done
```

**`gate_dist_sync` بيمسكها** — مسكها فعلًا في أول لفة النهاردة، ومن غير الحاجز ده كانت الصفحات هتتنشر بالقديم.

## اللي `apply_batch.py` بيعدّله

- `<title>` و`<h1>` (الـh1 بعد شيل «| امتحاناتي»).
- خانة «نوع الملف» + شيب النوع.
- خانة «المادة».
- `data/doctype-verified.json`.

## اللي **مش** بيعدّله — وكل واحد فيهم وقّف نشرة قبل كده

| الحقل | الأداة | الملاحظة |
|---|---|---|
| `<meta name="description">` و`og`/`twitter` | `fix_desc_type.py` قبل `apply_batch` | الوصف بيبدأ بالنوع، فأي تغيير نوع بيخلّيه قديم |
| الـ**breadcrumb** | مفيش | عنصر نصّي بيكرّر المادة — `gate_subject_consistency` بيمسكه |
| فهرس البحث `assets/data/search-index.json` | `build_search_index.py` | لازم يتولّد بعد التعديل، ويتنسخ للـ`dist` |
| `contentUrl` في JSON-LD | مفيش | بيشاور على ملف الوزارة، بيتغيّر لو الملف بقى محلي |

## ترتيب اللفة الكاملة

```
check_desc_stale.py <pkg>          # العدد قبل
snapshot_pages.py <pkg> before.json
apply_batch.py <pkg> --dry         # العدد
# موافقة
fix_desc_type.py <pkg>             # الوصف + og/twitter
apply_batch.py <pkg>
cp w/<slug>/index.html dist/w/<slug>/index.html
sync_desc_meta.py dist
build_search_index.py
snapshot_pages.py <pkg> after.json # الفرق هو التقرير
bash /tmp/emts-deploy2.sh
```

## قاعدة المادة

**المادة مش خانة عرض، دي لينك.** لو الحزمة بتقترح مادة مش موجودة كصفحة مادة في `/g/<grade>/`،
`gate_subject_consistency` هيرفض النشر — والرفض صح، لأن الـbreadcrumb هيودّي على صفحة تانية.

## تغيير المادة = ٤ تعديلات، مش تعديل واحد

| # | المكان | الأداة | إزاي تتعرف عليها قبل ما تنشر |
|---|---|---|---|
| ١ | خانة «المادة» | `apply_batch.py` | آلي |
| ٢ | الوصف و`og`/`twitter` | `fix_desc_type.py` | `check_desc_stale.py` بيعدّهم قبل |
| ٣ | الـbreadcrumb (نص + `href`) | `fix_breadcrumb.py` | `gate_subject_consistency` |
| ٤ | كارت الصفحة في صفحة المادة + عدّاد الصفحة | **بالإيد** | `gate_links_subject` + `gate_counts --strict` |

**وفيه خامس ظهر بعد النشر:** **كارت «كل أوراق <المادة>» في آخر صفحة الورقة — بيسمّي المادة القديمة وبيوصل على صفحتها.** `fix_breadcrumb.py` بقى بيغطيه، **بس أول مرة اتصلّح بالإيد بعد ما الدومين ورّى اللينك.**

**القاعدة: أي حزمة بتغيّر `subject` تفتح ٥ أبواب. التلاتة الأولى آلية، والرابعة بالإيد، والخامسة آلية من النهاردة.**

**اللي مش في الجدول هو اللي هيفاجئك — بعد كل نشر، افتح صفحتين من الدومين بعينك، مش بـ`grep` على اللي متوقع تلاقيه.**

## أي سطر بيمنع حاجة لازم يقول مصدره

`fix_desc_from_title.py` كان فيه `BANNED = ('ورقة امتحان', ...)` من غير مصدر، فمنع ٣٣٩ صفحة من
إن وصفها يتولّد من عنوانها — واللفظ مش ممنوع في أي بوابة. القاعدة اللي بتمنع حاجة لازم يتكتب
جنبها من فين جاية (`check_title_kind` في `gate_desc_quality.py` مثلًا)، وإلا بتبقى رأي بيتنفّذ
زي قانون. قبل ما تكتب شرط منع: دوّر على البوابة اللي بتمنعه. ملقيتها؟ يبقى مفيش منع.
