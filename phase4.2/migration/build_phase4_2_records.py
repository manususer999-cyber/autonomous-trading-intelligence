#!/usr/bin/env python3
"""Build proposed Phase 4.2 canonical records from the frozen PR #8 snapshot.

This is a loss-detection/mapping exercise only. It never approves knowledge or
changes any upstream PR. Requires Python 3.10+ and jsonschema 4.x.
"""
from __future__ import annotations

import csv
import copy
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PHASE = ROOT / "phase4.2"
FIX = PHASE / "migration" / "fixtures"
REV = PHASE / "provenance" / "reviewer"
CARDS = PHASE / "cards"
RECORDS = PHASE / "migration" / "records"
SCHEMA_PATH = PHASE / "schema" / "knowledge-record.schema.json"
PR8_SHA = "bc535e5423c62adb9fef80670efe436cbbcee426"
MAIN_SHA = "7cd2c09840a898d75aa5b3da7550eba292be50a7"
REVIEW_JOB = "778ab5ad9989"
REVIEWED_AT = "2026-12-13T08:11:37.080Z"

PR2_HEADER = [
    "knowledge_id", "title", "claim_type", "knowledge_layer", "school",
    "concept_tags", "asset_or_domain", "market_scope", "timeframe_scope",
    "verification_status", "evidence_grade", "source_ids", "related_ids",
    "contradiction_ids", "case_ids", "experiment_ids", "record_path",
    "created_at_utc", "last_reviewed_at_utc", "notes",
]
PR7_HEADER = [
    "knowledge_id", "title", "definition", "claim_type", "knowledge_layer",
    "source_id", "source_uri", "source_locator", "source_snapshot_path",
    "source_line_start", "source_line_end", "source_sha256",
    "applicability_conditions", "exclusion_conditions", "retrieval_terms",
    "required_features", "excluded_features", "asset_scope", "market_scope",
    "timeframe_scope", "evidence_strength", "evidence_rationale", "status",
    "related_ids", "relationship_rationale", "contradiction_ids", "record_path",
    "created_at_utc", "updated_at_utc", "version", "approval_reference",
    "approved_by", "approved_at_utc", "approval_commit", "notes",
]
PR8_HEADER = [
    "knowledge_id", "title", "claim_type", "knowledge_layer", "school",
    "concept_tags", "asset_or_domain", "market_scope", "timeframe_scope",
    "verification_status", "evidence_grade", "source_ids", "related_ids",
    "contradiction_ids", "case_ids", "experiment_ids", "record_path",
    "created_at_utc", "last_reviewed_at_utc", "notes", "search_title",
    "search_tags", "search_definition", "search_application_conditions",
    "search_limitations", "search_examples",
]
SOURCE_HEADER = [
    "source_id", "title", "author_or_provider", "url", "source_type",
    "published_at_utc", "retrieved_at_utc", "claim_scope", "archive_hash",
    "quality_notes", "status",
]
SEARCH_FIELDS = [
    "search_title", "search_tags", "search_definition",
    "search_application_conditions", "search_limitations", "search_examples",
]

TOP_FIVE = [
    "K-P4-013", "K-P4-006", "K-P4-009", "K-P4-011", "K-P4-012"
]


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise ValueError(f"CSV header missing: {path}")
        return list(reader.fieldnames), list(reader)


def split_ids(value: str) -> list[str]:
    return [x.strip() for x in value.split(";") if x.strip()]


def source_tokens(value: str) -> list[str]:
    return list(dict.fromkeys(re.findall(r"S-P4-\d{2}", value or "")))


def source_row_to_ref(source: dict[str, str], locator: str, support: str) -> dict[str, str]:
    return {
        "source_id": source["source_id"],
        "title": source["title"],
        "provider_or_author": source["author_or_provider"],
        "uri": source["url"],
        "source_type": source["source_type"],
        "published_at_utc": source["published_at_utc"],
        "retrieved_at_utc": source["retrieved_at_utc"],
        "registry_claim_scope": source["claim_scope"],
        "archive_hash": source["archive_hash"],
        "quality_notes": source["quality_notes"],
        "registry_status": source["status"],
        "claim_locator": locator,
        "support_verdict": support,
    }


def evidence_disposition(verdict: str) -> str:
    return {
        "DIRECT_SUPPORT_WITHIN_SCOPE": "RETAIN_WITHIN_SCOPE",
        "PARTIAL_SUPPORT_NARROW": "NARROW",
        "UNSUPPORTED_SUSPEND": "SUSPEND",
    }.get(verdict, "UNASSESSED")


