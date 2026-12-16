# Phase 4 — سجل فحص المصادر

**الحالة:** سجل بحث مقترح `DRAFT`، لا معرفة تشغيلية معتمدة. فُتحت الروابط العامة في 2026-12-09 UTC. البصمة المشار إليها في `source_registry.csv` هي SHA-256 لهذا السجل المحلي الموجز، وليست بصمة بايتات خادم المصدر. يحفظ السجل عنوان المصدر والرابط والموضع والخلاصة وحدود الاستدلال، لا نسخًا كاملة من مواد محمية.

## المصادر

### S-P4-01 — CME: Chart Types

الرابط: https://www.cmegroup.com/education/courses/technical-analysis/chart-types-candlestick-line-bar

الموضع: “Bar Charts”، “Time-Based Charts”، “Trade-Based Charts”. توضح CME أن مخطط OHLC يسجل أربعة حقول ضمن الفترة المحددة، وأن حدود الشموع قد تكون زمنية أو حسب عدد الصفقات. هذا يوثق شكل البيانات المعروضة ولا يثبت أن قواعد الاتجاه أو الأنماط تتنبأ بالعائد.

### S-P4-02 — Lo, Mamaysky & Wang: Foundations of Technical Analysis

الرابط: https://www.nber.org/system/files/working_papers/w7613/w7613.pdf

الموضع: القسم II “Automating Technical Analysis”؛ فقرة الخطوات الثلاث؛ القسم II.B حول طول النافذة، وسيط التنعيم وتأخر اكتمال النمط. تصف الدراسة اختيار تعريف هندسي للنمط كخطوة محل خلاف، وتعرض خوارزمية بعينة أسهم أمريكية تاريخية. النتائج والمنهج لا تعتمدان قواعد المحاور المقترحة هنا ولا تثبت انتقالها إلى أسواق الكريبتو.

### S-P4-03 — Binance: Spot REST Market API

الرابط: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market

الموضع: GET `/api/v3/klines`، حقول الاستجابة [0]–[11] وملاحظات `timeZone`. توثق الصفحة أسماء الحقول، ومنها `Volume` [5] و`Taker buy base asset volume` [9]، وحقول النظير بعملة التسعير [7]/[10]؛ لا تنشر الصفحة صيغة دلتا شمعة ولا تصرّح بأن إجمالي الحجم ينقسم حصريًا إلى taker-buy وtaker-sell (`V=B+S`). يمكن للمستهلك، إذا عرّف `Δ=B−S` وافترض صراحةً `V=B+S` للحقول المتناظرة في الوحدة والرمز والسوق والفترة والتغطية نفسها، اشتقاق `Δ=2B−V` جبريًا. هذا اشتقاق مشروط للمستهلك لا صيغة أو ضمانًا من Binance. لا تعيد Kline ترتيب الصفقات داخل الشمعة ولا تمثل CVD على مستوى التنفيذ؛ لا تنقل دلالة الحقول إلى مزود أو منتج آخر.

### S-P4-04 — pandas: DataFrame.resample

الرابط: https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.resample.html

الموضع: معاملات `closed`, `label`, `origin`, `offset` والأمثلة على تضمين/استبعاد طرف الحاوية. تثبت الوثيقة أن تنفيذ التجميع قد يتغير مع إعدادات الحدود والمحاذاة؛ لا تحدد طريقة إغلاق شموع منصة سوق بعينها.

### S-P4-05 — CME: What Is Volume?

الرابط: https://www.cmegroup.com/education/courses/introduction-to-futures/what-is-volume

الموضع: “What is Volume?” و“Summary”. شرح CME أن حجم العقود يحسب كل عقد متداول مرة واحدة، وأن الحجم وحده لا يحدد إن كان المشاركون مشترين أم بائعين، أو فاتحين أم مقلصين للمراكز. نطاق الصفحة أسواق العقود التي تصفها.

### S-P4-06 — StockCharts ChartSchool: On-Balance Volume

الرابط: https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-indicators/on-balance-volume-obv

