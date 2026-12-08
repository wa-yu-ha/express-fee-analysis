# -*- coding: utf-8 -*-
"""生成 Word 报告用静态图（与 HTML 同源同口径）。"""
import json, io, sys, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager, rcParams
import _paths  # 统一路径：仓库相对路径

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
BASE = str(_paths.VDIR)
OUT = os.path.join(BASE, "output")
FIG = os.path.join(OUT, "figs")
os.makedirs(FIG, exist_ok=True)
R = json.load(open(os.path.join(OUT, 'analysis.json'), encoding='utf-8'))

for f in ['C:/Windows/Fonts/msyh.ttc', 'C:/Windows/Fonts/simhei.ttf', 'C:/Windows/Fonts/simsun.ttc']:
    if os.path.exists(f):
        font_manager.fontManager.addfont(f)
rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
rcParams['axes.unicode_minus'] = False
rcParams['figure.dpi'] = 200
rcParams['savefig.dpi'] = 200

C1, C2, C3 = '#1f5fbf', '#e07b39', '#2f9e8f'
plt.rcParams.update({'axes.edgecolor': '#b8c4d6', 'axes.labelcolor': '#33445c',
                     'xtick.color': '#4a5a70', 'ytick.color': '#4a5a70',
                     'axes.titlesize': 12.5, 'font.size': 9.5})

# 图1 各公司记录数与平均费用
fig, ax1 = plt.subplots(figsize=(6.6, 3.5))
names = [x['company'] for x in R['by_company']]
cnt = [x['count'] for x in R['by_company']]
avg = [x['mean'] for x in R['by_company']]
ax1.bar(names, cnt, color=C1, width=0.58, label='记录数（条）')
ax1.set_ylabel('记录数（条）')
ax1.set_xlabel('快递公司')
ax1.set_ylim(0, max(cnt) * 1.18)
for i, v in enumerate(cnt):
    ax1.text(i, v - max(cnt) * 0.055, f'{v}', ha='center', va='top', fontsize=8,
             color='white', fontweight='bold')
ax2 = ax1.twinx()
ax2.plot(names, avg, color=C2, marker='o', lw=1.8, ms=5, label='平均费用（元）')
ax2.set_ylabel('平均费用（元）')
ax2.set_ylim(18, 27)
ax1.tick_params(axis='x', rotation=18)
h1, l1 = ax1.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax1.legend(h1 + h2, l1 + l2, loc='upper right', fontsize=8.5, frameon=False)
ax1.grid(axis='y', ls=':', color='#dde5f0')
ax1.set_axisbelow(True)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'fig1_company.png'), bbox_inches='tight')
plt.close(fig)

# 图2 月度趋势
fig, ax1 = plt.subplots(figsize=(7.4, 3.6))
ms = [x['month'] for x in R['by_month']]
tot = [x['total'] for x in R['by_month']]
cnt = [x['count'] for x in R['by_month']]
ax1.bar(ms, tot, color=C1, width=0.6, label='费用合计（元）')
ax1.set_ylabel('费用合计（元）')
ax1.set_xlabel('月份')
avg_tot = sum(tot) / len(tot)
ax1.axhline(avg_tot, ls='--', lw=1.1, color=C2)
ax1.text(len(ms) - 0.5, avg_tot + 210, f'月均 {avg_tot:,.0f} 元', color=C2, fontsize=8,
         ha='right', bbox=dict(facecolor='white', edgecolor='none', alpha=.9, pad=1.2))
ax1.set_ylim(0, 8800)
ax2 = ax1.twinx()
ax2.plot(ms, cnt, color=C2, marker='o', ms=3.6, lw=1.6, label='记录数（条）')
ax2.set_ylabel('记录数（条）')
ax2.set_ylim(150, 340)
ax1.tick_params(axis='x', rotation=55, labelsize=8)
h1, l1 = ax1.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax1.legend(h1 + h2, l1 + l2, loc='upper left', fontsize=8.5, frameon=False)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'fig2_month.png'), bbox_inches='tight')
plt.close(fig)

# 图3 金额分布直方图
fig, ax = plt.subplots(figsize=(6.6, 3.2))
hs = R['histogram']
ax.bar([x['range'] for x in hs], [x['count'] for x in hs], color=C3, width=0.62)
ax.set_xlabel('金额区间（元）')
ax.set_ylabel('记录数（条）')
for i, x in enumerate(hs):
    if x['count'] > 0:
        ax.text(i, x['count'] + 18, str(x['count']), ha='center', fontsize=8, color='#33445c')
ax.set_ylim(0, 1350)
ax.tick_params(axis='x', rotation=28)
ax.grid(axis='y', ls=':', color='#dde5f0')
ax.set_axisbelow(True)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'fig3_hist.png'), bbox_inches='tight')
plt.close(fig)

# 图6 箱线图
fig, ax = plt.subplots(figsize=(6.8, 3.3))
bp = R['rule_group']['boxplot']
names = list(bp.keys())
stats = [[bp[n]['min'], bp[n]['q1'], bp[n]['median'], bp[n]['q3'], bp[n]['max']] for n in names]
ax.bxp([{'whislo': s[0], 'q1': s[1], 'med': s[2], 'q3': s[3], 'whishi': s[4], 'fliers': []}
        for s in stats], positions=range(len(names)), widths=0.5, showfliers=False,
       patch_artist=True,
       boxprops=dict(facecolor='#dfeafa', edgecolor=C1),
       medianprops=dict(color=C2, lw=1.6),
       whiskerprops=dict(color=C1), capprops=dict(color=C1))
ax.set_xticks(range(len(names)))
ax.set_xticklabels(names, rotation=18)
ax.set_xlabel('快递公司')
ax.set_ylabel('费用（元）')
ax.set_ylim(6, 38)
ax.grid(axis='y', ls=':', color='#dde5f0')
ax.set_axisbelow(True)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'fig6_box.png'), bbox_inches='tight')
plt.close(fig)

print(os.listdir(FIG))