def patch_card(card_id: str, text: str) -> str:
    """Apply the independent validator's eight concrete corrections; fail closed."""
    changes: dict[str, tuple[str, str]] = {
        "K-P4-001": (
            "**التوقيت والتطبيق:** في خوارزمية الورقة وحدها، تمثل `d` عدد الأيام بعد اكتمال النمط وقبل اكتشافه؛ لا يُعمّم هذا التأخر على كل pivot أو على الكريبتو. إذا اختيرت قاعدة تشغيلية تعتمد نافذة يمينية، فاكتمال بيانات الطرف الأيمن شرط منطقي لتأكيدها؛ هذا مثال اشتقاقي مشروط، لا قاعدة مصدرية. كإجراء مقترح، وثّق قاعدة الوسم وأول وقت أصبحت فيه بياناتها مكتملة ومتاحة، ولا تُسند الوسم بأثر رجعي إلى وقت أسبق.",
            "**التوقيت والتطبيق:** حُذفت التفاصيل الكمية عن تأخر الكشف في خوارزمية الورقة لأن ملف الأدلة المحلي لا يحفظ موضعاً كافياً للتحقق منها. إذا اختيرت قاعدة تشغيلية تعتمد بيانات لاحقة، فيلزم توثيق قاعدة الوسم وأول وقت أصبحت فيه قابلة للحساب؛ هذا إجراء مقترح لا قاعدة مصدرية عامة. لا يعمم تأخر خاص بإجراء بعينه على كل pivot أو على الكريبتو."
        ),
        "K-P4-002": (
            "- في Binance Spot REST `GET /api/v3/klines` تسرد الاستجابة [0]–[11] أوقات الفتح والإغلاق، أسعار OHLC، `Volume` [5]، `Quote asset volume` [7]، عدد الصفقات [8]، وحجم شراء taker بوحدتي الأصل [9] والتسعير [10]؛ [11] حقل `Ignore`. توثق ملاحظات الطلب `timeZone` الافتراضي `0 (UTC)`، وتعرّف Klines بوقت الفتح. **المصدر:** S-P4-03، “Kline/Candlestick data” > “Responses” [0]–[11] وملاحظات `timeZone`.",
            "- في Binance Spot REST `GET /api/v3/klines` تسرد الاستجابة [0]–[11] أوقات الفتح والإغلاق، أسعار OHLC، `Volume` [5]، `Quote asset volume` [7]، عدد الصفقات [8]، وحجم شراء taker بوحدتي الأصل [9] والتسعير [10]؛ [11] حقل `Ignore`. لا تضيف هذه البطاقة تفسيراً تفصيلياً لمعنى `timeZone` أو توقيت `startTime` و`endTime`؛ لم يُحسم ذلك في ملف الأدلة المحلي. **المصدر:** S-P4-03، “Kline/Candlestick data” > “Responses” [0]–[11]."
        ),
        "K-P4-003": (
            "- **حالة موجبة:** عقد آجل من نطاق CME، مع حجم موثق للفترة، والسؤال هو هل يحدد الحجم وحده إن كان المتداولون يشترون/يبيعون أو يفتحون/يغلقون المراكز؟ **المتوقع:** لا ينطبق استنتاج الاتجاه؛ يطابق هذا حد المصدر. **المرتكز:** `S-P4-05`، “Summary”.\n- **مثال مضاد:** نقل تعريف عقود CME إلى حجم Binance Spot أو Bybit Perpetual، أو اعتبار قيمة `Volume` الخام في سوق أعلى من حجم عقود في سوق آخر دليلًا على مشاركة أو اتجاه أكبر. **المتوقع:** لا ينطبق؛ نوع السوق وتعريف الحقول والوحدات والتغطية غير متكافئة، والمصادر لا تسند هذا النقل. **المرتكز:** `S-P4-05`، نطاق الصفحة كما قيده `phase4_source_evidence.md` السطر 35؛ و`S-P4-03`، مخطط Binance Spot Kline والحقول المحددة، السطور 19–23.",
            "- **حالة موجبة:** عقد آجل ضمن نطاق CME، مع حجم فترة معلوم؛ يطلب السؤال تعريف الحجم كما تصفه CME، لا تفسير اتجاه الحركة. **المتوقع:** `APPLIES` لتعريف CME المحدود بأنه عدد العقود المتداولة خلال الفترة. **المرتكز:** `S-P4-05`، “What is Volume?”.\n- **مثال مضاد:** على بيانات CME نفسها، يُطلب استنتاج ما إذا كان الحجم وحده يحدد شراء المشاركين أو بيعهم، أو فتح المراكز أو إغلاقها. **المتوقع:** `DOES_NOT_APPLY` لهذا الاستنتاج، وفق حد CME المعلن. **المرتكز:** `S-P4-05`، “Summary”."
        ),
        "K-P4-004": (
            "وفق S-P4-06، في قسم **“Calculating OBV”**، يُضاف حجم الفترة الحالية إلى OBV السابق إذا كان إغلاقها أعلى من السابق، ويُطرح إذا كان أدنى، ويبقى OBV بلا تغيير عند تساوي الإغلاقين. أي: `OBV_t = OBV_{t-1} + V_t` عندما `C_t > C_{t-1}`؛ `OBV_t = OBV_{t-1} - V_t` عندما `C_t < C_{t-1}`؛ وإلا `OBV_t = OBV_{t-1}`. يصف المصدر المؤشر بأنه مجموع تراكمي، ويذكر أن قيمة البداية تتبع حجم الفترة الأولى بإشارته.",
            "وفق S-P4-06، في قسم **“Calculating OBV”**، يُضاف حجم الفترة الحالية إلى OBV السابق إذا كان إغلاقها أعلى من السابق، ويُطرح إذا كان أدنى، ويبقى OBV بلا تغيير عند تساوي الإغلاقين. أي: `OBV_t = OBV_{t-1} + V_t` عندما `C_t > C_{t-1}`؛ `OBV_t = OBV_{t-1} - V_t` عندما `C_t < C_{t-1}`؛ وإلا `OBV_t = OBV_{t-1}`. يصف المصدر المؤشر بأنه مجموع تراكمي. لا تثبت الملاحظات المحلية اصطلاحاً محدداً لتهيئة القيمة الأولى؛ يسجل أي تطبيق اصطلاح البداية الذي اختاره منفصلاً ولا ينسبه إلى المصدر."
        ),
        "K-P4-005": (
            "**FACT — نتيجة تجريبية محدودة:** تعرض الدراسة علاقة إحصائية قصيرة الأجل بين OFI وتغير السعر وعلاقة بمعامل العمق ضمن بيانات NYSE TAQ وعينة أسهم أمريكية وفترة الدراسة؛ وتناقش الحاشية 3 احتمال التداخل الميكانيكي لأن أحداثاً مغيرة للسعر تدخل في OFI. هذه نتيجة عينة/تصميم محددين، وليست قانوناً سببياً عاماً. **المصدر:** S-P4-08، الملخص والقسمان 2.2–2.3، القسم 5 والحاشية 3.",
            "**FACT — نتيجة تجريبية محدودة:** تعرض الدراسة علاقة إحصائية قصيرة الأجل بين OFI وتغير السعر وعلاقة بمعامل العمق ضمن عينة الأسهم والفترة التي درستها؛ وتناقش الحاشية 3 احتمال التداخل الميكانيكي لأن أحداثاً مغيرة للسعر تدخل في OFI. لا تحدد الملاحظات المحلية تفاصيل قاعدة البيانات بما يكفي لتسمية NYSE TAQ. هذه نتيجة عينة/تصميم محددين، وليست قانوناً سببياً عاماً. **المصدر:** S-P4-08، الملخص والأقسام 2.2–2.3 و5 والحاشية 3."
        ),
        "K-P4-007": (
            "لـBinance Spot فقط: S-P4-03، `GET /api/v3/klines`، ملاحظة `timeZone` وحقلا الاستجابة [0] `Open time` و[6] `Close time`: توثق الصفحة أن المنطقة الافتراضية `0`، وأن فواصل Kline تُفسر في `timeZone` المحدد عند تقديمه، بينما يظل `startTime` و`endTime` بتوقيت UTC. هذا لا يصف كل المنصات أو المنتجات.",
            "لـBinance Spot فقط: يسجل S-P4-03 endpoint `GET /api/v3/klines` وحقلي الاستجابة [0] `Open time` و[6] `Close time`، كما يذكر وجود معامل `timeZone`. لا تنسب هذه البطاقة معنى تفصيلياً للمعامل أو تفسير UTC لـ`startTime` و`endTime` لأن الملاحظات المحلية لا تحفظ سنداً قابلاً للفحص لهذه التفاصيل. لا يصف المصدر جميع المنصات أو المنتجات."
        ),
        "K-P4-008": (
            "في سياق **Pine Script**، قد تحتوي أشرطة الزمن الحقيقي معلومات غير مؤكدة من شمعة إطار أعلى (HTF) ما تزال قيد التطور؛ وتوثق الصفحة مثالًا على `high` غير المؤكد وإعادة كتابة النتائج بعد إعادة تحميل السكربت. كذلك تحذر من أن `request.security()` مع `barmerge.lookahead_on` ودون إزاحة تاريخية ملائمة قد يعرض قيمة `high` النهائية لشمعة HTF على أشرطة تاريخية قبل أن تكون متاحة حينها. المثال الموثق لتفادي هذا التسرب يزيح التعبير، مثل `high[1]` مع `lookahead_on`، للحصول على قيمة HTF سابقة مؤكدة وفق نمط Pine المذكور. لا يعني ذلك حظر `lookahead_on` في كل استعمال.",
            "في سياق **Pine Script**، قد تحتوي أشرطة الزمن الحقيقي معلومات غير مؤكدة من شمعة إطار أعلى (HTF) ما تزال قيد التطور؛ وتوثق الصفحة مثالاً على قيمة `high` غير المؤكدة وإعادة كتابة النتائج بعد إعادة تحميل السكربت. وتحذر من أن `request.security()` مع `barmerge.lookahead_on` ودون إزاحة تاريخية ملائمة قد يعرض قيمة HTF النهائية تاريخياً قبل وقت توافرها. تصف الوثيقة نمطاً يستخدم إزاحة مناسبة للحصول على قيمة HTF سابقة مؤكدة؛ لا أعيد هنا صيغة برمجية بعينها لأن ملخصات المصدر المحلي لا تثبتها. لا يعني ذلك حظر `lookahead_on` في كل استعمال."
        ),
        "K-P4-010": (
            "- لاختبار White: عرّف مجموعة المرشحين ومقياس الأداء والـbenchmark، وراعِ إحصاء الاختبار وإجراء bootstrap وافتراضات الورقة، ومنها شروط السكون والانتظام المبينة في §2.a.\n- لـCSCV/PBO: وفّر سلسلة أداء لكل تجربة في مصفوفة `T × N` بمحاذاة مشتركة، ومقياساً قابلاً للحساب على الأجزاء. تقسيم الخوارزمية 2.3 يستخدم `S` زوجياً من الكتل المتساوية، ويختار `S/2` كتل لـIS ويستخدم متممها لـOOS.\n- لا يكفي سجل نصي للتجارب أو عددها وحده. اختبار تصنيف/استرجاع أو أمثلة اصطناعية بلا مصفوفة أداء مناسبة ليس مدخلاً كافياً لحساب PBO/Reality Check بهذا المعنى. يعرض Bailey تطبيقاً على سلسلة أسعار مولّدة عشوائياً (§6)، لذا فالاصطناعية وحدها لا تمنع الحساب؛ يقتصر الاستنتاج على ذلك الإعداد.",
            "- **White Reality Check:** تتبع تعريف الإحصاء وإجراء bootstrap والافتراضات المعلنة في الورقة؛ لا تضف هذه البطاقة شروطاً تفصيلية إضافية لا تثبتها الملاحظات المحلية. يلزم تحديد مجموعة المرشحين ومقياس الأداء والـbenchmark حتى يكون سؤال الاختبار واضحاً.\n- **CSCV/PBO:** تتطلب الصيغة المقصودة بيانات أداء قابلة للترتيب لكل تجربة ضمن تقسيمات متزامنة كما يشرح المصدر؛ توثّق الورقة طريقة إنشاء الكتل واختيار IS/OOS. لا تُحوّل هذا الوصف إلى اختبار واحد مع White Reality Check.\n- لا يكفي عدّ التجارب وحده. لا يُحكم بأن مقاييس التصنيف أو الاسترجاع غير صالحة بذاتها؛ يتوقف الانطباق على تعريف تجربة ومقياس ومدخلات متوافقة مع الطريقة المقصودة."
        ),
    }
    if card_id in changes:
        old, new = changes[card_id]
        if old not in text:
            raise ValueError(f"required correction anchor missing in {card_id}: {old[:90]}")
        text = text.replace(old, new, 1)

    if card_id == "K-P4-001":
        text = text.replace("II.B (استخراج extrema والنافذة وتأخر `d`)", "II.B (استخراج extrema وخطوات الخوارزمية)")
    if card_id == "K-P4-008":
        text = text.replace("وصيغتا `high` و`high[1]`", "ووصف الإزاحة اللازمة في نمط HTF")
        text = text.replace("مثل `high[1]` مع `lookahead_on`", "بإزاحة مناسبة وفق نمط الوثيقة")
        text = text.replace("تستخدم الوثيقة مثالًا محددًا `high[1]`", "تشرح الوثيقة الحاجة إلى إزاحة مناسبة")
        text = text.replace("وفق نمط الوثيقة وفق نمط الوثيقة", "وفق نمط الوثيقة")
    if card_id == "K-P4-010":
        old_test = "**حالة موجبة:** تُجرى مقارنة بين مجموعة محددة من الاستراتيجيات باستخدام سلسلة عوائد متزامنة لكل استراتيجية، ثم يُختار الأفضل IS. يمكن تطبيق CSCV على المصفوفة لتقدير PBO ضمن هذه المجموعة والمقياس والتقسيمات؛ ويمكن تطبيق White إذا عُرّف benchmark واختُبرت فرضية التفوق المقابلة. لا ينتج عن ذلك توقع ربحية.\n\n**مثال مضاد:** لا توجد إلا درجات استرجاع وتصنيف لأسئلة، ولا توجد سلسلة أداء/عوائد لكل إعداد في مصفوفة متزامنة. المتوقع: لا ينطبق حساب PBO/Reality Check المالي على هذه الدرجات وحدها؛ ينقصه نوع البيانات الذي تتطلبه الطريقتان."
        new_test = "**حالة موجبة — White:** توجد مجموعة محددة من نماذج/استراتيجيات قابلة للمقارنة، ومقياس أداء وbenchmark معرفان؛ ينطبق فحص Reality Check على سؤال التفوق المحدد وبإعداد الورقة.\n\n**حالة موجبة — CSCV/PBO:** توجد مصفوفة أداء متزامنة `T × N` لكل تجربة ويمكن تقسيمها بالطريقة المعرّفة؛ ينطبق تقدير PBO على مجموعة التجارب والمقياس والتقسيم المحددين.\n\n**مثال مضاد:** لا تتوفر طريقة مناسبة لتكوين مقارنة White أو مدخلات أداء متوافقة مع CSCV/PBO؛ وجود أرقام تصنيف/استرجاع وحده لا يحسم الانطباق، ما لم تُعرّف التجارب والمقياس والمصفوفة المطلوبة. المتوقع عند غياب المدخلات اللازمة للطريقة المعنية: `INSUFFICIENT_DATA`."
        if old_test not in text:
            raise ValueError("K-P4-010 test anchor missing")
        text = text.replace(old_test, new_test, 1)
    return text


