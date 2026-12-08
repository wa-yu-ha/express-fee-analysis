# -*- coding: utf-8 -*-
"""为“稳定性检验”生成对照图：左图剔除封顶值前后公司均值排序，右图京东与申通逐月均值差。"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd, numpy as np, os, io, sys
from matplotlib import font_manager
import _paths  # 统一路径：仓库相对路径

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
BASE = str(_paths.VDIR)
OUT = os.path.join(BASE, 'output'); FIG = os.path.join(OUT, 'figs')

for f in ['Microsoft YaHei', 'SimHei', 'DengXian']:
    if any(f in x.name for x in font_manager.fontManager.ttflist):
        plt.rcParams['font.sans-serif'] = [f]
        break
plt.rcParams['axes.unicode_minus'] = False

df = pd.read_csv(os.path.join(OUT, '快递费用_清洗后.csv'), encoding='utf-8-sig')
df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
df['date'] = pd.to_datetime(df['date'], errors='coerce')
d = df[df['company'] != '未知公司']

fig, ax = plt.subplots(1, 2, figsize=(11.2, 4.0), gridspec_kw={'width_ratios': [1, 1.15]})

# (a) 剔除 350 元封顶值前后均值
all_m = d.groupby('company')['amount'].mean().sort_values(ascending=False)
cl_m = d[d['amount'] < 200].groupby('company')['amount'].mean().reindex(all_m.index)
x = np.arange(len(all_m)); w = 0.38
ax[0].bar(x - w/2, all_m.values, w, label='全部记录', color='#7f9fc4', edgecolor='white')
ax[0].bar(x + w/2, cl_m.values, w, label='剔除 350 元封顶值', color='#c8d9e8', edgecolor='white')
for i, v in enumerate(all_m.values):
    ax[0].text(i - w/2, v + .12, f'{v:.2f}', ha='center', va='bottom', fontsize=7.5)
for i, v in enumerate(cl_m.values):
    ax[0].text(i + w/2, v + .12, f'{v:.2f}', ha='center', va='bottom', fontsize=7.5)
ax[0].set_xticks(x); ax[0].set_xticklabels([c.replace('速运','').replace('快递','').replace('速递','') for c in all_m.index], fontsize=9)
ax[0].set_ylim(19.5, 26.2)
ax[0].set_ylabel('平均单票费用 / 元', fontsize=9)
ax[0].set_title('(a) 剔除封顶值前后各公司均值', fontsize=10)
ax[0].legend(fontsize=8, frameon=False, loc='upper right')
ax[0].grid(axis='y', ls=':', alpha=.5)
for s in ('top', 'right'):
    ax[0].spines[s].set_visible(False)

# (b) 京东 - 申通 逐月均值差
a, b = '京东物流', '申通快递'
mm = d[d['company'].isin([a, b]) & d['date'].notna()]
piv = mm.groupby(['yearmonth', 'company'])['amount'].mean().unstack().dropna()
diff = (piv[a] - piv[b])
ax[1].axhline(0, color='#888', lw=.9)
colors = ['#c0504d' if v > 0 else '#4f81bd' for v in diff.values]
ax[1].bar(range(len(diff)), diff.values, color=colors, width=.62)
ax[1].axhline(diff.mean(), color='#e8a33d', ls='--', lw=1.1, label=f'平均差 {diff.mean():.2f} 元')
ax[1].set_xticks(range(len(diff)))
ax[1].set_xticklabels([i[2:] for i in diff.index], fontsize=7.5, rotation=60)
ax[1].set_ylabel('京东 − 申通 月均费用 / 元', fontsize=9)
ax[1].set_title('(b) 京东与申通逐月均值差（2025-01—2026-11）', fontsize=10)
ax[1].legend(fontsize=8, frameon=False, loc='upper left')
ax[1].grid(axis='y', ls=':', alpha=.5)
for s in ('top', 'right'):
    ax[1].spines[s].set_visible(False)

plt.tight_layout()
plt.savefig(os.path.join(FIG, 'fig7_stability.png'), dpi=300, bbox_inches='tight')
print('saved', len(diff), 'months; pos=', int((diff > 0).sum()))
