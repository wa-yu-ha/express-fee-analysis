# -*- coding: utf-8 -*-
"""补充核查：日期是否越界、金额异常取值分布、id 重复的具体情形。"""
import pandas as pd, numpy as np, re, sys, io
import _paths  # 统一路径：仓库相对路径
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
SRC = str(_paths.check_raw())
df = pd.read_csv(SRC, encoding='utf-8-sig', dtype=str, keep_default_na=False)

d = df['date'].astype(str).str.strip()
d2 = d.str.replace('/', '-', regex=False)
p = pd.to_datetime(d2, format='%Y-%m-%d', errors='coerce')
print("日期可解析:", p.notna().sum(), "不可解析(非空但失败):", ((d != '') & p.isna()).sum())
print("不可解析样例:", d[(d != '') & p.isna()].head(10).tolist())
print("日期范围:", p.min(), "~", p.max())
print("年月分布:")
print(p.dt.to_period('M').value_counts().sort_index().to_string())

a = df['amount'].astype(str)
print("\n金额异常样式统计:")
print("  含'（约）':", a.str.contains('（约）').sum())
print("  含'元':", a.str.contains('元').sum())
print("  逗号千分位样式(如29.8,00):", a.str.contains(r'^\d+\.\d,\d+$').sum())
print("  '未知':", (a.str.strip() == '未知').sum())
print("  前后空格:", (a != a.str.strip()).sum())
num = pd.to_numeric(a.str.strip(), errors='coerce')
print("  负值 -35.0:", (num == -35).sum(), " 其他负值:", ((num < 0) & (num != -35)).sum())
print("  350 哨兵值:", (num == 350).sum(), " 200<值≠350:", ((num > 200) & (num != 350)).sum())
print("  0 值:", (num == 0).sum())
print("  其余>200:", sorted(num[(num > 200) & (num != 350)].unique().tolist()))

print("\nid 重复情形:")
dup = df[df['id'].duplicated(keep=False)]
g = dup.groupby('id').size()
print("  重复id个数:", len(g), "涉及行数:", len(dup))
print("  每组行数分布:", g.value_counts().to_dict())
print("  完全相同的重复组数:", dup[dup.duplicated(keep=False)].drop(columns=['id']).duplicated().sum())
# 内容不同的重复 id
sub = df.drop(columns=['id']).duplicated(keep=False)
print("  内容完全相同(除id)行数:", sub.sum())
print("\ncompany 空行的 amount/type 情况:")
print(df[df['company'].str.strip() == ''].head(5).to_string())