def patch_source_claim(card_id: str, claim: dict[str, Any]) -> dict[str, Any]:
    c = copy.deepcopy(claim)
    t = str(c.get("claim", ""))
    if card_id == "K-P4-001" and ("`d`" in t or "عدد الأيام" in t or "عدد أيام" in t):
        c["support_verdict"] = "UNSUPPORTED_SUSPEND"
        c["evidence_type"] = "NOT_ASSESSED"
        c["editorial_action"] = "معلّق بعد المراجعة المستقلة: ملف الأدلة المحلي لا يثبت هذا التفصيل الكمي؛ حُذف من البطاقة المصححة ولا يعمم."
    elif card_id == "K-P4-002" and ("timeZone" in t or "startTime" in t or "endTime" in t):
        c["support_verdict"] = "UNSUPPORTED_SUSPEND"
        c["evidence_type"] = "NOT_ASSESSED"
        c["editorial_action"] = "معلّق بعد المراجعة المستقلة: لا يُحتفظ بدلالات timeZone أو UTC الدقيقة دون موضع قابل للفحص."
    elif card_id == "K-P4-004" and ("قيمة البدء" in t or "قيمة البداية" in t or "تهيئة" in t):
        c["claim"] = "المصدر يصف OBV بأنه مجموع تراكمي، ويذكر أن القيمة المطلقة ليست موضع التركيز في تفسيره."
        c["support_verdict"] = "DIRECT_SUPPORT_WITHIN_SCOPE"
        c["editorial_action"] = "الإبقاء على الجزء المسند عن المجموع التراكمي والقيمة المطلقة فقط؛ حُذف تفصيل تهيئة أول قيمة لأن موضعه غير متحقق في ملف الأدلة المحلي."
    elif card_id == "K-P4-005" and "NYSE TAQ" in t:
        c["claim"] = t.replace("ضمن بيانات NYSE TAQ وعينة الأسهم والفترة المدروستين", "ضمن عينة الأسهم والفترة التي درستها")
        c["editorial_action"] = "قُيد وصف العينة بما تثبته الملاحظات المحلية؛ حذفت تسمية NYSE TAQ وتفاصيلها غير المثبتة هنا."
    elif card_id == "K-P4-007" and ("timeZone" in t or "startTime" in t or "endTime" in t):
        c["claim"] = "يسجل مرجع Binance Spot Kline الحقول [0] وقت الفتح و[6] وقت الإغلاق، ويذكر وجود معامل timeZone؛ لا تُسند هنا دلالات تفصيلية غير مثبتة في الملاحظات المحلية."
        c["support_verdict"] = "PARTIAL_SUPPORT_NARROW"
        c["editorial_action"] = "تضييق الادعاء إلى أسماء الحقول ووجود المعامل؛ حذف تفسير default وUTC وstartTime/endTime غير المتحقق."
    elif card_id == "K-P4-008" and ("high[1]" in t or "high` مع" in t):
        c["claim"] = "في نمط Pine الموثق، تتطلب قراءة قيمة HTF سابقة مؤكدة إزاحة تاريخية مناسبة عند استخدام lookahead_on؛ لا يحدد هذا السجل صيغة برمجية بعينها."
        c["locator"] = "S-P4-10، مواضع Higher timeframes وAvoiding repainting — Higher-timeframe data؛ إزاحة مناسبة موصوفة في نمط HTF، دون نقل صيغة غير متحققة من الملخص المحلي."
        c["editorial_action"] = "تعميم المثال إلى شرط الإزاحة فقط؛ الصيغة high[1] غير متحققة من ملخص المصدر المحلي."
    elif card_id == "K-P4-010" and re.search(r"stationarity|regularity|السكون|الانتظام", t, re.I):
        c["support_verdict"] = "UNSUPPORTED_SUSPEND"
        c["evidence_type"] = "NOT_ASSESSED"
        c["editorial_action"] = "معلّق بعد المراجعة المستقلة؛ لا تحفظ شروطاً إضافية للسكون/الانتظام دون موضع صريح قابل للفحص."
    return c


