# RC-03 — وسم مثال `search_examples` في K-P4-003

## النتيجة

القيمة الحالية في `phase4.2/migration/records/K-P4-003.json#/retrieval/search_fields[search_examples]` هي:

> Positive: describe CME’s bounded higher-volume activity/interest wording without turning it into participant counts or net direction. Counterexample: infer buying versus selling, opening versus closing, unique participant count, or crypto/Bybit performance from the cited source statements.

هذا المثال ليس تقريرًا تاريخيًا عن حدث سوقي، ولا مثالًا قابلًا لإعادة الإنتاج أو اختبارًا تجريبيًا. لا يحدد زوجًا أو فترة أو بيانات Bybit أو نتيجة قياس؛ وعبارة `crypto/Bybit performance` واردة ضمن الاستنتاج المضاد الذي لا تسمح به المصادر المذكورة، لا كادعاء مثبت. التصنيف الأنسب: **افتراضي وغير مختبر**.

## عقد المدقق

تقرأ `validate_phase4_2_3_consistency.py` حقل `search_examples`، وإذا وجد مفردات سوق/مؤشر مثل `Bybit`, `crypto`, `OBV` أو ما يقابلها بالعربية، يطلب علامة صريحة من `hypothetical`, `untested`, `افتراضي`, `غير مختبر`. هذا شرط تصنيف وتفادي التباس provenance؛ لا يختبر صدق المصدر أو صحة التحليل. لا توجد قرينة تبرر إضعافه.

أمثلة مجاورة تُظهر الصيغة المقصودة: `K-P4-009` يذكر في `retrieval.search_examples` أن سيناريو Bybit افتراضي ولا يحتوي بيانات أو نتيجة اختبار، كما تصف حقول أخرى في السجلات أمثلة سوقية بأنها `hypothetical and untested`. لذلك فالإضافة التحريرية الدنيا متسقة مع العقد الموجود، ولا تحتاج قاعدة جديدة.

## التصحيح المقترح — غير مطبّق

الإضافة الأدنى تستهدف الجملة المضادة وحدها وتترك الجملة الإيجابية بلا تغيير:

> Positive: describe CME’s bounded higher-volume activity/interest wording without turning it into participant counts or net direction. **Hypothetical, untested counterexample:** infer buying versus selling, opening versus closing, unique participant count, or crypto/Bybit performance from the cited source statements.

لا ينبغي أن توحي البادئة بأن استنتاج «crypto/Bybit performance» حدث فعلًا؛ إنها تصنفه مثالًا تعليميًا مضادًا فقط. يُحدّث بعدها صف `K-P4-003` المشتق في `canonical_records.jsonl` عند وجود التفويض المناسب.

## اختبار

في نسخة مؤقتة فقط، أُدرجت عبارة `Hypothetical, untested` داخل تسمية `Counterexample:` الحالية، دون تغيير نص الجملة الإيجابية. اختفى خطأ RC-03، وبقيت قاعدة المدقق كما هي؛ وبعد تصحيح RC-02 المؤقت في النسخة ذاتها أصبح الإجمالي صفرًا مع نجاح اختبارات الرفض `8/8`. لا توجد نتائج أداء أو تجربة Bybit مستنتجة أو مختلقة.
