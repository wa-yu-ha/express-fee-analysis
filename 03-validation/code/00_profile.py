# -*- coding: utf-8 -*-
"""原始数据质量画像：逐字段盘点六类问题，仅用于制定清洗规则，不改动原文件。"""
import pandas as pd, numpy as np, re, json, sys, io
import _paths  # 统一路径：仓库相对路径
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

SRC = str(_paths.check_raw())
df = pd.read_csv(SRC, encoding='utf-8-sig', dtype=str, keep_default_na=False)

print("行数:", len(df), "列名:", list(df.columns))
print("\n=== 空/空白统计 ===")
for c in df.columns:
    s = df[c].astype(str)
    print(f"{c}: 空串={ (s=='') .sum()}, 纯空白={ (s.str.strip()=='') .sum() }, 常见缺失标记={ s.isin(['NaN','nan','None','NULL','null','-','—','无数据']) .sum() }")

print("\n=== date 字段形态 ===")
d = df['date'].astype(str)
pat = d.str.replace(r'\d', '9', regex=True)
print(pat.value_counts().head(20).to_string())
print("样例异常:", d[~d.str.match(r'^\d{4}-\d{2}-\d{2}$')].head(25).tolist())

print("\n=== amount 字段形态 ===")
a = df['amount'].astype(str)
num = pd.to_numeric(a, errors='coerce')
print("可直接转数值:", num.notna().sum(), "不可转:", num.isna().sum())
print("不可转样例:", a[num.isna()].head(25).tolist())
print("含单位/符号样例:", a[a.str.contains(r'[^\d.]', regex=True)].head(20).tolist())

print("\n=== company 取值 ===")
print(df['company'].value_counts().to_string())
print("\n=== type 取值 ===")
print(df['type'].value_counts().to_string())
print("\n=== remark 取值(前15) ===")
print(df['remark'].value_counts().head(15).to_string())

print("\n=== id 重复 ===")
print("id重复条数:", df['id'].duplicated().sum())
print("整行完全重复(除id):", df.drop(columns=['id']).duplicated().sum())
print("整行完全重复(含id):", df.duplicated().sum())

print("\n=== amount 数值分布(可转部分) ===")
print(num.describe().to_string())
print("负值/零:", (num <= 0).sum(), " >200:", (num > 200).sum())
print(">200 样例:", df.loc[num > 200, ['id','date','company','amount','type']].head(10).to_string())

print("\n=== 不可见字符检查 ===")
for c in ['company','type','remark']:
    bad = df[c][df[c].str.contains('\u3000|\u00a0|\t')]
    print(c, "含全角/不换行空格:", len(bad), bad.head(5).tolist())