def map_claim(card_id: str, index: int, raw: dict[str, Any], sources: dict[str, dict[str, str]],
              independent: dict[str, Any]) -> dict[str, Any]:
    c = patch_source_claim(card_id, raw)
    ids = source_tokens(str(c.get("source_id", "")))
    refs = []
    unknown = []
    for sid in ids:
        if sid in sources:
            refs.append(source_row_to_ref(sources[sid], str(c.get("locator", "UNRESOLVED")), str(c.get("support_verdict", ""))))
        else:
            unknown.append(sid)
    internal = []
    if "PR9" in str(c.get("source_id", "")) or "PR #9" in str(c.get("source_id", "")):
        internal.append("../provenance/pr9_phase4_1_report.md")
    if not ids and c.get("source_id"):
        unknown.append(str(c["source_id"]))

    disposition = evidence_disposition(str(c.get("support_verdict", "")))
    evidence_type = str(c.get("evidence_type", "NOT_ASSESSED"))
    if evidence_type not in {
        "DIRECT_SOURCE_STATEMENT", "TECHNICAL_OR_MATHEMATICAL_DERIVATION",
        "EMPIRICAL_RESULT", "INTERPRETIVE_GUIDANCE", "PROPOSED_PROCEDURE", "NOT_ASSESSED"
    }:
        evidence_type = "NOT_ASSESSED"
    rationale = (
        f"مراجعة المصدر: {c.get('support_verdict','UNASSESSED')}. "
        f"إجراء التحرير: {c.get('editorial_action','غير محدد')}. "
        "لم تُسند درجة قوة لكل ادعاء في المراجعة؛ لذلك القيمة NOT_ASSESSED وليست حكماً احتمالياً."
    )
    return {
        "claim_id": f"{card_id}-C{index:02d}",
        "text": str(c.get("claim", "")),
        "claim_type": c.get("claim_type", "INTERPRETATION"),
        "evidence_type": evidence_type,
        "evidence_strength": "INSUFFICIENT" if disposition == "SUSPEND" else "NOT_ASSESSED",
        "evidence_rationale": rationale,
        "review_disposition": disposition,
        "reviewer_support_verdict": str(c.get("support_verdict", "UNASSESSED")),
        "source_refs": refs,
        "unresolved_source_labels": unknown,
        "internal_refs": internal,
        "source_claim_payload": copy.deepcopy(raw),
    }


def test_case(card_id: str, kind: str, obj: dict[str, Any], validity: str) -> dict[str, Any]:
    return {
        "test_id": f"{card_id}-{'PT' if kind == 'POSITIVE' else 'CX'}",
        "kind": kind,
        "setup": str(obj.get("setup", "")),
        "expected": str(obj.get("expected", "INSUFFICIENT_DATA")),
        "rationale": str(obj.get("rationale", "")),
        "evidence_anchor": str(obj.get("evidence_anchor", "")),
        "independent_validity": validity,
    }


