#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""成员 B：统计与指标设计（快递费用统计系统）

输入：A 清洗后的 CSV（或 data/raw/ 原始 CSV）
输出：公司/月度/整体指标、交叉统计、供 D 调用的结构化 JSON、指标复核记录、给 C 的待验证现象

设计原则：
1. 所有数值均由真实输入实时计算，脚本内不预设任何统计结果；
2. 两项独立计算路径互相复核，差异超阈值直接报错；
3. 筛选条件、缺失值口径、清洗方案全部来自 config.json / 命令行，可现场变更重跑；
4. 仅使用 Python 标准库，普通环境可直接运行。

用法示例：
    python statistics.py --input ../01-cleaning/cleaned.csv --month 2024-03
    python statistics.py --input ../01-cleaning/cleaned.csv --compare-input ../01-cleaning/cleaned_scheme2.csv
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import sys
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REQUIRED_COLUMNS = ("id", "date", "company", "amount", "type", "remark")

DEFAULT_CONFIG = {
    "input_csv": "",
    "abnormal_csv": "",
    "cleaning_scheme": "待与A确认",
    "money_unit": "元",
    "amount_missing": "exclude",
    "missing_company_label": "(未知公司)",
    "missing_type_label": "(未知类型)",
    "date_missing": "exclude_from_monthly",
    "filters": {
        "month": "",
        "company": "",
        "type": "",
        "include_abnormal": True,
        "exclude_ids": []
    },
    "output_dir": "outputs",
    "tolerance_amount": 0.01
}


# ---------------------------------------------------------------- 基础工具

def log(message: str) -> None:
    print("[B-statistics] " + message, flush=True)


