# مصادر GitHub الرسمية لنموذج موافقة R1

تم التحقق من صفحات GitHub الرسمية في 2026-12-19؛ هذه مراجع لحقول API فقط، ولا تعني أن إعدادات الحماية أو مصدر allowlist في المستودع قد تم التحقق منها.

1. [REST API endpoints for pull request reviews](https://docs.github.com/en/rest/pulls/reviews) — توثّق أن مراجعات PR تُرجع بترتيب زمني، وأن الاستجابة تتضمن هوية المستخدم وحقل `author_association` وحالة المراجعة و`submitted_at` و`commit_id`. كما توثق حالة `DISMISSED`، لكن `submitted_at` في تمثيل المراجعة يظل زمن إرسال المراجعة؛ لا يكفي وحده لترتيب حدث الإلغاء.
2. [Issue event types](https://docs.github.com/en/rest/using-the-rest-api/issue-event-types) — يعرّف `review_dismissed` على أنه حدث له `created_at`، ويتضمن `dismissed_review.review_id` وحالة المراجعة وقت الإلغاء (`approved` أو `changes_requested` أو `commented`). يستخدم المرشح حدث timeline هذا لتسجيل وقت السحب وربطه بمراجعة بعينها.
3. [REST API endpoints for timeline events](https://docs.github.com/en/rest/issues/timeline) — يوثق `GET /repos/{owner}/{repo}/issues/{issue_number}/timeline` وتصفح الصفحات، بما يدعم جمع أحداث الإلغاء بالزمن.
4. [REST API endpoints for repository contents](https://docs.github.com/en/rest/repos/contents) — يوثق `ref` كاسم commit/branch/tag عند طلب ملف، وأن استجابة الملفات الصغيرة تتضمن المحتوى بترميز Base64. يطلب المرشح الملف عند SHA رأس PR الحالي ويحسب SHA-256 من البايتات الخام.
5. [GitHub CLI `gh api` manual](https://cli.github.com/manual/gh_api) — توثق `--hostname` لتحديد مضيف GitHub و`--paginate` لاستدعاء جميع الصفحات و`--slurp` لتجميع صفحات JSON. يثبت المرشح المضيف إلى `github.com` ويستخدم طلبات GET فقط.

## حدود ما تدعمه هذه المصادر

توثيق API يثبت شكل الحقول وسلوك الصفحات، لا يثبت سلامة بيئة التنفيذ أو ملف `gh` أو حماية أسرار المصادقة. في هذا المرشح المعزول، تُقيد قيم الإعداد إلى المستودع وPR #15 ومعرّف المالك المثبت، ويُمرر `--hostname github.com` صراحة؛ هذه القيود ليست إثباتًا لسلامة runtime إنتاجي أو حماية تغييرات الكود. يقبل المرشح PR مفتوحًا فقط؛ يسمح ببقاء Draft في اختبار العزل الحالي، ويرفض الحالة المغلقة. يرفض أي عنصر timeline لا يحمل discriminator نصيًا صالحًا (بما في ذلك قيمة فارغة أو whitespace-only)، ويرفض `review_dismissed` إذا كانت حمولته ناقصة أو غير صالحة، وكذلك أي نوع آخر يحمل حمولة `dismissed_review`. لا ينسب المرشح منفذ الإلغاء اعتمادًا على صاحب المراجعة الأصلية، بل يسجل هوية المنفذ غير متحققة.

في واجهة القرار، `approval_evidence_active` يصف وجود دليل مراجعة مطابق فقط. الخاصية `candidate_record_lifecycle_ready` تُشتق من حقول ملف السجل الموجود في فرع PR نفسه، وليست تحققًا من نسخة canonical مقبولة على `main`. الخاصية `candidate_approval_evidence_complete` تعني فقط اجتماع دليل المراجعة وحالة lifecycle في ملف المرشح؛ لا تمنح صلاحية تشغيلية ولا تثبت مصدرًا canonical. المرشح غير موصول بمستهلك runtime، لذلك لا يثبت أن أي مستهلك خارجي يفرض الشرط.

عدة طلبات REST GET لا تصنع لقطة ذرية؛ المرشح يعيد فحص الرأس والمراجعات وtimeline ويرفض الاختلافات التي يلاحظها، لكنه لا يدعي وجود قفل أو ضمان ذري ولا يستبعد ABA أو تغير الصفحات غير المرصود أو تغيرًا بعد آخر قراءة. سلامة runtime وتكامل مستهلك القرار غير مثبتين. موافقة GitHub حقيقية إيجابية لم تُرصد على PR #15 في اختبار القراءة الحالي؛ لذلك الاختبار الحي سلبي فقط.