def corrected_tests(card_id: str, review: dict[str, Any], ind: dict[str, Any]) -> list[dict[str, Any]]:
    test_note = ind.get("test_validity", "")
    validity = "PASS" if any(word in test_note for word in ("صالح", "صحيح", "سليم")) else "NOT_REVIEWED"
    if card_id in {"K-P4-003", "K-P4-010"}:
        validity = "REVISED_AFTER_REVIEW"
    pos = copy.deepcopy(review["positive_test"])
    neg = copy.deepcopy(review["counterexample_test"])
    if card_id == "K-P4-003":
        pos = {
            "setup": "عقد آجل ضمن نطاق CME، مع حجم فترة معلوم؛ يطلب السؤال تعريف الحجم كما تصفه CME، لا تفسير اتجاه الحركة.",
            "expected": "APPLIES",
            "rationale": "يختبر تطبيق تعريف الحجم في مصدره ونطاقه. لا يختبر استنتاج اتجاه الشراء/البيع.",
            "evidence_anchor": "S-P4-05، “What is Volume?”"
        }
        neg = {
            "setup": "على بيانات CME نفسها، يُطلب استنتاج ما إذا كان الحجم وحده يحدد شراء المشاركين أو بيعهم، أو فتح المراكز أو إغلاقها.",
            "expected": "DOES_NOT_APPLY",
            "rationale": "هذا هو حد الاستدلال الذي تصرح به CME؛ وهو اختبار مضاد لا اختبار موجب.",
            "evidence_anchor": "S-P4-05، “Summary”"
        }
    if card_id == "K-P4-008":
        pos["setup"] = "في Pine، يقارن الاختبار بين قيمة HTF غير مؤكدة على شريط realtime ونمط موثق يستخدم إزاحة تاريخية مناسبة للحصول على قيمة سابقة مؤكدة؛ لا يشترط صيغة كود غير محفوظة في ملخص المصدر المحلي."
        pos["rationale"] = "يختبر المفهوم على مستوى توقيت قيمة HTF والإزاحة الموثقة، لا على صيغة high[1] بعينها."
        pos["evidence_anchor"] = "S-P4-10، Higher timeframes وAvoiding repainting — Higher-timeframe data."
    if card_id == "K-P4-010":
        return [
            {"test_id": f"{card_id}-PT-WHITE", "kind": "POSITIVE", "setup": "توجد مجموعة محددة من النماذج/الاستراتيجيات القابلة للمقارنة، ومقياس أداء وbenchmark معرفان.", "expected": "APPLIES", "rationale": "يختبر تطبيق White Reality Check على سؤال التفوق المقارن المحدد ووفق إعداد الورقة.", "evidence_anchor": "S-P4-12، وصف benchmark والفرضية والإحصاء وإجراء bootstrap.", "independent_validity": "REVISED_AFTER_REVIEW"},
            {"test_id": f"{card_id}-PT-CSCV", "kind": "POSITIVE", "setup": "توجد مصفوفة أداء متزامنة T×N لكل تجربة ويمكن تقسيمها بالطريقة المعرّفة في المصدر.", "expected": "APPLIES", "rationale": "يختبر CSCV/PBO منفصلاً عن White وعلى مجموعة التجارب ومقياس الترتيب المحددين.", "evidence_anchor": "S-P4-13، التعريفان 2.1–2.2 والخوارزمية 2.3.", "independent_validity": "REVISED_AFTER_REVIEW"},
            {"test_id": f"{card_id}-CX", "kind": "COUNTEREXAMPLE", "setup": "لا تتوفر طريقة مقارنة متوافقة مع White أو مدخلات أداء صالحة للتقسيم وفق CSCV/PBO؛ توجد أرقام تصنيف/استرجاع فقط من دون تعريف تجربة ومقياس ومصفوفة مناسبة.", "expected": "INSUFFICIENT_DATA", "rationale": "نوع الأرقام وحده لا يجعل الاختبارين صالحين أو غير صالحين؛ الحكم يتوقف على بنية المدخلات المحددة لكل طريقة.", "evidence_anchor": "S-P4-12 وS-P4-13 ضمن نطاق المنهجيتين كما لخصته ملاحظات PR #9.", "independent_validity": "REVISED_AFTER_REVIEW"}
        ]
    return [test_case(card_id, "POSITIVE", pos, validity), test_case(card_id, "COUNTEREXAMPLE", neg, validity)]


def relation_records(row: dict[str, str]) -> list[dict[str, str]]:
    out = []
    for target in split_ids(row.get("related_ids", "")):
        out.append({"relation_type": "RELATED_TO", "target_id": target,
                    "rationale": "أُخذت العلاقة من PR #8 related_ids؛ لم يسجل صف الفهرس تعليل العلاقة.",
                    "rationale_origin": "MIGRATION_NOTE", "status": "OPEN"})
    for target in split_ids(row.get("contradiction_ids", "")):
        out.append({"relation_type": "CONFLICTS_WITH", "target_id": target,
                    "rationale": "أُخذت العلاقة من PR #8 contradiction_ids؛ لم يسجل صف الفهرس تعليل الحل.",
                    "rationale_origin": "MIGRATION_NOTE", "status": "OPEN"})
    return out


def related_artifacts(ids: str, relation: str) -> list[dict[str, str]]:
    return [{"artifact_id": x, "uri_or_path": f"UNRESOLVED:{x}", "relation": relation,
             "rationale": "المعرّف موجود في الفهرس القديم؛ لم يرفق سجل الحالة/التجربة نفسه في اللقطة."}
            for x in split_ids(ids)]


