# Checkpoint — Batch 03 / Runtime follow-up

**وقت checkpoint:** 2026-12-18T09:06:30Z
**المرحلة:** NOT ACCEPTED.
**الفرع المحلي:** `phase4.2.4-r1/targeted-remediation-20261216`
**آخر commit متحقق منه:** `1a6b34479bd5fa4c7732ac59dda433c40d293d80`؛ الملفات أدناه ما زالت تعديلات working tree عند حفظ checkpoint.
**GitHub refs عند آخر فحص:** PR #14 مفتوح Draft، head `bddfa980a6a0d5cec5f32d28324f19df60d37a7c` إلى Phase 4.2.3 head `3235f37e03ddedf5279160e673552d688a1ea06e`. PR #15 مفتوح Draft ويستهدف PR #14 head الحالي؛ head #15 `1a6b34479bd5fa4c7732ac59dda433c40d293d80`. لم يتغير target ولم يحدث merge.

## المنجز

- حُفظ تشغيل Runtime السابق الصحيح في `phase4.2.4_R1_retrieval_runtime_results_attempt_02_original_corpus.json` (SHA `844c84c63698e0ccba7bf6fc2370c0f302bf748443a3435b1b4de55db677a06a`). المحاولة الأولى ذات harness غير الصحيح محفوظة أيضاً منفصلة.
- أُعيد تشغيل المحركين في بيئات مؤقتة معزولة من commits مسجلة. اختبارات Phase 3/4 المضمنة اجتازت. Diagnostic أعاد ثلاثة مرشحين لكل واحدة من 13 حالة؛ Operational أعاد NO_MATCH في الحالات الـ13 على corpus أصلي كله DRAFT/PENDING.
- اختبار mutation كشف فشل حماية الاعتماد: K-P4-012 بقي PENDING لكن عاد في سبعة استعلامات بعد تغيير `verification_status` و`knowledge_layer` في نسخة index مؤقتة فقط. مصدر الكود لا يقرأ `approval_state`.
- بعد تعديل مثال K-P4-012، اجتاز Schema 13/13؛ وsource-to-claim 21/21 مع 4/4 حالات سلبية. تم تأكيد بقاء `source_claim_payload` التاريخي والحالة DRAFT/PENDING.
- المراجعة السابقة محفوظة كاملة مع 27 finding: 5 PASS و22 INCOMPLETE. المراجعة الجديدة صنفت K-P4-012 وK-P4-013 PASS محدوداً، وRuntime INCOMPLETE وLifecycle REVISE. ليست مراجعة بشرية خارجية.

## النتائج غير المحسومة

- Semantic FAIL: 255 خطأ، fingerprint `36dc152ac26fac7ba5620ce18d95f63741f490811345ed0890d250b119b3398a` مطابق لخط الأساس.
- Canonical consistency FAIL: 50 خطأ، fingerprint `dcd27fcaf5f0a148659dd960aa232c9fd18c9df73135253ea020f39c9157e384` مطابق لخط الأساس؛ الاختبارات السلبية 7/7.
- ترحيل PR #2/#7 INCOMPLETE: صفر سجلات أصلية مختبرة في كليهما.
- Runtime لا يولّد إجابات، ولا يوجد independent gold أو مقاييس relevance. claim-level SUSPENDED/REJECTED gating وscope abstention غير مثبتين.
- K-P4-009/K-P4-011 NEEDS_SOURCE. لا تتغير أي حالات اعتماد.

## الملفات والتقارير

تم تحديث remediation ledger append-only، و`03_after_snapshot.json`، و`phase4.2.4_R1_independent_review.json`، وتقارير evidence-chain/source-repro/validation/final-acceptance. بصمات كل ملف في `phase4.2.4_R1_manifest.json` ستُحدّث بعد تثبيت جميع المخرجات.

## آخر الاختبارات

| الاختبار | النتيجة |
|---|---|
| Schema | PASS 13/13 |
| Source-to-claim | PASS 21/21؛ سلبي 4/4 |
| Migration | جزئي؛ PR2/PR7 صفر سجلات |
| Semantic | FAIL 255 أخطاء مطابقة لخط الأساس |
| Canonical consistency | FAIL 50 خطأ؛ سلبي 7/7 |
| Runtime | جزئي، 13 حالة؛ بدون إجابات/Gold |
| Lifecycle mutation | FAIL: `approval_state` متجاهل |
| Independent review | K012/K013 PASS محدود؛ Runtime INCOMPLETE؛ Lifecycle REVISE |

## الخطوة الآمنة التالية

احسب manifest نهائياً بعد تحديث snapshot، راجع diff وحالة GitHub الحية للـmain وPR #14/#15 قبل أي commit أو push. إن دُفعت التحديثات فليكن ذلك إلى فرع PR #15 الحالي وبهدفه ذاته فقط. لا تدمج، ولا تعتمد بطاقة، ولا تغيّر main.
