# Continuous Learning Protocol

On each requested analysis or review: (1) retrieve the latest related approved framework and cases; (2) identify what changed and what remains valid; (3) register source/data gaps; (4) research relevant concepts from primary/reliable sources; (5) draft additions in candidate state; (6) test claims when possible using preregistered definitions and point-in-time data; (7) preserve contradictions and failures; (8) create a PR for substantive change; (9) wait for owner review; (10) record the final decision/version. Do not claim learning until it is committed to the repository.


## دورة التعلم القابلة للتدقيق

- **استدعاء:** طبّق `retrieval_protocol.md`، وقارن بآخر تقرير/فرضية ذات صلة؛ دوّن ما تغير وما بقي صالحًا.
- **فجوة:** أضف سؤالًا قابلًا للبحث إلى `improvement_queue.md` مع أهمية الفجوة والدليل المطلوب.
- **استقبال:** استخدم `03_EXPERT_STUDIES/intake_protocol.md`، وسجّل المصدر الحقيقي ووقت الوصول قبل استخراج الادعاءات.
- **تصنيف:** أنشئ `knowledge_id` واربطه بالمدرسة والمفهوم والنطاق والمصدر والحالة، مع أقوى تعارض أو حجة مضادة.
- **تسجيل مسبق:** لأي ادعاء قابل للاختبار، جمّد التعريف والعينة والأفق والنتيجة والإبطال قبل كشف المخرجات.
- **تقييم:** استخدم بيانات point-in-time، وفصلًا زمنيًا خارج العينة، وخط أساس مناسبًا؛ سجّل الفشل والإنذارات الكاذبة والفرص الفائتة والبيانات غير الكافية.
- **إصدار:** أضف تقريرًا وفهرسًا وروابط إلى السجل، ولا تعِد كتابة الفرضية الأصلية. التغيير المنهجي يحصل على رقم إصدار وسبب واختبارات مقارنة.
- **مراجعة:** افتح PR للمقترح. لا يتحول أي مرشح إلى `APPROVED` قبل قرار المالك ووجوده في `main`.

هذه الحلقة توثّق تحديث المعرفة فقط؛ لا تعني تدريبًا ذاتيًا للنموذج ولا مراقبة أو تداولًا آليًا. «التعلم الدائم» غير متحقق قبل كتابة المصدر والادعاء والحالة والقرار فعليًا في المستودع.


## Historical blind cases and maturity timing — 2026-12-09 — DRAFT, not approved

A hidden-outcome exercise is prospective OOS only when the forecast is frozen before the evaluated outcome window begins. If the window has elapsed in calendar time before registration or forecast freeze, label it `retrospective_blind`; withholding the data from the analyst reduces direct leakage but does not restore prospective timing. Preserve the initial registration timestamp and add corrections append-only. Hash the forecast and the registration before requesting any hidden candles, then record the data retrieval time and source-response hash.

At evaluation, retain the original asset, venue, pair, market, interval, cutoff, confirmation, invalidation, target, expiry, censor-gap, and same-bar rules. Filter candles by interval end, not just candle start; exclude the unfinished boundary candle. Report the raw event sequence in UTC as well as one status label. Do not treat a wick or OHLCV as CVD, aggressor flow, or an executable fill.

If a censor gap could contain an earlier trigger, stop, target, or retest, say that its order is unknown. Do not count a target area as a successful directional target merely because price later crossed it from the wrong side. If the original rule does not define whether a condition applies only to the trigger candle or to all prior candles, keep both readings visible; do not silently add the missing restriction. Distinguish scenario-status evaluation from simulated P&L. A P&L claim requires preregistered entry, fill, fees, spread, slippage, exit, and position sizing.

The AAVE case `ATI-BLIND-CHART-AAVE-2026-12-04-v1` is an example of this timing distinction: the evaluation window ended at 2026-12-09 00:00 UTC, before the forecast freeze receipt at 01:08:01 UTC. It is therefore retrospective blind, not prospective OOS. Its single-case result is process evidence only; it cannot establish general accuracy or profitability.