def build_field_map() -> list[dict[str, str]]:
    maps: dict[str, tuple[str, str]] = {
        "knowledge_id": ("knowledge_id", "exact"),
        "title": ("identity.title; original retained in legacy_payload", "reviewed title used; original exact value retained"),
        "claim_type": ("claims[].claim_type; legacy_record_metadata.claim_type_raw", "record-level field not copied to every atomic claim"),
        "knowledge_layer": ("knowledge_layer", "exact enum value"),
        "school": ("classification.school", "exact"),
        "concept_tags": ("classification.concept_tags", "split semicolon list; raw exact string preserved"),
        "asset_or_domain": ("scope.asset_or_domain", "exact"),
        "market_scope": ("scope.market", "exact"),
        "timeframe_scope": ("scope.timeframe", "exact"),
        "verification_status": ("knowledge_state; legacy_record_metadata.verification_status_raw", "exact only when value belongs to canonical enum; original exact value retained"),
        "evidence_grade": ("legacy_record_metadata.evidence_grade_raw", "not mapped to claim-level evidence_strength; scale/meaning not equivalent"),
        "source_ids": ("record_sources[]; each source linked from registry", "split ids and join to source registry; no claim-level assignment inferred"),
        "related_ids": ("relationships[] RELATED_TO", "split list; rationale remains explicitly unresolved"),
        "contradiction_ids": ("relationships[] CONFLICTS_WITH", "split list; open conflict, no resolution inferred"),
        "case_ids": ("related_cases[]", "split ids; paths unresolved because artifacts absent"),
        "experiment_ids": ("related_experiments[]", "split ids; paths unresolved because artifacts absent"),
        "record_path": ("legacy_record_metadata.record_path_raw", "path retained; no file is inferred to exist"),
        "created_at_utc": ("legacy_record_metadata.created_at_utc_raw", "exact raw string retained; date-only value not promoted to timestamp"),
        "last_reviewed_at_utc": ("legacy_record_metadata.last_reviewed_at_utc_raw", "exact raw string retained; not treated as a review event"),
        "notes": ("legacy_record_metadata.notes_raw", "exact"),
        "definition": ("identity.definition; retrieval.search_fields[search_definition]", "search text is preserved exactly but not promoted to atomic claim"),
        "source_id": ("record_sources[] or claims[].source_refs[]", "single source mapped per supplied source record; rows absent in PR #7 so untested"),
        "source_uri": ("record_sources[].uri or claims[].source_refs[].uri", "exact URL mapping; rows absent in PR #7 so untested"),
        "source_locator": ("claims[].source_refs[].claim_locator", "claim locator required; row-level PR #7 locator has no records"),
        "source_snapshot_path": ("source_ref snapshot metadata / legacy source registry", "no equivalent column in PR #8 registry; PR #7 has no rows; unresolved for actual value"),
        "source_line_start": ("claims[].source_refs[].claim_locator", "line-range can be represented as locator but cannot be split without a row; untested"),
        "source_line_end": ("claims[].source_refs[].claim_locator", "line-range can be represented as locator but cannot be split without a row; untested"),
        "source_sha256": ("record_sources[].archive_hash; original quality_notes", "hash scope must remain as stated; never interpreted as upstream bytes"),
        "applicability_conditions": ("applicability_conditions[]", "text retained as one item; row values absent in PR #7"),
        "exclusion_conditions": ("exclusion_conditions[]", "text retained as one item; row values absent in PR #7"),
        "retrieval_terms": ("retrieval.search_fields / search_terms", "preserve original field and value; no weights inferred"),
        "required_features": ("scope.data_fields or applicability_conditions[]", "semantic choice unresolved absent rows; preserve payload"),
        "excluded_features": ("exclusion_conditions[]", "semantic mapping plausible but untested; preserve payload"),
        "asset_scope": ("scope.asset_or_domain", "value test absent"),
        "market_scope": ("scope.market", "value test absent"),
        "timeframe_scope": ("scope.timeframe", "value test absent"),
        "evidence_strength": ("claims[].evidence_strength; legacy record-level score stays raw", "do not map record grade to claim strength; no PR #7 rows"),
        "evidence_rationale": ("claims[].evidence_rationale", "claim-level rationale not present in PR #7 actual rows"),
        "status": ("knowledge_state", "vocabulary crosswalk required; PR #7 rows absent"),
        "relationship_rationale": ("relationships[].rationale", "no rationale can be inferred; preserve as unresolved"),
        "approval_reference": ("review_history[].reference", "no actual PR #7 rows; no owner approval inferred"),
        "approved_by": ("review_history[].actor", "no actual PR #7 rows; no owner approval inferred"),
        "approved_at_utc": ("review_history[].timestamp_utc", "no actual PR #7 rows; no owner approval inferred"),
        "approval_commit": ("review_history[].commit_sha", "no actual PR #7 rows; no owner approval inferred"),
        "version": ("revision", "format/value mapping needs row-level validation; untested for PR #7"),
        "updated_at_utc": ("review_history[] or legacy metadata", "not converted to review event without actor/reference"),
    }
    rows = []
    for schema, header in [("PR2", PR2_HEADER), ("PR7", PR7_HEADER), ("PR8", PR8_HEADER), ("PR8_SOURCE_REGISTRY", SOURCE_HEADER)]:
        for name in header:
            target, rule = maps.get(name, ("legacy_payloads[].fields", "exact preservation only; no silent semantic mapping"))
            if schema == "PR2" or schema == "PR7":
                status = "NOT_EXERCISED_NO_DATA_ROWS"
                note = "Header-only snapshot; mapping rule is proposed and not value-tested."
            elif schema == "PR8_SOURCE_REGISTRY":
                source_map = {
                    "source_id": "record_sources[].source_id",
                    "title": "record_sources[].title",
                    "author_or_provider": "record_sources[].provider_or_author",
                    "url": "record_sources[].uri",
                    "source_type": "record_sources[].source_type",
                    "published_at_utc": "record_sources[].published_at_utc",
                    "retrieved_at_utc": "record_sources[].retrieved_at_utc",
                    "claim_scope": "record_sources[].registry_claim_scope",
                    "archive_hash": "record_sources[].archive_hash",
                    "quality_notes": "record_sources[].quality_notes",
                    "status": "record_sources[].registry_status",
                }
                target = source_map[name]
                rule = "exact value; duplicated to referenced records and also preserved in raw registry snapshot"
                status = "VALUE_TESTED_19_ROWS"
                note = "All 19 source rows round-trip exactly; archive_hash scope remains local-note hash per quality_notes."
            else:
                status = "VALUE_TESTED_13_ROWS"
                note = "Each original field/value preserved in canonical legacy_payloads; transformations are checked by round-trip assertions."
            rows.append({"legacy_schema": schema, "legacy_field": name, "canonical_path": target,
                         "transformation_rule": rule, "test_status": status, "boundary_or_loss_guard": note})
    return rows


def extract_ids_and_search_terms(text: str) -> list[str]:
    # Search terms are supplemental; exact, weighted source fields remain untouched.
    return [x.strip() for x in re.split(r"[;|,\n]", text) if x.strip()]


