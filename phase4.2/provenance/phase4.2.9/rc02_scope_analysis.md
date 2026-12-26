# RC-02 — K-P4-001 scope-marker mismatch

## النتيجة

الاختلاف الحقيقي بين marker `ATI_SCOPE_V1` في `phase4.2/cards/K-P4-001.md` وبين `K-P4-001.json#/scope` محصور في `timeframe` و`units`. لا يظهر تعارض في بقية عناصر النطاق. فحص التساوي الحرفي في `validate_phase4_2_3_consistency.py` مبرر: الـmarker ليس معرفًا مختصرًا، بل كائن JSON كامل يفترض أن يعكس `record.scope`.

## مقارنة الحقول

| الحقل | بطاقة marker | سجل `scope` | التقييم |
|---|---|---|---|
| `asset_or_domain` | `CME chart-description context; Lo, Mamaysky & Wang method and historical study sample only` | النص نفسه | مطابق |
| `market` | `CME educational chart context; source-specific academic method/sample; no crypto transfer validated` | النص نفسه | مطابق |
| `venues` | `CME Group documentation`; `Lo, Mamaysky & Wang study` | القيم نفسها وبالترتيب نفسه | مطابق |
| `data_fields` | `OHLC per bar in S-P4-01`; `paper-specific kernel-smoothed price/extrema procedure and d in S-P4-02` | القيم نفسها وبالترتيب نفسه | مطابق |
| `scope_origin` | `Phase 4.2.3 source-limited alignment; prior PR8 scope preserved in legacy payload and before snapshot.` | النص نفسه | مطابق |
| `timeframe` | `source-defined bars; for K-P4-001-C04 only, l=35 and d=3 in the Section III example, giving a 38-trading-day window; d is the paper-specific post-completion detection delay` | `Claim-specific source intervals. For K-P4-001-C04 only, d counts trading days after pattern completion before detection in the paper-specific algorithm.` | غير متساوي؛ الـmarker يضيف تفاصيل مثال `l=35`, `d=3`, ونافذة 38 يوم تداول، بينما السجل يصف النطاق العام ويذكر تأخر `d` فقط. لا يوجد تعارض، لكن السجل أقل تحديدًا. |
| `units` | `OHLC price fields`; `For K-P4-001-C04 only, d is measured in trading days in the named paper-specific procedure.` | `OHLC price fields`; `For K-P4-001-C04 only, d is counted in trading days as defined in the paper-specific procedure.` | اختلاف لفظي محدود (`measured`/`counted`) مع معنى وحدات متكافئ؛ المساواة الحرفية تفشل. |

## دلالة marker والمصدر المرجعي

`ATI_SCOPE_V1` هو وسم إصدار يسبق JSON للنطاق، وليس مفتاحًا أو compact identifier. يثبت ذلك التنفيذ الفعلي في `phase4.2/migration/align_phase4_2_3.py:200-206`: يأخذ المولد `rec["scope"]`، يرمّزه إلى JSON، ثم يكتب marker في البطاقة. لذلك `record.scope` هو مصدر البيانات المنظم في هذه البنية، والـmarker نسخة عرض/اتساق للبطاقة وليست سجلًا مستقلًا موازيًا.

المدقق التشغيلي `scripts/knowledge_core.py:433-460` يفحص `record.scope` ويستخدمه لتقييم نطاق packet، ويعيده في النتيجة؛ `scripts/retrieve_knowledge.py` يقرأ canonical JSONL والسجلات المثبتة من `origin/main`. لا يقرأ محرك الاسترجاع marker البطاقة. أما مدقق الاتساق فيقرأ marker للتحقق من التطابق مع السجل. بناءً عليه، لا ينبغي تخفيف المساواة الدقيقة ولا اعتبار نجاحها إثباتًا للمحتوى أو للمصدر.

## الاختيار المقترح — غير مطبّق

الأقل فقدًا للمعلومة هو تحديث `K-P4-001.json#/scope/timeframe` و`#/scope/units` إلى نصوص marker الحالية كما وردت أعلاه، ثم إعادة توليد الصف المطابق في `canonical_records.jsonl` فقط بعد تفويض صريح. هذا يحافظ على تفاصيل C04 الموجودة بالفعل في نثر البطاقة وبياناته، ويجعل النطاق المنظم أكثر تحديدًا بدل حذف المثال الكمي من marker.

تسند السجلات الحالية تفاصيل C04 إلى ورقة Lo, Mamaysky & Wang: الادعاء والرationale والـlocator في `K-P4-001.json#/claims/K-P4-001-C04` وملف الاستخراج المحلي `phase4.2/provenance/phase4.2.4-r1/source_captures/batch01_primary_source_passages.md`. البصمة المحلية هناك تخص مقتطف/Markdown محفوظًا لا بايتات PDF الناشر؛ والبطاقة توثق أن محاولة تنزيل PDF الخام واجهت HTTP 403. لذلك يظل نطاق المثال خاصًا بالخوارزمية والعينة المذكورتين، لا قاعدة pivot أو قاعدة تداول عامة. لم يُفتح مصدر جديد في هذه المرحلة.

بديل أقل تفضيلًا: تعديل marker ليطابق `record.scope` الحالي سيحذف من الـmarker توثيق `l=35`, `d=3`, ونافذة 38 يومًا رغم وجودها في نص البطاقة وادعاء C04. لا أوصي به ما دامت تفاصيل المثال المقيدة مدعومة في مواد C04 الحالية.

## اختبار النسخة المقترحة

اختُبر التغيير في نسخة مؤقتة منفصلة فقط: صار `record.scope` مساويًا حرفيًا للـmarker، وأضيف وسم RC-03 في نفس النسخة. أعاد مدقق الاتساق `0` أخطاء، وظلت اختبارات الرفض الداخلية `8/8` ناجحة. لم يتغير أي ملف بطاقة أو سجل مرشح أو canonical JSONL في فرع العمل الفعلي.