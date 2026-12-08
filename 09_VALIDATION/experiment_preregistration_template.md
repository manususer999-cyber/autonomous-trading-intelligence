# Experiment Preregistration — Template

> **قالب فارغ:** استبدل الحقول بين الأقواس قبل تنزيل النتائج أو تحليلها. لا تضع نتائج تجريبية في هذا القالب.

- `experiment_id`: [معرّف فريد]
- `hypothesis_id`: [معرّف الادعاء]
- `owner_or_author`: [المسؤول]
- `registered_at_utc`: [التاريخ والوقت]
- `status`: `PREREGISTERED` / `AMENDED_BEFORE_OUTCOME` / `LOCKED`
- `question`: [السؤال القابل للاختبار]
- `hypothesis`: [الادعاء واتجاهه وشروطه]
- `null_or_baseline`: [الخط الأساسي أو التفسير المنافس]
- `universe_and_inclusion`: [الأصول/الأسواق وقواعد الإدراج]
- `venue_product_pair`: [المصدر ونوع السوق والزوج]
- `timeframe_and_timezone`: [الإطار والمنطقة الزمنية]
- `signal_timestamp_rule`: [متى تصبح الإشارة قابلة للرصد؟]
- `entry_exit_and_invalidation`: [قواعد محددة مسبقًا؛ إن لم يكن اختبار تداول، اشرح ذلك]
- `forecast_horizon`: [أفق النتيجة]
- `data_sources_and_hashes`: [المصادر ونسخها/بصماتها أو معرّفاتها]
- `sample_windows`: [تدريب / تحقق / خارج العينة بحدود زمنية]
- `missing_data_and_exclusions`: [كيفية التعامل قبل كشف النتيجة]
- `metrics_and_uncertainty`: [المقاييس وفواصلها وحدودها]
- `cost_model`: [رسوم، spread، slippage، funding/borrow إن انطبق]
- `leakage_controls`: [النظر للأمام، النجاة، إعادة كتابة البيانات]
- `multiple_testing_controls`: [الاختبارات الأخرى أو ضبطها]
- `stop_rule`: [متى يوقف الاختبار]
- `known_limitations`: [ما لا يستطيع الاختبار قوله]
- `amendment_policy`: [أي تعديل قبل النتائج مؤرخ ومبرر؛ بعد الاطلاع لا يعدل الأصل]

بعد التسجيل، احفظ نسخة غير قابلة للمحو في commit مستقل أو سجل زمني. اربط أي تعديل بسجل جديد. اكتب النتائج بعد الأفق المسبق باستخدام `09_VALIDATION/backtesting/backtest_report_template.md`.