def build_record(row: dict[str, str], field_order: list[str], source_rows: dict[str, dict[str, str]],
                 review: dict[str, Any], independent: dict[str, Any], rank: int | None,
                 rank_info: dict[str, Any] | None) -> dict[str, Any]:
    kid = row["knowledge_id"]
    card_id = kid
    original_payload = {k: row[k] for k in field_order}
    source_ids = split_ids(row["source_ids"])
    record_sources = []
    warnings = []
    for sid in source_ids:
        if sid not in source_rows:
            warnings.append(f"record-level source id not found in registry: {sid}")
            continue
        record_sources.append(source_row_to_ref(source_rows[sid], "RECORD_LEVEL_ONLY: PR8 source_ids; not assigned to an individual claim", "UNASSIGNED_RECORD_LEVEL_SOURCE"))

    raw_reviewer_claims = review["source_claims"]
    claims = [map_claim(card_id, i, raw, source_rows, independent) for i, raw in enumerate(raw_reviewer_claims, 1)]
    if any(c["unresolved_source_labels"] for c in claims):
        warnings.append("one or more reviewer source labels could not be linked to a registry id; exact raw claim payload retained")

    # Preserve record-level sources even when a claim is suspended; do not infer claim links from PR8 source_ids.
    relationships = relation_records(row)
    tests = corrected_tests(card_id, review, independent)
    reviewed_markdown = patch_card(card_id, review["revised_card_markdown"])
    (CARDS / f"{card_id}.md").write_text(reviewed_markdown.rstrip() + "\n", encoding="utf-8")

    # The record definition uses the first reviewed atomic statement, while the old search_definition is preserved verbatim below.
    definition = claims[0]["text"] if claims else review["title"]
    event = {
        "event_id": f"{card_id}-IR-{REVIEW_JOB}",
        "event_type": "INDEPENDENT_REVIEW",
        "actor": f"independent validation job {REVIEW_JOB}",
        "timestamp_utc": REVIEWED_AT,
        "reference": f"phase4.2/provenance/reviewer/independent_validation.json#{card_id}",
        "commit_sha": PR8_SHA,
        "outcome": independent.get("verdict", "UNASSESSED"),
        "rationale": independent.get("source_alignment", "") + " Test review: " + independent.get("test_validity", ""),
    }
    retrieval_fields = [{"field": f, "value": row[f], "origin": f"PR8 knowledge_index.csv::{f}", "weight": None, "scope_gate": None} for f in SEARCH_FIELDS]
    source_payloads = [source_rows[sid] for sid in source_ids if sid in source_rows]
    record = {
        "schema_version": "ati.knowledge/1.0.0-proposal",
        "knowledge_id": kid,
        "revision": "0.1.0-proposal",
        "identity": {"title": review["title"], "definition": definition, "aliases": []},
        "claims": claims,
        "knowledge_state": row["verification_status"],
        "approval_state": "PENDING",
        "knowledge_layer": row["knowledge_layer"],
        "classification": {
            "school": row["school"],
            "concept_tags": split_ids(row["concept_tags"]),
            "asset_classes": [],
        },
        "scope": {
            "asset_or_domain": row["asset_or_domain"],
            "market": row["market_scope"],
            "venues": [],
            "timeframe": row["timeframe_scope"],
            "data_fields": [],
            "units": [],
            "scope_origin": "PR8 record-level scope fields; exact raw values retained in legacy payload; blank venues/data_fields/units mean unspecified, not universal.",
        },
        "applicability_conditions": list(review.get("applicability_conditions", [])),
        "exclusion_conditions": list(review.get("exclusion_conditions", [])),
        "invalidation_conditions": [],
        "record_sources": record_sources,
        "relationships": relationships,
        "related_cases": related_artifacts(row.get("case_ids", ""), "CASE_STUDY"),
        "related_experiments": related_artifacts(row.get("experiment_ids", ""), "EXPERIMENT"),
        "content_tests": tests,
        "review_history": [event],
        "retrieval": {
            "search_fields": retrieval_fields,
            "search_terms": extract_ids_and_search_terms(row["search_tags"]),
            "field_metadata": retrieval_fields,
        },
        "legacy_record_metadata": {
            "created_at_utc_raw": row["created_at_utc"],
            "last_reviewed_at_utc_raw": row["last_reviewed_at_utc"],
            "notes_raw": row["notes"],
            "claim_type_raw": row["claim_type"],
            "evidence_grade_raw": row["evidence_grade"],
            "verification_status_raw": row["verification_status"],
            "record_path_raw": row["record_path"],
        },
        "legacy_payloads": [{
            "source_schema": "PR8 knowledge_index.csv (26 columns)",
            "source_pr": 8,
            "source_head_sha": PR8_SHA,
            "source_path": "phase4.2/migration/fixtures/pr8_index.csv",
            "field_order": field_order,
            "fields": original_payload,
            "source_registry_rows": source_payloads,
        }],
        "migration_state": "MAPPED",
        "migration_warnings": warnings + [
            "Evidence strength is NOT_ASSESSED per atomic claim; PR8 evidence_grade is preserved raw and is not silently equated to that scale.",
            "Record-level source_ids are not assigned to claims; only reviewer claim-level source references are linked to claims.",
            "Approval state PENDING is a project-policy mapping; no owner approval exists and knowledge_state remains DRAFT.",
            "Candidate ranking is qualitative review only and does not approve or activate the record.",
        ],
        "candidate_assessment": {
            "shortlist_rank": rank,
            "scores_0_to_2": {k: review["candidate_scores"][k] for k in ["source_strength", "technical_accuracy", "applicability_clarity", "testability", "crypto_usefulness", "distinctness"]},
            "rationale": rank_info["reason"] if rank_info else "لم يرد ضمن الخمسة الأعلى في ترتيب المراجع المستقل؛ هذا ليس رفضاً للمفهوم.",
            "remaining_limit": rank_info["remaining_limit"] if rank_info else review["candidate_scores"].get("rationale", "تقييم نوعي فقط؛ لا اعتماد."),
            "not_an_approval": True,
        },
    }
    return record


