# Knowledge Record Schema

**الحالة الافتراضية:** `DRAFT` ما لم يثبت غير ذلك. تُصنف كل مادة بحسب طبقتها، ومدرستها، ومفهومها، ومصدرها، ونطاقها، وحالة تحققها.

## حقول السجل المطلوبة

- `knowledge_id`: معرف ثابت وفريد مثل `K-YYYY-NNNN`.
- `title`: عنوان يصف الادعاء لا الاستنتاج النهائي.
- `claim_type`: أحد `FACT`, `INTERPRETATION`, `HYPOTHESIS`, `PROCEDURE`.
- `claim`: صياغة قابلة للفحص، لا وعد أو وصف تسويقي.
- `knowledge_layer`: `RAW_SOURCE`, `ORGANIZED_KNOWLEDGE`, أو `OPERATIONAL_KNOWLEDGE`.
- `verification_status`: إحدى الحالات المحددة في `PROJECT_CONFIG.yaml`.
- `school`: المدرسة أو `cross_school`; لا تسند اسم مدرسة إذا غابت خصائصها التعريفية.
- `concept_tags`: مصطلحات موحدة من `05_KNOWLEDGE_GRAPH/concepts.md`.
- `scope`: الأصل/النطاق/نوع السوق/الإطار/الفترة التي ينطبق عليها الادعاء.
- `conditions_and_invalidation`: ما يدعم التطبيق وما يبطله أو يحده.
- `evidence_grade`: `strong`, `moderate`, `weak`, أو `insufficient` مع سبب وصفي. هذه جودة دليل وليست احتمال ربح.
- `source_ids`: IDs من `04_RESEARCH/source_registry.csv` مع صفحة/وقت أو مقطع زمني.
- `related_ids`, `contradiction_ids`, `case_ids`, `experiment_ids`: روابط داخلية ثابتة.
- `created_at_utc`, `last_reviewed_at_utc`, `version`, `review_owner_or_pr`: تاريخ ومراجعة وإصدار.

## قواعد التصنيف

1. لا تخلط وجود الادعاء في مصدر مع صحته. الحرفي أو التفريغ يبقى `RAW_SOURCE`.
2. ادعاء لم يُختبر يبقى `DRAFT` أو `TESTABLE_HYPOTHESIS`؛ اختبار واحد أو نتيجة داخل العينة لا يكفي لاعتماده.
3. `VALIDATED_CANDIDATE` تعني تحققًا موصوفًا ومحدودًا، لا موافقة تشغيلية.
4. استخدم `APPROVED` فقط بعد مراجعة المالك ووجود التغيير على `main`.
5. `REJECTED` و`SUPERSEDED` يحتفظان بالسجل والرابط وسبب القرار.
6. يمكن لمفهوم واحد أن يظهر في مدارس متعددة؛ لا تُجبر تعريفات غير متطابقة على مصطلح موحد.
7. بيانات السعر والمصدر والمنصة لها تاريخ ونطاق. لا تسقط عليها نتائج من سوق آخر.

## الفهرسة

`knowledge_index.csv` هو فهرس قابل للفرز. يظل السجل التفصيلي ملف Markdown مستقلًا عند أهمية الشروط والحدود. استخدم معرف المصدر بدل تكرار بياناته، واستخدم IDs للعلاقات بدل استنتاجها من أسماء الملفات.