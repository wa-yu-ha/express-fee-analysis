"""快递费用审计。Python 3.9+，从仓库根目录运行。"""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

FIELDS = "id date company amount type remark".split()
COMPANIES = set("顺丰速运 中通快递 圆通速递 京东物流 韵达快递 邮政EMS 申通快递".split())
CATEGORIES = ["缺失", "重复", "日期", "数值", "类别", "异常"]


def normalize(raw, threshold):
    row = {k: raw[k].strip() for k in FIELDS}
    issues, reasons, rejected = {}, [], []
    missing = [k for k in FIELDS if not row[k]]
    if missing:
        issues["缺失"] = "空字段 " + "/".join(missing)
        rejected.extend(k + "缺失" for k in missing if k != "remark")
    if row["date"]:
        try:
            if not re.fullmatch(r"\d{4}([- /])\d{1,2}\1\d{1,2}", row["date"]):
                raise ValueError
            year, month, day = map(int, re.split(r"[- /]", row["date"]))
            row["date"] = date(year, month, day).isoformat()
            if row["date"] != raw["date"]:
                issues["日期"] = "日历有效，统一为 ISO 日期"
        except ValueError:
            issues["日期"] = "日历日期无效"
            rejected.append("日期无法确定")
    for field, choices in (("company", COMPANIES), ("type", {"寄件", "收件"})):
        value = row[field]
        if field == "company" and value.removesuffix("状态") in choices:
            row[field] = value.removesuffix("状态")
        if value and row[field] not in choices:
            issues["类别"] = "未识别类别"
            rejected.append(field + "未识别")
        elif value and raw[field] != row[field]:
            issues["类别"] = "去首尾空白或已知后缀后命中类别字典"
    amount = None
    if row["amount"]:
        match = re.fullmatch(r"(-?\d+(?:\.\d+)?)(元|（约）)?", row["amount"])
        if match:
            amount = Decimal(match[1])
            row["amount"] = format(amount, "f")
        if amount is None or row["amount"] != raw["amount"]:
            issues["数值"] = "可识别数字，保留原精度并剥离标注" if match else "无法唯一解释原值"
        if amount is None:
            rejected.append("金额未知或标点含义不明")
        elif amount < 0:
            issues["异常"] = "负费用，缺少退款凭据"
            rejected.append("负费用")
        elif amount > threshold:
            issues["异常"] = "超过高额阈值"
    reasons.extend(issues.values())
    return row, amount, issues, reasons, rejected


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as out:
        writer = csv.DictWriter(out, fields)
        writer.writeheader()
        writer.writerows(rows)


def run(source, out, threshold, policy):
    targets = ["cleaned.csv", "exceptions.csv", "samples.csv", "log.json"]
    if source.resolve() in [(out / name).resolve() for name in targets]:
        raise ValueError("输入路径与输出文件冲突")
    with source.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError("表头应为 " + ",".join(FIELDS))
        raw = list(reader)
    parsed = [normalize(r, threshold) for r in raw]
    groups = defaultdict(list)
    for index, (row, *_) in enumerate(parsed):
        if row["id"]:
            groups[row["id"]].append(index)
    conflicts = set()
    for key, indexes in groups.items():
        if len({tuple(parsed[i][0].values()) for i in indexes}) > 1:
            conflicts.add(key)
    cleaned, exceptions, samples = [], [], []
    counts, overlap, reasons_count = Counter(), Counter(), Counter()
    totals = {p: [] for p in ("keep", "drop")}
    for i, (row, amount, issues, notes, rejects) in enumerate(parsed):
        key = row["id"]
        if len(groups[key]) > 1:
            reason = "同编号字段冲突，整组隔离" if key in conflicts else "同编号规范化后一致，保留第一次"
            issues["重复"] = reason
            notes.append(reason)
            if key in conflicts or i != groups[key][0]:
                rejects.append(reason)
        high = amount is not None and amount > threshold
        if not rejects:
            totals["keep"].append(amount)
            if not high:
                totals["drop"].append(amount)
        if policy == "drop" and high:
            rejects.append("对照方案排除高额")
        flags = "|".join(k for k in CATEGORIES if k in issues)
        if not rejects:
            cleaned.append(dict(row, source_row=i+2, is_outlier=int(high), flags=flags))
        if issues:
            counts.update(issues.keys())
            overlap[flags] += 1
            entry = dict(raw[i], source_row=i+2, flags=flags,
                         action="隔离" if rejects else "保留",
                         reason="；".join(notes + rejects))
            exceptions.append(entry)
            for kind in issues:
                if counts[kind] <= 5:
                    samples.append(dict(entry, category=kind, basis=issues[kind]))
        reasons_count.update(set(rejects))
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out/"cleaned.csv", FIELDS + ["source_row","is_outlier","flags"], cleaned)
    audit_fields = FIELDS + ["source_row","flags","action","reason"]
    write_csv(out/"exceptions.csv", audit_fields, exceptions)
    write_csv(out/"samples.csv", audit_fields + ["category","basis"], samples)
    comparison = {}
    for name, values in totals.items():
        total = sum(values, Decimal(0))
        comparison[name] = dict(rows=len(values), total=str(total),
                                mean=str(round(total / len(values), 4)) if values else None)
    dates = [r["date"] for r in cleaned]
    valid_dates = [row["date"] for row, _, _, _, rejects in parsed
                   if row["date"] and "日期无法确定" not in rejects]
    log = dict(input_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
               raw_rows=len(raw), output_rows=len(cleaned), raw_unique_ids=len(groups) - int("" in groups),
               exact_duplicate_excess=len(raw)-len({tuple(r.values()) for r in raw}),
               conflict_ids=sorted(conflicts), threshold=str(threshold), policy=policy,
               counts={k: counts[k] for k in CATEGORIES}, combinations=dict(overlap),
               affected=len(exceptions), rejected_reasons=dict(reasons_count),
               comparison=comparison, date_ranges=[[min(v), max(v)] if v else [] for v in (valid_dates, dates)],
               distinct_before_after={k:[len({r[k] for r in raw}),len({r[k] for r in cleaned})] for k in FIELDS})
    (out/"log.json").write_text(json.dumps(log, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/raw/10_快递费用统计系统.csv"))
    parser.add_argument("--out", type=Path, default=Path("01-cleaning/results"))
    parser.add_argument("--threshold", type=Decimal, default=Decimal("100"))
    parser.add_argument("--policy", choices=["keep","drop"], default="keep")
    args = parser.parse_args()
    if not args.threshold.is_finite() or args.threshold <= 0:
        parser.error("阈值必须为有限正数")
    run(args.input, args.out, args.threshold, args.policy)
