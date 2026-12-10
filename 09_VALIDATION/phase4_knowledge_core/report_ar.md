# Phase 4 — بناء نواة المعرفة المقترحة والتحقق التشخيصي

**القرار:** استخدم PR #2 وحده أساسًا معماريًا مقترحًا، مع إبقاء PR #1 كمرجع منفصل وعدم دمج أي منهما الآن. أُنشئ فرع Phase 4 من رأس PR #2، وفيه 13 سجلًا مقترحًا عبر المحاور الثمانية. جميعها `DRAFT` وليست معرفة تشغيلية. فتح التغيير المقترح للمراجعة لا يغير `main` ولا يدمج PR قائمًا.

## حالة المستودع والأساس

أظهر فحص GitHub أن `main` عند `7cd2c09840a898d75aa5b3da7550eba292be50a7` ويحتوي `README.md` فقط. PR #1 مفتوح Draft ورأسه `29c179d08176e9be241df7cbd06fec50447cce35`. PR #2 مفتوح ورأسه `8003144cc75ac9579c86dae573ceb0c51bcdafe5`. PR #7 مفتوح ورأسه `b7ecace3bba9f14663bbfbfd5292349d29a2c593`. جميعها تستهدف `main` أو، في PR #5/#6، أساس PR #2؛ لم يُدمج أي منها خلال هذا العمل.[20] [21] [22] [23]

يتشارك PR #1 و#2 في 67 مسارًا؛ تختلف محتويات سبعة مسارات، ويضيف PR #2 سبعة عشر ملفًا إضافيًا منها الفهرس والمدقق وCI. لذلك اخترنا PR #2 أساسًا واحدًا ولم ننسخ شجرة PR #1 فوقه. يضيف PR #7 بوابة استدعاء أكثر صرامة، لكنه يستخدم مخطط فهرس ومفردات حالات مختلفة. التوصية المستقلة أيضًا هي اعتماد شجرة #2 المقترحة مع توحيد مخطط مصدر/اعتماد واحد قبل الدمج، لا وصل مدققين وفهرسين غير متوافقين.

أعاد فحص إعدادات حماية الفرع HTTP 403. لذلك لا يمكن إثبات أن حماية `main` مفعّلة أو غير مفعّلة من نتيجة هذا الفحص. سياسة PR المكتوبة ونجاح CI لا يثبتان وحدهما هوية الموافق أو منع الدفع المباشر؛ وتظل حالة الإعداد غير محسومة إلى أن تتاح قراءة موثوقة لإعدادات المستودع.

## ما أُنشئ في فرع Phase 4

أضيفت 13 بطاقة مفهوم تفصيلية في `01_KNOWLEDGE/core_principles/phase4_knowledge_core_drafts.md`. تفصل التحديثات بين OHLCV القياسي وحقول taker-buy المجمعة التي توثقها Binance Spot Kline، وبين دلتا الشمعة وCVD المستنتجة من صفقات. وتغطي البطاقات أيضًا بنية السعر، الحجم وOBV وOFI، دفتر الأوامر، الأطر الزمنية، اعتماد الأدلة، جودة البيانات والمخاطرة.

لكل بطاقة تعريف ومنطق، مصدر وموضع، ما تتيحه وما تمنعه، شروط تطبيق واستثناءات، مثال صالح ومضاد، علاقات وتوترات، وقوة دليل وحدود. الفهرس `knowledge_index.csv` يربطها بالمصدر والعلاقات والملف. سجل المصادر يحتوي 19 مصدرًا أوليًا أو مرجعًا موثقًا. سجل `phase4_source_evidence.md` يحدد موضع القراءة وحدود الاستدلال. قيمة SHA-256 في سجل المصادر تخص ملف ملاحظات المصادر المحلي، لا bytes الأصل الخارجي؛ وقد ذُكر ذلك في كل صف.

أضيف رسم علاقات باثنتي عشرة حافة، وتحديث قاموس المفاهيم، وسجل ثمانية توترات/تعارضات نطاقية، وإطار تطبيق مقترح، وحد استدعاء تشغيلي يفصل معرفة `main` عن الاختبار التشخيصي على هذا الفرع. أُرفقت تقارير البحث المستقل الثمانية والتوليف وسجل بصمات محلية. وأضيف مدقق اتساق مرتبط بخط CI المقترح. لا يغير ذلك سياسة `main` فعليًا ما لم يوافق المالك ويدمج التغيير.