الموضع: “Calculating OBV”، “Interpreting OBV”، “Divergences”. التعريف يضيف الحجم عند إغلاق أعلى من الإغلاق السابق، ويطرحه عند إغلاق أدنى، ويحافظ على القيمة عند تساوي الإغلاقين. الصفحة تصف تفسيرات المحللين أيضًا، لكنها ليست دراسة تحقق مستقلة لميزة تنبؤية.

### S-P4-07 — Binance: Spot WebSocket Market Streams

الرابط: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-streams/~

الموضع: “Aggregate Trade Streams” و“Trade Streams”، الحقول `p`, `q`, `T`, `m`. تسجل الرسائل السعر والكمية والوقت وحقل ما إذا كان المشتري صانع السوق. من هذه البيانات يمكن بناء تدفق على مستوى الصفقة بعد تطبيق معنى `m` الموثق والتحقق من التغطية. لا يُستنتج تدفق موقع من OHLCV القياسي أو OBV. حقول taker-buy في Kline مسار منفصل ينتج دلتا على مستوى الشمعة فقط ولا يعيد بناء ترتيب الصفقات.

### S-P4-08 — Cont, Kukanov & Stoikov: The Price Impact of Order Book Events

الرابط: https://arxiv.org/abs/1011.6402

الموضع: القسم 2.1 وتعريف OFI؛ القسمان 2.2–2.3 والمعادلات (1)–(3)؛ القسم 5 والحاشية 3. يعرّف الباحثون OFI عبر أحداث تغير طوابير أفضل bid/ask، ويبلغون علاقة إحصائية قصيرة الأجل مشروطة بالعمق في بيانات الأسهم المدروسة. يقيدون الاستنتاجات ببياناتهم ويشيرون إلى أن بعض الأحداث المؤثرة سعريًا تدخل في OFI؛ لا يثبت ذلك قانونًا سببيًا عامًا أو ربحية.

### S-P4-09 — CME: Market by Order FAQ

الرابط: https://www.cmegroup.com/articles/faqs/market-by-order-mbo.html

الموضع: “Background” و“MBP versus MBO”. تميز CME بين سجل طلبات MBO وسجل ملخص الأسعار MBP، وتشرح أن عرض كل منهما يختلف في عمق/تفاصيل البيانات. هذه خصائص منتج CME لا معيار شامل لكل البورصات.

### S-P4-10 — TradingView Pine Script v6: Other Timeframes and Data

الرابط: https://www.tradingview.com/pine-script-docs/concepts/other-timeframes-and-data/

الموضع: “Higher timeframes” و“Avoiding repainting / Higher-timeframe data”. توثق الصفحة أن قيم الإطار الأعلى غير المؤكدة تتغير خلال الشمعة المفتوحة، وأن استخدام `lookahead_on` دون offset قد يسرّب قيمًا نهائية إلى الماضي. هذه تفاصيل تنفيذ Pine Script؛ توقيت كل مزود يحتاج توثيقًا منفصلًا.

### S-P4-11 — Penn State STAT 414: The Correlation Coefficient

الرابط: https://online.stat.psu.edu/stat414/Lesson18.html

الموضع: الدرس 18.3، النظرية والأمثلة 18.4–18.5. الاستقلال يستلزم ارتباطًا صفريًا تحت الشروط المعتادة، لكن المثال يوضح أن الارتباط الصفري لا يستلزم الاستقلال. هذا تمييز رياضي، لا قياس لاعتماد مؤشرات بعينها في السوق.

### S-P4-12 — White: A Reality Check for Data Snooping

الرابط: https://www.ssc.wisc.edu/~bhansen/718/White2000.pdf

الموضع: الملخص والقسم 1؛ القسم 2 والنظرية/الاختبار ذي الإحصاء الأعظمي. يقترح البحث اختبارًا لمقارنة أفضل نموذج من بحث مواصفات مع معيار أساس تحت شروطه. لا يغطي كل مصدر لانحياز النمذجة ولا يدل على الربحية مستقبلًا.

### S-P4-13 — Bailey et al.: The Probability of Backtest Overfitting

الرابط: https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf

