# مخطط سجل المعرفة القانوني

`01_KNOWLEDGE/knowledge_index.csv` هو سجل التشغيل القابل للفرز. يحتوي صفًا واحدًا لكل مفهوم أو إجراء ذري. لا توجد صفوف معرفة في هذا المقترح؛ الملف يحوي رأس الأعمدة فقط لأن `main` الحالي لا يحتوي معرفة معتمدة.

## الحقول

- `knowledge_id`: معرف ثابت وفريد، لا يعاد استخدامه.
- `title`, `definition`, `claim_type`: اسم وتعريف ذري ونوع `FACT`, `INTERPRETATION`, `HYPOTHESIS`, أو `PROCEDURE`.
- `knowledge_layer`: `ORGANIZED_KNOWLEDGE` أو `OPERATIONAL_KNOWLEDGE`. لا يُستدعى إلا المستوى التشغيلي المعتمد.
- `source_id`, `source_uri`, `source_locator`: سجل مصدر ورابط وموضع دقيق مثل الصفحة أو الطابع الزمني.
- `source_snapshot_path`, `source_line_start`, `source_line_end`, `source_sha256`: ملف مصدر أو مقتطف/سجل مرخص داخل المستودع، نطاق أسطر 1-based وبصمة SHA-256 للملف. لا تُودع أعمالًا محمية بحقوق النشر بلا إذن؛ استخدم ملاحظات مقتضبة أو بيانات وصفية مسموحة.
- `applicability_conditions`, `exclusion_conditions`: شروط تطبيق وعدم تطبيق بصياغة واضحة قابلة للمراجعة.
- `retrieval_terms`, `required_features`, `excluded_features`: قوائم مفصولة بعلامة `|` ومطبّعة. يستخدم المستدعي التطابق الحرفي فقط، ولا يدّعي فهماً دلاليًا تلقائيًا.
- `asset_scope`, `market_scope`, `timeframe_scope`: نطاقات مفصولة بـ`|`. القيمة `*` تعني عمومية ذلك الحقل فقط؛ غياب حقل مطلوب يمنع التطبيق.
- `evidence_strength`, `evidence_rationale`: فئة الدليل وسببها؛ ليست احتمال نجاح.
- `status`: إحدى الحالات الخمس في `00_GOVERNANCE/knowledge_lifecycle.md`.
- `related_ids`, `relationship_rationale`, `contradiction_ids`: معرفات مفاهيم أو تعارضات معروفة، مع مبرر يذكر الرابط المدعوم أو يصرح بأن علاقة مثبتة غير معروفة.
- `record_path`, `created_at_utc`, `updated_at_utc`, `version`: موقع السجل التفصيلي وتواريخه وإصداره.
- `approval_reference`, `approved_by`, `approved_at_utc`, `approval_commit`: مطلوبة عند `APPROVED` فقط، ولا تُقبل فارغة. يجب أن تقود إلى قرار مالك يمكن مراجعته.
- `notes`: توضيح محدود لا يحل محل شروط التطبيق أو المصدر.

## شروط صلاحية الصف

كل سجل غير فارغ يجب أن يملأ الحقول الأساسية، ويطابق المصدر وبصمته ونطاق أسطره، ويشير إلى معرفات موجودة. يجب أن تكون كل حالة انتقال موثقة في `knowledge_decisions.csv`. أي سجل يفتقد المصدر أو شروط الاستبعاد أو درجة الدليل أو مبرر العلاقات أو إثبات الاعتماد يُرفضه المدقق.

لا يصبح صف `APPROVED` معرفة قابلة للاستدعاء بمجرد أن يحمل هذه الكلمة في فرع. يجب أن يقرأه المستدعي من `origin/main` عند commit مثبت، وأن يكون `knowledge_layer=OPERATIONAL_KNOWLEDGE`، وأن لا يحمل تعارضًا مفتوحًا.
