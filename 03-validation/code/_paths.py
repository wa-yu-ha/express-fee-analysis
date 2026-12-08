# -*- coding: utf-8 -*-
"""统一路径解析：所有脚本一律使用仓库相对路径，不写死本机绝对路径。

用法：
    python code/01_clean.py                  # 默认读 <仓库根>/data/raw/10_快递费用统计系统.csv
    python code/01_clean.py --raw 路径.csv    # 指定其他原始数据
"""
import os
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parent          # 03-validation/code
VDIR = CODE.parent                              # 03-validation
ROOT = VDIR.parent                              # 仓库根目录
OUT = VDIR / "output"
FIG = OUT / "figs"
REPORT = VDIR / "report"
TEMPLATES = REPORT / "templates"


def _arg(name):
    if name in sys.argv:
        i = sys.argv.index(name)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return None


RAW = Path(_arg("--raw") or os.environ.get("RAW_CSV") or ROOT / "data" / "raw" / "10_快递费用统计系统.csv")
TEMPLATE = Path(_arg("--template") or os.environ.get("REPORT_TEMPLATE") or TEMPLATES / "报告书模板.docx")


def check_raw():
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    if not RAW.exists():
        raise SystemExit(
            "找不到原始数据：%s\n"
            "把课程发放的《10_快递费用统计系统.csv》放到仓库 data/raw/ 目录，"
            "或用 --raw <路径> / 环境变量 RAW_CSV 指定。" % RAW)
    return RAW


def check_out():
    if not OUT.exists():
        raise SystemExit("缺少 %s，请先运行 code/01_clean.py" % OUT)
    return OUT


def check_template():
    if not TEMPLATE.exists():
        raise SystemExit(
            "找不到报告模板：%s\n"
            "模板来自课程发放的《期末综合大作业报告书模板.doc》，已随仓库提供 docx 副本；"
            "如用手上的其他模板，用 --template <路径> 指定。" % TEMPLATE)
    return TEMPLATE