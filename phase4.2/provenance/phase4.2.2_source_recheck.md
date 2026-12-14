# Phase 4.2.2 — إعادة تحقق مواضع المصادر

**تاريخ الفحص:** 2026-12-14 UTC. هذا الملف يوثق إعادة فتح مصدرين مسجلين سابقًا في Phase 4؛ لا يضيف مصدرًا أو مفهومًا جديدًا.

## S-P4-06 — StockCharts ChartSchool: On Balance Volume

الرابط: https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-indicators/on-balance-volume-obv

- في قسم **Calculating OBV**، يذكر المصدر في مثال الحساب: “Because OBV has to start somewhere, the first value (8200) is simply equal to the first period's positive/negative volume.” وبذلك يصف المصدر قيمة بدء المثال، لكنه لا يقرر أن كل البرمجيات يجب أن تبدأ بالقيمة نفسها.
- في قسم **Interpreting OBV**، يقول المصدر: “volume spikes can sometimes throw off the indicator by causing a sharp move that will require a settling period.” لا يحدد النص طولًا ثابتًا لفترة الاستقرار أو عتبة رقمية لاكتشاف الطفرة.
- المصدر نفسه يقرر في المثال أن القيمة المطلقة ليست موضع القراءة الأساسي، ويوجه القارئ إلى خصائص خط OBV واتجاهه. تبقى هذه إرشادات المصدر، لا تحققًا مستقلاً لأداء المؤشر في سوق الكريبتو.

## S-P4-19 — J. L. Kelly Jr., “A New Interpretation of Information Rate”

الرابط: https://www.princeton.edu/~wbialek/rome/refs/kelly_56.pdf

- في الصفحة المطبوعة 919، يعرّف المصدر معدل النمو `G` باستخدام لوغاريتم أساسه 2: “the logarithm is to the base two.”
- في الصفحتين المطبوعتين 919–920، يشتق المثال الثنائي صيغة النمو `G = q log₂(1+ℓ) + p log₂(1−ℓ)`.
- تظل معادلة Kelly وصفًا لنموذج رهان بمدخلاته وافتراضاته. لا تنشئ هذه الإحالة نسبة مخاطرة عامة أو نتيجة تداول كريبتو.

## حدود سجل الالتقاط

تم التحقق من نص المصدرين عبر الصفحتين الأصليتين/المستند الأصلي في تاريخ الفحص أعلاه. هذا الملخص ليس نسخة أرشيفية كاملة من المحتوى، ولا بصمةً لبايتات المصدر الأصلي. تبقى سجلات المصادر وبطاقاتها `DRAFT`، ولا تمثل مراجعة المصدر اعتمادًا من المالك.