def main() -> int:
    CARDS.mkdir(parents=True, exist_ok=True)
    RECORDS.mkdir(parents=True, exist_ok=True)
    h2, rows2 = read_csv(FIX / "pr2_index.csv")
    h7, rows7 = read_csv(FIX / "pr7_index.csv")
    h8, rows8 = read_csv(FIX / "pr8_index.csv")
    hs, source_list = read_csv(FIX / "pr8_source_registry.csv")
    if h2 != PR2_HEADER or h7 != PR7_HEADER or h8 != PR8_HEADER or hs != SOURCE_HEADER:
        raise ValueError("snapshot header mismatch; stop migration")
    if rows2 or rows7:
        raise ValueError("expected PR #2 and #7 header-only snapshots; refresh and audit before migrating rows")
    if len(rows8) != 13 or len(source_list) != 19:
        raise ValueError(f"unexpected actual data counts: PR8 rows={len(rows8)}, source rows={len(source_list)}")
    source_rows = {r["source_id"]: r for r in source_list}
    if len(source_rows) != len(source_list):
        raise ValueError("duplicate source_id in PR8 source registry")
    independent_doc = json.loads((REV / "independent_validation.json").read_text(encoding="utf-8"))
    independent = {x["id"]: x for x in independent_doc["card_reviews"]}
    rank_items = {x["id"]: x for x in independent_doc["ranking_rationale"]}
    if independent_doc.get("overall_verdict") != "NEEDS_REVISION":
        raise ValueError("unexpected independent-review verdict")

    records = []
    ids = set()
    for row in rows8:
        kid = row["knowledge_id"]
        if kid in ids:
            raise ValueError(f"duplicate knowledge_id: {kid}")
        ids.add(kid)
        review_path = REV / f"{kid}.json"
        if not review_path.exists() or kid not in independent:
            raise ValueError(f"missing preserved reviewer result for {kid}")
        review = json.loads(review_path.read_text(encoding="utf-8"))
        rank = TOP_FIVE.index(kid) + 1 if kid in TOP_FIVE else None
        rec = build_record(row, h8, source_rows, review, independent[kid], rank, rank_items.get(kid))
        with (RECORDS / f"{kid}.json").open("w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False, indent=2)
            f.write("\n")
        records.append(rec)

    with (PHASE / "migration" / "canonical_records.jsonl").open("w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")

    source_snapshot = {
        "source": "PR8 source registry snapshot",
        "source_pr": 8,
        "source_head_sha": PR8_SHA,
        "source_path": "phase4.2/migration/fixtures/pr8_source_registry.csv",
        "field_order": hs,
        "row_count": len(source_list),
        "rows": source_list,
        "hash_note": "archive_hash values are preserved exactly; quality_notes state that they hash local evidence notes, not upstream source bytes.",
    }
    with (PHASE / "migration" / "source_registry_snapshot.json").open("w", encoding="utf-8") as f:
        json.dump(source_snapshot, f, ensure_ascii=False, indent=2)
        f.write("\n")

    field_map = build_field_map()
    with (PHASE / "migration" / "field_mapping.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["legacy_schema", "legacy_field", "canonical_path", "transformation_rule", "test_status", "boundary_or_loss_guard"], lineterminator="\n")
        w.writeheader(); w.writerows(field_map)

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    try:
        from jsonschema import Draft202012Validator, FormatChecker
    except ImportError as e:
        raise RuntimeError("jsonschema 4.x is required; install project test dependency before validation") from e
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = []
    for rec in records:
        errors.extend(f"{rec['knowledge_id']}: {e.message} at {list(e.absolute_path)}" for e in validator.iter_errors(rec))
    if errors:
        raise ValueError("canonical JSON Schema validation failed:\n" + "\n".join(errors))

    # Exact round-trip assertions for every actual PR8 row and every source row.
    row_by_id = {r["knowledge_id"]: r for r in rows8}
    for rec in records:
        row = row_by_id[rec["knowledge_id"]]
        if rec["legacy_payloads"][0]["fields"] != row:
            raise ValueError(f"legacy row value/order loss: {rec['knowledge_id']}")
        if rec["legacy_payloads"][0]["field_order"] != h8:
            raise ValueError(f"legacy column order loss: {rec['knowledge_id']}")
        if rec["knowledge_state"] != row["verification_status"] or rec["knowledge_state"] != "DRAFT":
            raise ValueError(f"state changed or no longer DRAFT: {rec['knowledge_id']}")
        if rec["knowledge_layer"] != row["knowledge_layer"]:
            raise ValueError(f"knowledge layer changed: {rec['knowledge_id']}")
        for sr in rec["record_sources"]:
            raw = source_rows[sr["source_id"]]
            if raw not in rec["legacy_payloads"][0]["source_registry_rows"]:
                raise ValueError(f"source row not exactly preserved for {rec['knowledge_id']}:{sr['source_id']}")
    if source_snapshot["rows"] != source_list:
        raise ValueError("source registry round-trip loss")

    mapping_counts = {}
    for item in field_map:
        mapping_counts[item["legacy_schema"]] = mapping_counts.get(item["legacy_schema"], 0) + 1
    result = {
        "result": "PASS_LOSSLESS_PAYLOAD_WITH_EXPLICIT_SEMANTIC_BOUNDARIES",
        "main_sha_at_phase_start": MAIN_SHA,
        "source_heads": {"PR2": "8003144cc75ac9579c86dae573ceb0c51bcdafe5", "PR7": "b7ecace3bba9f14663bbfbfd5292349d29a2c593", "PR8": PR8_SHA, "PR9": "babc42d601702502622ad63ea916f563c289daed"},
        "old_schemas": {"PR2": {"columns": len(h2), "rows": len(rows2)}, "PR7": {"columns": len(h7), "rows": len(rows7)}, "PR8": {"columns": len(h8), "rows": len(rows8)}, "PR8_SOURCE_REGISTRY": {"columns": len(hs), "rows": len(source_list)}},
        "mapped_field_counts": mapping_counts,
        "canonical_records": len(records),
        "schema_validation": "PASS_DRAFT_2020_12_AND_FORMAT_CHECKER",
        "legacy_pr8_row_exact_roundtrips": len(records),
        "source_registry_exact_roundtrip_rows": len(source_list),
        "source_reference_links_claim_level": sum(len(c["source_refs"]) for r in records for c in r["claims"]),
        "unresolved_claim_source_labels": sum(len(c["unresolved_source_labels"]) for r in records for c in r["claims"]),
        "state_or_layer_silent_changes": 0,
        "all_knowledge_states_remain_DRAFT": all(r["knowledge_state"] == "DRAFT" for r in records),
        "all_approval_states_pending": all(r["approval_state"] == "PENDING" for r in records),
        "evidence_grade_rule": "PR8 evidence_grade retained raw; no silent mapping to atomic evidence_strength, which remains NOT_ASSESSED unless suspended.",
        "approval_rule": "approval_state is separate and PENDING; no owner approval event or approved knowledge is created.",
        "field_mapping_rows": len(field_map),
        "candidate_content_test_cases": sum(len(r["content_tests"]) for r in records if r["knowledge_id"] in TOP_FIVE),
        "candidate_content_test_cases_independently_reviewed_valid": sum(1 for r in records if r["knowledge_id"] in TOP_FIVE for t in r["content_tests"] if t["independent_validity"] == "PASS"),
        "post_correction_independent_review": False,
        "card_reviews": {x["id"]: {"verdict": x["verdict"], "score_adjustment": x["score_adjustment"], "critical_issues": x["critical_issues"]} for x in independent_doc["card_reviews"]},
        "top_five_ranked_proposals_not_approvals": TOP_FIVE,
        "limitations": [
            "PR #2 and PR #7 snapshots are header-only; their field maps are explicit but no row values can be tested.",
            "The original source registry contains 19 records; content hashes cover local evidence notes, not upstream source bytes.",
            "Reviewers did not assign claim-level evidence strength; it is explicitly NOT_ASSESSED rather than inferred from record grades.",
            "No external sources were added, and no market experiment or predictive/return test was run.",
            "The eight corrected cards were not independently reviewed a second time after edits; the five shortlisted cards were not among those eight corrections.",
            "Candidate content tests are conceptual cases; the 10 cases were judged valid by the independent reviewer, but no market outcome or model-performance test was run.",
            "Knowledge schema, cards and shortlist remain proposed; successful code checks do not approve content."
        ]
    }
    with (PHASE / "migration" / "migration_report.json").open("w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2); f.write("\n")

    print(json.dumps({k: result[k] for k in ["result", "old_schemas", "canonical_records", "schema_validation", "legacy_pr8_row_exact_roundtrips", "source_registry_exact_roundtrip_rows", "source_reference_links_claim_level", "unresolved_claim_source_labels", "state_or_layer_silent_changes", "field_mapping_rows", "all_knowledge_states_remain_DRAFT", "all_approval_states_pending"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