## ما تدعمه المصادر وما بقي فرضية

المصادر التقنية تؤيد تعريف حقول OHLCV لدى مزوديها، ومعادلة OBV، ودلالات أعلام الصفقة وطرق تجميع الفترات.[1] [3] [4] [6] [7] وتؤيد المراجع الإحصائية والبحثية التمييز بين الارتباط والاستقلال، ومشكلة اختيار أفضل نتيجة من تجارب كثيرة، والحاجة إلى تسجيل نسخ البيانات والمعلومات المتاحة وقت القرار.[11] [12] [13] [14] [15] [16] [17] أما نتيجة Cont وKukanov وStoikov عن OFI فهي نتيجة تجريبية محددة بعينة وأفق قصير، وليست قاعدة عامة للسوق كله.[8]

لم يُختبر هنا أن أي إشارة من هذه المفاهيم تحقق عائدًا أو تتفوق على الاحتفاظ أو على خط أساس. تكرار الاستشهاد بمصدر واحد عبر أكثر من موضوع لا يعد تأكيدًا مستقلًا. قواعد المحاور والمصائد وحركة السعر تظل تعريفات تحليلية تعتمد على إعدادها.[1] [2] [9] بيانات دفتر الأوامر لا تكشف نية المشاركين.[8] [9] قواعد تنفيذ أوامر FINRA تخص سياق الأسهم الأمريكية، ونموذج Kelly مشروط بفرضياته، فلا ينتقلان آليًا إلى منصات الكريبتو.[18] [19]

## الاختبارات ونتائج الاستدعاء

نجح مدقق بنية PR #2: تحقق من 41 مجلدًا و30 ملفًا إلزاميًا و4 روابط Markdown داخلية. ونجح `validate_phase4_core.py` في فحص 13 مفهومًا و19 مصدرًا و12 علاقة، وتطابق بصمة ملاحظات المصادر. كما نجح `git diff --check` بعد توحيد نهايات الأسطر. لم تحتوِ قاعدة PR #2 الأصلية على اختبارات وحدة؛ اكتشف `unittest discover` صفر اختبارات وشُرط الخروج 5، لذلك لا تُذكر نتيجة صفر اختبارات كنجاح اختبار.

أُنشئ 16 سؤالًا اصطناعيًا غير ملقّن بالأسماء أو معرفات المفاهيم، مع مفتاح تقييم منفصل. بعد إضافة المفهوم الثالث عشر، شُغّل المسترجع المعجمي نفسه على 13 سجلًا. تطابقت بوابات البيانات والحالات مع التوقع في 13 من 16 حالة؛ وأصاب معرفًا متوقعًا واحدًا على الأقل في 5 من 12 حالة متوقعة الاستدعاء. أخفق استرجاع المحتوى في Q01 وQ02 وQ04 وQ05 وQ06 وQ10 وQ12، وأعاد معرفات إضافية غير متوقعة في خمس حالات هي Q01 وQ02 وQ03 وQ04 وQ10. تراجع عدد إصابات الاستدعاء عن التشغيل السابق بعد تغير حجم القاعدة، ما يؤكد حساسية هذا الاختبار الصغير لتركيب النص والفهرس. الحزم والمفتاح من تأليف جهة واحدة؛ والنتائج تشخيصية لا تثبت استقلالًا أو قدرة لغوية عامة. لم تُضبط العتبة بعد مشاهدة النتيجة.

في وضع `operational` على مجموعة Phase 4 نفسها، لم يُرجع المسترجع أي سجل؛ بوابة الحالة نجحت لأن عدد سجلات `APPROVED + OPERATIONAL_KNOWLEDGE` كان صفرًا. هذا اختبار رفض للمحتوى غير المعتمد وليس اختبار استدعاء دلاليًا.

استدعاء `origin/main` السابق والمثبت على SHA `7cd2c098…` لم يجد فهرسًا أو سجلات، وأعاد صفر معرفة للحزم الست. الدقة والاسترجاع لا يمكن حسابهما لأن المقام خالٍ؛ هذه فجوة وجود corpus معتمد، لا نجاح استدعاء. لا نختبر Phase 4 المقترح على أنه معرفة `main`.

