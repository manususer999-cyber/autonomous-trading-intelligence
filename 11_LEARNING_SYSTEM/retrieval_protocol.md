# Retrieval Protocol

Before an analysis, search by asset, market regime, timeframe, analytical method, catalyst type, and prior case ID. Prefer `main` approved knowledge; retrieve candidate material only with its status label. Check dates and versions. Summarize what is relevant, conflicting, outdated, or missing. Cite exact repository paths/commit or PR in reports.


## إجراء استرجاع انتقائي

أولًا حوّل الطلب إلى بطاقة نطاق: نوع المهمة، الأصل أو المجال، السوق والمنصة ونوع المنتج، الإطار الزمني، وقت القطع، والمدرسة/المفاهيم ذات الصلة. ثانيًا ابدأ من `01_KNOWLEDGE/knowledge_index.csv` و`05_KNOWLEDGE_GRAPH/`؛ ثم افتح ملفات المعرفة والمدارس المطابقة فقط. ثالثًا ابحث عن حالات واختبارات مشابهة في `08_CASE_STUDIES/` و`09_VALIDATION/`، وعن إخفاقات في `10_FAILURE_ANALYSIS/`. رابعًا افتح مادة المصدر في `03_EXPERT_STUDIES/` أو `04_RESEARCH/` إذا كان فهم الأصل أو التحقق منه لازمًا. خامسًا تحقق من الحالة والتاريخ والنطاق والإصدار قبل استخدام أي نتيجة.

مثال استدعاء أولي لشارت CSPR/USDT على 4H، لا يمثل تحليلًا أو نتيجة:

```bash
rg -n -i --glob '*.md' --glob '*.csv' 'CSPR|4H|OBV|Wyckoff|liquidity' 01_KNOWLEDGE 02_ANALYTICAL_SCHOOLS 05_KNOWLEDGE_GRAPH 08_CASE_STUDIES 09_VALIDATION 10_FAILURE_ANALYSIS
```

اتبع الروابط إلى الادعاءات والمصادر المرتبطة. لا تعتبر تشابهًا بصريًا تطابقًا تاريخيًا. استدعِ `APPROVED` أولًا؛ وأدرج `DRAFT` و`TESTABLE_HYPOTHESIS` فقط إذا كانت ذات صلة، مع وسمها بوضوح. لا تخلط وصفًا خامًا أو نتيجة داخل العينة مع قاعدة تشغيل.

## سجل ما استُدعي

في تقرير التحليل دوّن IDs والمسارات والنسخ وتاريخ الاسترجاع. اذكر التعارضات والمواد القديمة أو المستبعدة والفجوات. عند غياب سجل مناسب، اكتب أنه غير موجود بدل اختراعه. لا تكرر قراءة جميع ملفات المعرفة؛ وسّع الاسترجاع فقط عندما يغيّر المصدر الإضافي الاستنتاج أو شرط الإبطال.