الموضع: القسم 2.1، التعريفان 2.1–2.2؛ القسم 2.2، الخوارزمية 2.3؛ القسم 3.1. يعرض البحث مقياسًا وإجراء CSCV لتقدير احتمال فرط مواءمة الاختيار ضمن مجموعة تجارب وبيانات محددة. ليس اختبارًا لاستدعاء المعرفة ولا ضمانًا لنجاح مستقبلي.

### S-P4-14 — Federal Reserve Bank of St. Louis: ALFRED

الرابط: https://fred.stlouisfed.org/docs/api/fred/alfred.html

الموضع: وصف الأرشيف ومثال مراجعة قيمة يناير 1990. يبين ALFRED أن للسلسلة فترة مرجعية وفترة نشر/نسخة تاريخية، وأن القيم قد تراجع لاحقًا. هذا مثال لبيانات اقتصادية لا تنسيق موحد لبيانات الأسواق.

### S-P4-15 — Databento: Common Fields, Enums and Types

الرابط: https://databento.com/docs/conventions/common-fields-enums-types

الموضع: “Timestamps”، `ts_event`, `ts_in_delta`, `ts_recv`, و“Index timestamp”. تشرح الوثيقة اختلاف طوابع الحدث والإرسال والاستلام، وتذكر أن موضع طابع الحدث يعتمد على معمارية السوق وأن عدم رتابة توقيت الناشر قد يبقى. ضمانات `ts_recv` خاصة بمزود Databento.

### S-P4-16 — Carpenter & Smuk: Missing Data, a Statistical Framework for Practice

الرابط: https://pmc.ncbi.nlm.nih.gov/articles/PMC7615108/

الموضع: “Missing Data Mechanisms”، الجدول 1 والملحق A.1. يعرّف البحث MCAR/MAR/MNAR ويبيّن لماذا لا تكفي فحوص البيانات المرصودة لإثبات MAR. الدراسة إطار إحصائي عام، لا تصنيفًا مباشرًا لنقص بيانات البورصات.

### S-P4-17 — W3C: PROV-DM

الرابط: https://www.w3.org/TR/prov-dm/

الموضع: الملخص والأقسام 5.1–5.2. يصف معيار W3C نموذج مصدر يربط الكيانات والأنشطة والمسؤولين، ويعرّف الاشتقاق بين الكيانات مع إمكانية ربط النشاط والمدخلات والمخرجات. هذا نموذج provenance عام، وليس مخطط بيانات مالي إلزاميًا.

### S-P4-18 — FINRA: Stop Orders in Volatile Markets

الرابط: https://www.finra.org/investors/insights/stop-orders-factors-consider-during-volatile-markets

الموضع: أقسام “A stop order becomes a market order” و“Stop Prices Aren’t Guaranteed Execution Prices” و“Short-Lived, Dramatic Price Changes Might Trigger Your Stop Order”. ينبه FINRA في سياق الأسهم الأمريكية إلى اختلاف سعر التنفيذ عن سعر الوقف وإلى احتمال عدم تنفيذ stop-limit. آليات الأدوات والمنصات الأخرى يجب توثيقها منفصلة.

### S-P4-19 — Kelly: A New Interpretation of Information Rate

الرابط: https://www.princeton.edu/~wbialek/rome/refs/kelly_56.pdf

الموضع: الصفحات المطبوعة 919–922 و925–926. يشتق Kelly تعظيم النمو اللوغاريتمي في نموذج رهان متكرر مع إعادة استثمار واحتمالات ومكاسب محددة، ويفرقه عن تعظيم القيمة المتوقعة للثروة. لا يحدد نسبة مخاطرة عامة صالحة بلا تقدير وافتراضات مناسبة.

## حدود فحص المصادر

المراجع الرسمية ومواصفات البرمجيات تدعم معنى الحقول والسلوك الذي توثقه؛ لا تثبت صلاحية إشارة تداول. المراجع الأكاديمية تدعم نتائج ضمن عيناتها ونماذجها، لا التعميم على جميع الأسواق. تكرار المصدر نفسه في محاور متعددة يحفظ هوية المصدر الواحدة ولا يعد corroboration مستقلًا. لم تُنزل أو تُودع نسخ كاملة محمية؛ الروابط والمواضع وخلاصات الادعاءات محفوظة كي يمكن للمالك مراجعتها.