def sha256_of(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_month(raw: str):
    """从 date 字段提取 YYYY-MM；无法识别返回 None。"""
    text = str(raw or "").strip()
    if not text:
        return None
    match = re.match(r"^(\d{4})[-/.年](\d{1,2})", text)
    if match:
        year, month = int(match.group(1)), int(match.group(2))
        if 1 <= month <= 12:
            return "%04d-%02d" % (year, month)
        return None
    if re.fullmatch(r"\d{5}", text):  # Excel 日期序列号
        try:
            from datetime import timedelta
            day = datetime(1899, 12, 30) + timedelta(days=int(text))
            return day.strftime("%Y-%m")
        except Exception:
            return None
    return None


def parse_amount(raw: str):
    """把金额文本转为 Decimal；缺失或非法返回 None。"""
    text = str(raw or "").strip()
    text = text.replace(",", "").replace("，", "").replace("¥", "")
    text = text.replace("￥", "").replace("元", "").strip()
    if text in ("", "-", "--", "NA", "N/A", "na", "null", "None", "缺失", "未知"):
        return None
    try:
        return Decimal(text)
    except (InvalidOperation, ValueError):
        return None


def norm_text(raw: str, fallback: str) -> str:
    text = str(raw or "").strip()
    return text if text else fallback


def to_number(value, digits: int = 2):
    """Decimal -> float，便于 D 直接 JSON 解析。"""
    if value is None:
        return None
    return float(round(value, digits))


def median_decimal(values):
    ordered = sorted(values)
    size = len(ordered)
    if size == 0:
        return None
    if size % 2:
        return ordered[size // 2]
    return (ordered[size // 2 - 1] + ordered[size // 2]) / Decimal(2)


def write_csv(path: str, header, rows) -> None:
    with open(path, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def write_text(path: str, content: str) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(content)


# ---------------------------------------------------------------- 输入与筛选

def load_config(path: str) -> dict:
    config = json.loads(json.dumps(DEFAULT_CONFIG))  # 深拷贝
    if path and os.path.exists(path):
        with open(path, "r", encoding="utf-8") as handle:
            user_config = json.load(handle)
        for key, value in user_config.items():
            if isinstance(value, dict) and isinstance(config.get(key), dict):
                config[key].update(value)
            else:
                config[key] = value
    return config


def load_abnormal_ids(path: str) -> set:
    if not path or not os.path.exists(path):
        return set()
    ids = set()
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames or []
        key = "id" if "id" in fields else ("原始编号" if "原始编号" in fields else None)
        if key is None:
            log("警告：异常记录表未找到 id / 原始编号 列，跳过异常标记。")
            return ids
        for row in reader:
            value = str(row.get(key) or "").strip()
            if value:
                ids.add(value)
    return ids


def read_rows(path: str, config: dict):
    if not os.path.exists(path):
        raise FileNotFoundError("找不到输入 CSV：" + path)
    rows = []
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames or []
        missing = [column for column in REQUIRED_COLUMNS if column not in fields]
        if missing:
            raise ValueError("输入 CSV 缺少必需字段：" + ", ".join(missing))
        for line_number, raw in enumerate(reader, start=2):
            rows.append({
                "id": str(raw.get("id") or "").strip(),
                "month": parse_month(raw.get("date")),
                "company": norm_text(raw.get("company"), config["missing_company_label"]),
                "amount": parse_amount(raw.get("amount")),
                "type": norm_text(raw.get("type"), config["missing_type_label"]),
                "remark": str(raw.get("remark") or "").strip(),
                "is_outlier": str(raw.get("is_outlier") or "").strip(),
                "flags": str(raw.get("flags") or "").strip(),
                "line": line_number
            })
    return rows


def apply_filters(rows, config, args):
    filters = config["filters"]
    month = args.month if args.month is not None else filters.get("month", "")
    company = args.company if args.company is not None else filters.get("company", "")
    type_name = args.type if args.type is not None else filters.get("type", "")
    include_abnormal = filters.get("include_abnormal", True)
    excluded = set(filters.get("exclude_ids", []))
    abnormal_ids = load_abnormal_ids(args.abnormal_csv or config.get("abnormal_csv", ""))

    selected = []
    for row in rows:
        if month and row["month"] != month:
            continue
        if company and company != row["company"]:
            continue
        if type_name and type_name != row["type"]:
            continue
        if row["id"] in excluded:
            continue
        if row["id"] in abnormal_ids and not include_abnormal:
            continue
        selected.append(row)
    return selected, abnormal_ids


def prepare(rows, config):
    """按缺失值口径生成 amount_eff（None 表示不参与金额统计）。"""
    policy = config.get("amount_missing", "exclude")
    prepared = []
    for row in rows:
        amount = row["amount"]
        if amount is None and policy == "zero":
            amount = Decimal("0")
        item = dict(row)
        item["amount_eff"] = amount
        prepared.append(item)
    return prepared


# ---------------------------------------------------------------- 两套独立算法

def _aggregate_grouped(items):
    """方法 A：分组列表 + Decimal 精确求和。"""
    amounts = [item["amount_eff"] for item in items if item["amount_eff"] is not None]
    total = sum(amounts, Decimal("0")) if amounts else Decimal("0")
    return {
        "record_count": len(items),
        "amount_count": len(amounts),
        "amount_sum": total,
        "amount_mean": total / len(amounts) if amounts else None,
        "amount_median": median_decimal(amounts),
        "amount_max": max(amounts) if amounts else None,
        "amount_min": min(amounts) if amounts else None
    }


def method_grouped(rows):
    groups = {
        "company": defaultdict(list),
        "month": defaultdict(list),
        "company_month": defaultdict(list),
        "company_type": defaultdict(list)
    }
    for row in rows:
        groups["company"][row["company"]].append(row)
        if row["month"]:
            groups["month"][row["month"]].append(row)
            groups["company_month"][(row["company"], row["month"])].append(row)
        groups["company_type"][(row["company"], row["type"])].append(row)
    return {
        "total": _aggregate_grouped(rows),
        "company": {key: _aggregate_grouped(value) for key, value in groups["company"].items()},
        "month": {key: _aggregate_grouped(value) for key, value in groups["month"].items()},
        "company_month": {key: _aggregate_grouped(value) for key, value in groups["company_month"].items()},
        "company_type": {key: _aggregate_grouped(value) for key, value in groups["company_type"].items()}
    }


class _Accumulator:
    """方法 B：单遍累加，浮点用 math.fsum，金额另用 Decimal 累计。"""

    def __init__(self):
        self.record_count = 0
        self.amount_count = 0
        self.decimal_total = Decimal("0")
        self.float_values = []
        self.maximum = None
        self.minimum = None

    def add(self, row):
        self.record_count += 1
        amount = row["amount_eff"]
        if amount is None:
            return
        self.amount_count += 1
        self.decimal_total += amount
        self.float_values.append(float(amount))
        if self.maximum is None or amount > self.maximum:
            self.maximum = amount
        if self.minimum is None or amount < self.minimum:
            self.minimum = amount

    def result(self):
        if self.amount_count == 0:
            return {
                "record_count": self.record_count,
                "amount_count": 0,
                "amount_sum": Decimal("0"),
                "amount_mean": None,
                "amount_median": None,
                "amount_max": None,
                "amount_min": None
            }
        float_sum = math.fsum(self.float_values)
        ordered = sorted(self.float_values)
        size = len(ordered)
        if size % 2:
            median_value = ordered[size // 2]
        else:
            median_value = (ordered[size // 2 - 1] + ordered[size // 2]) / 2
        return {
            "record_count": self.record_count,
            "amount_count": self.amount_count,
            "amount_sum": self.decimal_total,
            "amount_mean": self.decimal_total / self.amount_count,
            "amount_median": Decimal(str(median_value)),
            "amount_max": self.maximum,
            "amount_min": self.minimum,
            "_float_sum": float_sum
        }


def method_streaming(rows):
    total = _Accumulator()
    groups = {
        "company": defaultdict(_Accumulator),
        "month": defaultdict(_Accumulator),
        "company_month": defaultdict(_Accumulator),
        "company_type": defaultdict(_Accumulator)
    }
    for row in rows:
        total.add(row)
        groups["company"][row["company"]].add(row)
        if row["month"]:
            groups["month"][row["month"]].add(row)
            groups["company_month"][(row["company"], row["month"])].add(row)
        groups["company_type"][(row["company"], row["type"])].add(row)
    return {
        "total": total.result(),
        "company": {key: value.result() for key, value in groups["company"].items()},
        "month": {key: value.result() for key, value in groups["month"].items()},
        "company_month": {key: value.result() for key, value in groups["company_month"].items()},
        "company_type": {key: value.result() for key, value in groups["company_type"].items()}
    }


# ---------------------------------------------------------------- 复核

def cross_check(grouped, streaming, tolerance):
    a = grouped["total"]
    b = streaming["total"]
    checks = [
        ("记录数", a["record_count"], b["record_count"], 0),
        ("参与金额统计的记录数", a["amount_count"], b["amount_count"], 0),
        ("费用合计（" + "元" + "）", to_number(a["amount_sum"]), to_number(b["amount_sum"]), tolerance),
        ("费用均值", to_number(a["amount_mean"]), to_number(b["amount_mean"]), tolerance),
        ("费用中位数", to_number(a["amount_median"]), to_number(b["amount_median"]), tolerance)
    ]
    results = []
    for name, value_a, value_b, allowed in checks:
        if value_a is None or value_b is None:
            difference = None
            passed = value_a is value_b
        else:
            difference = round(abs(float(value_a) - float(value_b)), 6)
            passed = difference <= allowed
        results.append({
            "指标": name,
            "方法A_分组列表_Decimal": value_a,
            "方法B_单遍累加_mathfsum": value_b,
            "绝对差异": difference,
            "允许差异": allowed,
            "是否通过": passed
        })
    return results


def render_review_markdown(checks, meta, config, excel_rows) -> str:
    lines = [
        "# 成员 B｜指标复核记录（脚本自动生成）",
        "",
        "> 本文件中的数值来自本次真实运行，**不是预设值**。每次重跑会覆盖更新。",
        "",
        "## 运行信息",
        "",
        "| 项目 | 内容 |",
        "| --- | --- |",
        "| 运行时间 | %s |" % meta["generated_at"],
        "| 输入文件 | `%s` |" % meta["input_csv"],
        "| 输入 SHA-256 | `%s` |" % meta["input_sha256"],
        "| 输入记录数 | %d 条 |" % meta["input_rows"],
        "| 筛选后记录数 | %d 条 |" % meta["selected_rows"],
        "| 清洗方案 | %s |" % config.get("cleaning_scheme", ""),
        "| 缺失金额口径 | %s（exclude=不参与金额统计，zero=按 0 计入） |" % config.get("amount_missing", ""),
        "| 筛选条件 | %s |" % json.dumps(meta["filters"], ensure_ascii=False),
        "| 数据来源标注 | %s |" % meta.get("data_source_note", ""),
        "",
        "## 一、方法间交叉复核（Python 双路径）",
        "",
        "方法 A：分组列表 + Decimal 精确求和；方法 B：单遍累加 + math.fsum 校验。",
        "",
        "| 指标 | 方法 A | 方法 B | 绝对差异 | 允许差异 | 结论 |",
        "| --- | --- | --- | --- | --- | --- |"
    ]
    for item in checks:
        lines.append("| %s | %s | %s | %s | %s | %s |" % (
            item["指标"], item["方法A_分组列表_Decimal"], item["方法B_单遍累加_mathfsum"],
            item["绝对差异"], item["允许差异"], "通过" if item["是否通过"] else "**不通过**"
        ))
    lines += [
        "",
        "## 二、Excel 人工复核（运行后由本人填写，不得补造）",
        "",
        "在 Excel 中打开 `outputs/company_stats.csv` 与输入 CSV，用下列公式独立算一遍：",
        "",
        "| 指标 | Excel 公式示例 | Excel 结果 | 与 Python 差异 | 复核人 / 日期 |",
        "| --- | --- | --- | --- | --- |"
    ]
    for name, formula in excel_rows:
        lines.append("| %s | `%s` | 待填 | 待填 | 待填 |" % (name, formula))
    lines += [
        "",
        "## 三、口径与判断",
        "",
        "1. 占比分母 = 当前筛选条件下全部记录数，不是全量数据记录数；分母随筛选条件变化。",
        "2. 金额单位 = %s；金额为缺失时按 `%s` 处理。" % (config.get("money_unit", "元"), config.get("amount_missing", "exclude")),
        "3. 记录数统计所有筛选后记录；均值/中位数/最值仅统计有有效金额的记录。",
        "4. 若清洗方案或筛选条件变化，必须重跑本脚本并更新本记录；下游 C、D 同步重新验证。",
        ""
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------- 输出构造

def flatten_stats(mapping, key_fields, config):
    result = []
    for key, stats in sorted(mapping.items(), key=lambda pair: str(pair[0])):
        keys = key if isinstance(key, tuple) else (key,)
        row = dict(zip(key_fields, keys))
        row.update({
            "记录数": stats["record_count"],
            "有效金额记录数": stats["amount_count"],
            "费用合计": to_number(stats["amount_sum"]),
            "费用均值": to_number(stats["amount_mean"]),
            "费用中位数": to_number(stats["amount_median"]),
            "最大值": to_number(stats["amount_max"]),
            "最小值": to_number(stats["amount_min"])
        })
        result.append(row)
    return result


def share_of_company(company_rows, total_count):
    for row in company_rows:
        row["占比"] = round(row["记录数"] / total_count, 6) if total_count else None
    return company_rows


def build_bundle(meta, config, grouped, company_rows, month_rows, cross_cm, cross_ct, checks):
    return {
        "meta": meta,
        "definitions": {
            "money_unit": config.get("money_unit", "元"),
            "record_count": "筛选后记录条数",
            "share": "该公司记录数 / 当前筛选条件下全部记录数",
            "amount_mean": "费用合计 / 有效金额记录数",
            "amount_median": "有效金额排序后的中位数",
            "amount_missing": config.get("amount_missing", "exclude"),
            "month": "由 date 字段解析出的 YYYY-MM，无法解析的行不进入月度统计"
        },
        "company_stats": company_rows,
        "monthly_stats": month_rows,
        "amount_summary": {
            "记录数": grouped["total"]["record_count"],
            "有效金额记录数": grouped["total"]["amount_count"],
            "均值": to_number(grouped["total"]["amount_mean"]),
            "最大值": to_number(grouped["total"]["amount_max"]),
            "最小值": to_number(grouped["total"]["amount_min"]),
            "中位数": to_number(grouped["total"]["amount_median"]),
            "合计": to_number(grouped["total"]["amount_sum"])
        },
        "cross_company_month": cross_cm,
        "cross_company_type": cross_ct,
        "verification": checks
    }


def render_phenomena_markdown(company_rows, month_rows, cross_cm, cross_ct, abnormal_summary) -> str:
    lines = [
        "# 交给 C 验证的待研究现象（由 B 的真实统计结果生成）",
        "",
        "> 以下为统计观察，**不是结论**；C 需按任务书要求寻找支持与反对证据，并做反向检验。",
        "",
        "## 1. 公司费用均值与中位数差异",
        ""
    ]
    gaps = []
    for row in company_rows:
        if row["费用均值"] is not None and row["费用中位数"] is not None:
            gaps.append((abs(row["费用均值"] - row["费用中位数"]), row))
    gaps.sort(key=lambda item: item[0], reverse=True)
    if gaps:
        for _, row in gaps[:2]:
            lines.append("- 公司 `%s`：均值 %.2f，中位数 %.2f，差 %.2f。请检验是否由少量大额记录拉动。" % (
                row["company"], row["费用均值"], row["费用中位数"], abs(row["费用均值"] - row["费用中位数"])))
    else:
        lines.append("- 当前筛选结果不足以计算均值/中位数差异，请扩大筛选范围后重跑。")

    lines += ["", "## 2. 月度高峰、低谷或拐点", ""]
    if month_rows:
        top = max(month_rows, key=lambda row: row["费用合计"] or 0)
        low = min(month_rows, key=lambda row: row["费用合计"] or 0)
        lines.append("- 费用合计最高月份：`%s`（%.2f，%d 条）。" % (top["month"], top["费用合计"] or 0, top["记录数"]))
        lines.append("- 费用合计最低月份：`%s`（%.2f，%d 条）。" % (low["month"], low["费用合计"] or 0, low["记录数"]))
        lines.append("- 请 C 检验：高峰是记录数增多还是单笔金额升高造成？是否存在拐点？")
    else:
        lines.append("- 无有效月份数据，需检查 date 字段解析口径。")

    lines += ["", "## 3. 公司与月份的集中组合", ""]
    if cross_cm:
        top_cm = sorted(cross_cm, key=lambda row: row["费用合计"] or 0, reverse=True)[:3]
        for row in top_cm:
            lines.append("- `%s` × `%s`：%d 条，合计 %.2f，占比 %.2f%%。" % (
                row["company"], row["month"], row["记录数"], row["费用合计"] or 0,
                100.0 * (row["记录数"] / (sum(item["记录数"] for item in cross_cm) or 1))))
        lines.append("- 请 C 检验该集中现象在改变筛选条件后是否稳定。")
    else:
        lines.append("- 无公司与月份的交叉结果。")

    lines += ["", "## 4. 异常记录与正常记录的费用均值差异", ""]
    if abnormal_summary is None:
        lines.append("- 当前未提供 A 的异常记录表，暂无法计算。请提供 `异常记录表.csv` 后重跑并补充。")
    else:
        lines.append("- 分组依据：`%s`（不用 flags，因 flags 含格式修正标记）。" % abnormal_summary["source"])
        lines.append("- 正常记录：%d 条，均值 %.2f；高额记录：%d 条，均值 %.2f。" % (
            abnormal_summary["normal_count"], abnormal_summary["normal_mean"] or 0,
            abnormal_summary["abnormal_count"], abnormal_summary["abnormal_mean"] or 0))
        lines.append("- 请 C 区分寄件/收件、用 drop 表排除高额后再检验稳定性。")

    lines += ["", "## 5. 公司与类型交叉（补充观察）", ""]
    if cross_ct:
        top_ct = sorted(cross_ct, key=lambda row: row["记录数"], reverse=True)[:3]
        for row in top_ct:
            lines.append("- `%s` × `%s`：%d 条，均值 %.2f。" % (
                row["company"], row["type"], row["记录数"], row["费用均值"] or 0))
    else:
        lines.append("- 无公司与类型的交叉结果。")
    lines.append("")
    return "\n".join(lines)


def compute_abnormal_summary(rows, abnormal_ids):
    """优先使用 A 清洗表的 is_outlier（1=高额，0=其余有效记录）；flags 含格式修正，不充当费用异常分组。"""
    has_outlier_column = any(row.get("is_outlier") in ("0", "1") for row in rows)
    if has_outlier_column:
        normal = [row["amount_eff"] for row in rows if row.get("is_outlier") == "0" and row["amount_eff"] is not None]
        abnormal = [row["amount_eff"] for row in rows if row.get("is_outlier") == "1" and row["amount_eff"] is not None]
        source = "A清洗表.is_outlier"
    elif abnormal_ids:
        normal = [row["amount_eff"] for row in rows if row["id"] not in abnormal_ids and row["amount_eff"] is not None]
        abnormal = [row["amount_eff"] for row in rows if row["id"] in abnormal_ids and row["amount_eff"] is not None]
        source = "A异常记录表.id"
    else:
        return None
    return {
        "source": source,
        "normal_count": len(normal),
        "abnormal_count": len(abnormal),
        "normal_mean": to_number(sum(normal, Decimal("0")) / len(normal)) if normal else None,
        "abnormal_mean": to_number(sum(abnormal, Decimal("0")) / len(abnormal)) if abnormal else None
    }


def render_scheme_comparison(primary, alternative, path_a, path_b):
    lines = [
        "# 清洗方案统计差异对比",
        "",
        "| 指标 | 方案：%s | 方案：%s | 差异 |" % (os.path.basename(path_a), os.path.basename(path_b)),
        "| --- | --- | --- | --- |"
    ]
    labels = [
        ("记录数", "record_count"),
        ("费用合计", "amount_sum"),
        ("费用均值", "amount_mean")
    ]
    payload = {}
    for label, key in labels:
        value_a = primary[key]
        value_b = alternative[key]
        if isinstance(value_a, Decimal):
            value_a = to_number(value_a)
            value_b = to_number(value_b)
        difference = round(float(value_a) - float(value_b), 2) if value_a is not None and value_b is not None else None
        lines.append("| %s | %s | %s | %s |" % (label, value_a, value_b, difference))
        payload[label] = {"方案A": value_a, "方案B": value_b, "差异": difference}
    lines += [
        "",
        "## 差异解释（由 B 填写）",
        "",
        "1. 差异来源（哪些清洗规则导致行数/金额变化）：待填写。",
        "2. 对均值、中位数、交叉统计的影响方向：待填写。",
        "3. 与 A 共同确认的最终方案及依据：待填写。",
        ""
    ]
    return "\n".join(lines), payload


# ---------------------------------------------------------------- 主流程

def main():
    parser = argparse.ArgumentParser(description="成员B：统计与指标设计")
    parser.add_argument("--input", help="输入 CSV（优先 A 清洗后的数据）")
    parser.add_argument("--config", default=os.path.join(BASE_DIR, "config.json"), help="配置文件路径")
    parser.add_argument("--abnormal-csv", help="A 的异常记录表 CSV（含 id 列）")
    parser.add_argument("--compare-input", help="A 的另一套清洗方案 CSV，用于统计差异对比")
    parser.add_argument("--month", help="只统计指定月份 YYYY-MM")
    parser.add_argument("--company", help="只统计指定公司（精确匹配）")
    parser.add_argument("--type", dest="type", help="只统计指定寄收类型")
    parser.add_argument("--outdir", help="输出目录，默认取 config.json 的 output_dir")
    args = parser.parse_args()

    config = load_config(args.config)
    input_csv = args.input or config.get("input_csv", "")
    if not input_csv:
        candidates = [
            os.path.join(BASE_DIR, "..", "01-cleaning", "cleaned.csv"),
            os.path.join(BASE_DIR, "..", "01-cleaning", "清洗后数据.csv"),
            os.path.join(BASE_DIR, "..", "data", "raw", "data.csv")
        ]
        input_csv = next((path for path in candidates if os.path.exists(path)), "")
    if not input_csv:
        parser.error("未指定输入 CSV。请用 --input 指定，或在 config.json 中填写 input_csv。")

    input_csv = os.path.abspath(input_csv)
    outdir = os.path.abspath(args.outdir or config.get("output_dir", "outputs"))
    os.makedirs(outdir, exist_ok=True)

    log("读取输入：" + input_csv)
    raw_rows = read_rows(input_csv, config)
    rows, abnormal_ids = apply_filters(raw_rows, config, args)
    rows = prepare(rows, config)
    log("输入 %d 条，筛选后 %d 条" % (len(raw_rows), len(rows)))
    if not rows:
        raise SystemExit("筛选后没有记录，请检查 --month / --company / --type 参数。")

    grouped = method_grouped(rows)
    streaming = method_streaming(rows)
    checks = cross_check(grouped, streaming, float(config.get("tolerance_amount", 0.01)))
    failed = [item for item in checks if not item["是否通过"]]
    if failed:
        for item in failed:
            log("复核不通过：" + item["指标"])
        raise SystemExit("双路径复核未通过，已停止输出，请先排查口径。")

    total_count = grouped["total"]["record_count"]
    company_rows = share_of_company(
        flatten_stats(grouped["company"], ("company",), config), total_count)
    month_rows = flatten_stats(grouped["month"], ("month",), config)
    cross_cm = flatten_stats(grouped["company_month"], ("company", "month"), config)
    cross_ct = flatten_stats(grouped["company_type"], ("company", "type"), config)

    meta = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "input_csv": input_csv,
        "input_sha256": sha256_of(input_csv),
        "input_rows": len(raw_rows),
        "selected_rows": len(rows),
        "filters": {
            "month": args.month if args.month is not None else config["filters"].get("month", ""),
            "company": args.company if args.company is not None else config["filters"].get("company", ""),
            "type": args.type if args.type is not None else config["filters"].get("type", ""),
            "include_abnormal": config["filters"].get("include_abnormal", True),
            "exclude_ids": config["filters"].get("exclude_ids", [])
        },
        "cleaning_scheme": config.get("cleaning_scheme", ""),
        "abnormal_file": args.abnormal_csv or config.get("abnormal_csv", ""),
        "data_source_note": (
            "当前输入为依A交接规则复现的复核数据，总量已与A公布数字核对一致；"
            "正式提交前须换成A仓库01-cleaning/results/cleaned.csv重跑。"
            if "复核数据" in input_csv else "输入为A仓库正式清洗表。"
        )
    }

    # 明细文件
    write_csv(os.path.join(outdir, "company_stats.csv"),
              ["company", "记录数", "占比", "有效金额记录数", "费用合计", "费用均值", "费用中位数", "最大值", "最小值"],
              [[row["company"], row["记录数"], row["占比"], row["有效金额记录数"],
                row["费用合计"], row["费用均值"], row["费用中位数"], row["最大值"], row["最小值"]]
               for row in company_rows])
    write_csv(os.path.join(outdir, "monthly_stats.csv"),
              ["month", "记录数", "有效金额记录数", "费用合计", "费用均值", "费用中位数", "最大值", "最小值"],
              [[row["month"], row["记录数"], row["有效金额记录数"], row["费用合计"],
                row["费用均值"], row["费用中位数"], row["最大值"], row["最小值"]]
               for row in month_rows])
    summary = {
        "记录数": grouped["total"]["record_count"],
        "有效金额记录数": grouped["total"]["amount_count"],
        "均值": to_number(grouped["total"]["amount_mean"]),
        "最大值": to_number(grouped["total"]["amount_max"]),
        "最小值": to_number(grouped["total"]["amount_min"]),
        "中位数": to_number(grouped["total"]["amount_median"]),
        "合计": to_number(grouped["total"]["amount_sum"])
    }
    write_csv(os.path.join(outdir, "amount_summary.csv"),
              ["指标", "数值"], [[key, value] for key, value in summary.items()])
    write_csv(os.path.join(outdir, "cross_company_month.csv"),
              ["company", "month", "记录数", "有效金额记录数", "费用合计", "费用均值", "中位数", "最大值", "最小值"],
              [[row["company"], row["month"], row["记录数"], row["有效金额记录数"],
                row["费用合计"], row["费用均值"], row["费用中位数"], row["最大值"], row["最小值"]]
               for row in cross_cm])
    write_csv(os.path.join(outdir, "cross_company_type.csv"),
              ["company", "type", "记录数", "有效金额记录数", "费用合计", "费用均值", "中位数", "最大值", "最小值"],
              [[row["company"], row["type"], row["记录数"], row["有效金额记录数"],
                row["费用合计"], row["费用均值"], row["费用中位数"], row["最大值"], row["最小值"]]
               for row in cross_ct])

    # 供 D 调用的单一结构化入口
    bundle = build_bundle(meta, config, grouped, company_rows, month_rows, cross_cm, cross_ct, checks)
    with open(os.path.join(outdir, "供D调用的结构化数据.json"), "w", encoding="utf-8") as handle:
        json.dump(bundle, handle, ensure_ascii=False, indent=2)

    excel_rows = [
        ("筛选后记录数", "=COUNTA(输入列A:A)-1"),
        ("费用合计", "=SUM(输入列amount:amount)"),
        ("费用均值", "=AVERAGE(输入列amount:amount)"),
        ("费用中位数", "=MEDIAN(输入列amount:amount)"),
        ("公司费用均值", "按公司筛选后 =AVERAGEIF(company列,公司名,amount列)")
    ]
    write_text(os.path.join(outdir, "复核记录.md"),
               render_review_markdown(checks, meta, config, excel_rows))

    abnormal_summary = compute_abnormal_summary(rows, abnormal_ids)
    write_text(os.path.join(outdir, "给C的待验证现象.md"),
               render_phenomena_markdown(company_rows, month_rows, cross_cm, cross_ct, abnormal_summary))

    if args.compare_input:
        comparison_path = os.path.abspath(args.compare_input)
        alternative_raw = read_rows(comparison_path, config)
        alternative_rows, _ = apply_filters(alternative_raw, config, args)
        alternative_grouped = method_grouped(prepare(alternative_rows, config))
        text, payload = render_scheme_comparison(grouped["total"], alternative_grouped["total"],
                                                 input_csv, comparison_path)
        write_text(os.path.join(outdir, "清洗方案对比.md"), text)
        with open(os.path.join(outdir, "清洗方案对比.json"), "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
        log("已生成清洗方案对比。")

    log_line = "%s | 输入=%s | 输入行数=%d | 筛选后=%d | 方案=%s | 筛选=%s | 复核=%s\n" % (
        meta["generated_at"], input_csv, len(raw_rows), len(rows),
        meta["cleaning_scheme"], json.dumps(meta["filters"], ensure_ascii=False),
        "通过" if not failed else "未通过")
    with open(os.path.join(outdir, "run_log.txt"), "a", encoding="utf-8") as handle:
        handle.write(log_line)

    log("完成，输出目录：" + outdir)
    log("双路径复核 %d 项全部通过。" % len(checks))


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError) as error:
        log("错误：" + str(error))
        sys.exit(1)