## مراجعة PR #7 ومآخذ القابلية للتشغيل

اجتاز PR #7 محليًا 14 اختبارًا اصطناعيًا، ووجد مدققه صفر سجل معرفة معتمد. هذا يختبر منطق البوابة على بيانات مصممة، لكنه لا يثبت وجود المعرفة على `main` ولا يحسب جودة استدعاء دلالي. بوابته تضيق النتائج إلى `APPROVED` و`OPERATIONAL_KNOWLEDGE`، وهذا مناسب للمسار التشغيلي. لكن فهرسه ومفردات حالاته لا يتطابقان مع PR #2، وبعض اختبارات وحدة المعرفة تسمح بمصفوفة صفوف مقدمة من المستدعي؛ لذا يلزم توحيد مخطط وضمان أن نقطة الدخول الفعلية تقرأ فقط من SHA `main` مثبت. مدقق #7 لا يثبت هوية موافقة المالك. أوصينا بعدم دمج #7 دون تكييف هذه النقاط، وعدم تعديل PRs القائمة في هذه المرحلة.

## الخطوة التالية

راجع سجلات Phase 4 بوصفها مواد بحثية. اختر مخططًا واحدًا يجمع منشأ المصدر والنطاق وحالة الاعتماد دون تكرار الفهرس. تحقّق من إعداد حماية `main` عبر صلاحية إدارية موثوقة؛ فاستجابة 403 لا تثبت وجود الحماية ولا غيابها. بعد ذلك، اعتمد أو ارفض السجلات صراحةً في PR؛ ثم يمكن اختبار الاستدعاء القانوني من `main` المثبت. لا توجد في هذه المرحلة قواعد تداول جديدة معتمدة أو أفضلية ربحية مثبتة.

## References

[1]: https://www.cmegroup.com/education/courses/technical-analysis/chart-types-candlestick-line-bar "CME Chart Types"
[2]: https://www.nber.org/system/files/working_papers/w7613/w7613.pdf "Lo Mamaysky and Wang Foundations of Technical Analysis"
[3]: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market "Binance Spot REST Market API"
[4]: https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.resample.html "pandas DataFrame resample"
[5]: https://www.cmegroup.com/education/courses/introduction-to-futures/what-is-volume "CME What Is Volume"
[6]: https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-indicators/on-balance-volume-obv "StockCharts On-Balance Volume"
[7]: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-streams/~ "Binance Spot WebSocket Market Streams"
[8]: https://arxiv.org/abs/1011.6402 "Cont Kukanov and Stoikov The Price Impact of Order Book Events"
[9]: https://www.cmegroup.com/articles/faqs/market-by-order-mbo.html "CME Market by Order FAQ"
[10]: https://www.tradingview.com/pine-script-docs/concepts/other-timeframes-and-data/ "TradingView Other Timeframes and Data"
[11]: https://online.stat.psu.edu/stat414/Lesson18.html "Penn State STAT 414 Correlation Coefficient"
[12]: https://www.ssc.wisc.edu/~bhansen/718/White2000.pdf "White A Reality Check for Data Snooping"
[13]: https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf "Bailey et al. Probability of Backtest Overfitting"
[14]: https://fred.stlouisfed.org/docs/api/fred/alfred.html "Federal Reserve Bank of St. Louis ALFRED API"
[15]: https://databento.com/docs/conventions/common-fields-enums-types "Databento Common Fields Enums and Types"
[16]: https://pmc.ncbi.nlm.nih.gov/articles/PMC7615108/ "Carpenter and Smuk Missing Data Framework"
[17]: https://www.w3.org/TR/prov-dm/ "W3C PROV-DM"
[18]: https://www.finra.org/investors/insights/stop-orders-factors-consider-during-volatile-markets "FINRA Stop Orders in Volatile Markets"
[19]: https://www.princeton.edu/~wbialek/rome/refs/kelly_56.pdf "Kelly A New Interpretation of Information Rate"
[20]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/commit/7cd2c09840a898d75aa5b3da7550eba292be50a7 "Audited main commit"
[21]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/pull/1 "PR 1 status and head"
[22]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/pull/2 "PR 2 status and head"
[23]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/pull/7 "PR 7 status and head"
