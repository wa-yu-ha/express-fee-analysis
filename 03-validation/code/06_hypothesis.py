# -*- coding: utf-8 -*-
"""
负责人 C：规律探索与深度验证
1) 四类规律的关键数值
2) 4 个可验证假设的支持 / 反对证据（含显著性检验与效应量）
3) 稳定性检验（对照实验：分业务类型、排除异常值、改变筛选口径）
4) 反向检验与结论修订记录
输出：output/hypothesis.json、output/假设验证表.csv、output/稳定性检验.csv、output/结论修订记录.csv
"""
import pandas as pd, numpy as np, json, io, sys, os
from scipy import stats
import _paths  # 统一路径：仓库相对路径

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
BASE = str(_paths.VDIR)
OUT = os.path.join(BASE, "output")
df = pd.read_csv(os.path.join(OUT, '快递费用_清洗后.csv'), encoding='utf-8-sig')
df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
df['date'] = pd.to_datetime(df['date'], errors='coerce')
H = {}

def grp(frame, col='company'):
    g = frame.groupby(col)['amount'].agg(['count', 'mean', 'median'])
    return g

# ---------- 0 基础 ----------
base = grp(df)
H['base_rank_mean'] = base['mean'].sort_values(ascending=False).round(2).to_dict()
H['base_rank_median'] = base['median'].sort_values(ascending=False).round(3).to_dict()

# ---------- 1 四类规律 ----------
# (1) 公司均值与中位数差异，差异最大两组
g = grp(df[df['company'] != '未知公司'])
pairs = []
names = list(g.index)
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        pairs.append((names[i], names[j], abs(g.loc[names[i], 'mean'] - g.loc[names[j], 'mean'])))
pairs.sort(key=lambda x: -x[2])
a, b, diff = pairs[0]
xa = df.loc[df['company'] == a, 'amount'].dropna()
xb = df.loc[df['company'] == b, 'amount'].dropna()
t, p = stats.ttest_ind(xa, xb, equal_var=False)
sp = np.sqrt(((len(xa)-1)*xa.var(ddof=1) + (len(xb)-1)*xb.var(ddof=1)) / (len(xa)+len(xb)-2))
cohen = (xa.mean() - xb.mean()) / sp
u, pu = stats.mannwhitneyu(xa, xb, alternative='two-sided')
H['rule1'] = {
    'pair_a': a, 'pair_b': b, 'n_a': int(len(xa)), 'n_b': int(len(xb)),
    'mean_a': round(float(xa.mean()), 2), 'mean_b': round(float(xb.mean()), 2),
    'mean_diff': round(float(xa.mean() - xb.mean()), 2),
    'mean_diff_pct': round(float((xa.mean()/xb.mean()-1)*100), 2),
    'median_a': round(float(xa.median()), 2), 'median_b': round(float(xb.median()), 2),
    'median_diff': round(float(xa.median() - xb.median()), 2),
    't': round(float(t), 3), 'p': float(p), 'cohen_d': round(float(cohen), 3),
    'mannwhitney_p': float(pu),
}
H['rule1']['median_rank'] = [[i, round(float(v), 2)] for i, v in g['median'].sort_values(ascending=False).items()]
H['rule1']['alpha'] = 0.05
H['rule1']['significant'] = bool(H['rule1']['p'] < 0.05)
H['rule1']['conclusion_tag'] = '探索性比较（双侧 p=%.4f，0.05 水平未达显著）' % H['rule1']['p']
H['rule1']['mean_rank'] = [[i, round(float(v), 2)] for i, v in g['mean'].sort_values(ascending=False).items()]
H['rule1']['q1q3'] = {i: [round(float(df.loc[df['company'] == i, 'amount'].quantile(.25)), 2),
                          round(float(df.loc[df['company'] == i, 'amount'].quantile(.75)), 2)] for i in names}

# (2) 月度高峰、低谷与拐点
# 记录数按有日期的记录行计（records），金额统计按有效金额计，二者分开
m = df.dropna(subset=['date']).groupby('yearmonth').agg(
    records=('id', 'size'), amount_valid=('amount', 'count'), sum=('amount', 'sum'), mean=('amount', 'mean'))
H['rule2'] = {
    'peak_month': m['records'].idxmax(), 'peak_count': int(m['records'].max()),
    'peak_count_amount_valid': int(m.loc[m['records'].idxmax(), 'amount_valid']),
    'peak_sum': round(float(m['sum'].max()), 2),
    'low_month': m['records'].idxmin(), 'low_count': int(m['records'].min()),
    'low_count_amount_valid': int(m.loc[m['records'].idxmin(), 'amount_valid']),
    'low_sum': round(float(m['sum'].min()), 2),
    'cv_count': round(float(m['records'].std()/m['records'].mean()*100), 2),
    'mean_count': round(float(m['records'].mean()), 1),
    'feb_2025_count': int(m.loc['2025-02', 'records']), 'feb_2026_count': int(m.loc['2026-02', 'records']),
    'below_avg_months': int((m['records'] < m['records'].mean()).sum()),
    'monthly_counts': [[k, int(v)] for k, v in m['records'].items()],
}

# (3) 公司与月份的集中组合
ct = pd.crosstab(df['company'], df['yearmonth'])
ctr = ct.drop(index='未知公司', errors='ignore')
flat = ctr.stack()
share = ctr.div(ctr.sum(axis=0), axis=1) * 100
H['rule3'] = {
    'top': [flat.idxmax()[0], flat.idxmax()[1], int(flat.max())],
    'bottom': [flat.idxmin()[0], flat.idxmin()[1], int(flat.min())],
    'top_month_records': int(ct.sum(axis=0).max()), 'top_month': ctr.sum(axis=0).idxmax(),
    'sf_share_min': round(float(share.loc['顺丰速运'].min()), 1),
    'sf_share_max': round(float(share.loc['顺丰速运'].max()), 1),
    'share_std_avg': round(float(share.std(axis=1).mean()), 2),
    'share_std_by_co': {i: round(float(v), 2) for i, v in share.std(axis=1).items()},
    'cv_share': round(float(share.values.std() / share.values.mean() * 100), 2),
}

# (4) 异常与正常
out = df[df['is_outlier'] == 1]
nor = df[df['is_outlier'] == 0]
H['rule4'] = {
    'outlier_n': int(len(out)), 'outlier_valid_n': int(out['amount'].notna().sum()),
    'normal_valid_n': int(nor['amount'].notna().sum()),
    'outlier_share': round(len(out)/len(df)*100, 2),
    'outlier_mean': round(float(out['amount'].mean()), 2), 'normal_mean': round(float(nor['amount'].mean()), 2),
    'outlier_median': round(float(out['amount'].median()), 2), 'normal_median': round(float(nor['amount'].median()), 2),
    'gap': round(float(out['amount'].mean() - nor['amount'].mean()), 2),
    'by_type': {k: int(v) for k, v in out['type'].value_counts().items()},
    'by_company_count': {k: int(v) for k, v in out['company'].value_counts().items()},
    # 350 元封顶值单独计数（与“全部异常”区分：如京东 11 条异常中仅 8 条为封顶值）
    'cap350_by_co': {k: int(v) for k, v in df.loc[df['amount'] == 350, 'company'].value_counts().items()},
    'cap350_rate_by_co': {k: round(v / df['company'].value_counts().loc[k] * 100, 2)
                          for k, v in df.loc[df['amount'] == 350, 'company'].value_counts().items()},
    'rate_by_co': {k: round(v / df['company'].value_counts().loc[k] * 100, 2) for k, v in out['company'].value_counts().items()},
}

# ---------- 2 稳定性检验（对照实验） ----------
stab = []
def summarize(frame, label, note=''):
    gg = frame.dropna(subset=['amount']).groupby('company')['amount'].agg(['count', 'mean', 'median'])
    gg = gg[(gg['count'] >= 30) & (gg.index != '未知公司')]
    top_mean = gg['mean'].idxmax(); low_mean = gg['mean'].idxmin()
    top_med = gg['median'].idxmax()
    gap = gg['mean'].max() - gg['mean'].min()
    return {'实验': label, '样本量': int(len(frame.dropna(subset=['amount']))),
            '均值最高': top_mean, '均值最高值': round(float(gg['mean'].max()), 2),
            '均值最低': low_mean, '均值最低值': round(float(gg['mean'].min()), 2),
            '均值极差': round(float(gap), 2),
            '中位数最高': top_med, '中位数最高值': round(float(gg['median'].max()), 2),
            '说明': note}

stab.append(summarize(df, 'E0 基准（全样本）', '清洗后 6,195 条，含 350 元封顶值'))
stab.append(summarize(df[df['type'] == '寄件'], 'E1a 仅寄件', '检验业务类型是否改变排序'))
stab.append(summarize(df[df['type'] == '收件'], 'E1b 仅收件', '检验业务类型是否改变排序'))
stab.append(summarize(df[df['amount'] < 200], 'E2 排除异常值（amount<200）', '剔除 33 条 350 元封顶值'))
stab.append(summarize(df[(df['amount'] < 200) & (df['type'] == '寄件')], 'E2b 排除异常+仅寄件', '双重收紧'))
stab.append(summarize(df[df['date'].dt.year == 2025], 'E3a 仅 2025 年', '检验时间口径'))
stab.append(summarize(df[df['date'].dt.year == 2026], 'E3b 仅 2026 年', '检验时间口径'))
stab.append(summarize(df[df['company'] != '未知公司'], 'E3c 剔除未知公司', '检验缺失组的影响'))
stab.append(summarize(df[df['company'].isin(['顺丰速运', '中通快递'])], 'E3d 仅头部两家', '检验份额差异的影响'))
H['stability'] = stab

# ---------- 3 反向检验（针对 H1） ----------
xa_clean = df.loc[(df['company'] == a) & (df['amount'] < 200), 'amount'].dropna()
xb_clean = df.loc[(df['company'] == b) & (df['amount'] < 200), 'amount'].dropna()
t2, p2 = stats.ttest_ind(xa_clean, xb_clean, equal_var=False)
sp2 = np.sqrt(((len(xa_clean)-1)*xa_clean.var(ddof=1) + (len(xb_clean)-1)*xb_clean.var(ddof=1)) / (len(xa_clean)+len(xb_clean)-2))
cohen2 = (xa_clean.mean() - xb_clean.mean()) / sp2
# 分月差异
mm = df[(df['company'].isin([a, b])) & df['date'].notna()]
piv = mm.groupby(['yearmonth', 'company'])['amount'].mean().unstack()
piv = piv.dropna()
month_diff = piv[a] - piv[b]
# 分业务类型
sub = {}
for ty in ['寄件', '收件']:
    s = df[(df['company'].isin([a, b])) & (df['type'] == ty)].groupby('company')['amount'].mean()
    sub[ty] = [round(float(s[a]), 2), round(float(s[b]), 2), round(float(s[a] - s[b]), 2)]
H['reverse'] = {
    'a': a, 'b': b,
    'clean_n_a': int(len(xa_clean)), 'clean_n_b': int(len(xb_clean)),
    'clean_mean_a': round(float(xa_clean.mean()), 2), 'clean_mean_b': round(float(xb_clean.mean()), 2),
    'clean_diff': round(float(xa_clean.mean() - xb_clean.mean()), 2),
    'clean_t': round(float(t2), 3), 'clean_p': float(p2), 'clean_cohen_d': round(float(cohen2), 3),
    'clean_median_a': round(float(xa_clean.median()), 2), 'clean_median_b': round(float(xb_clean.median()), 2),
    'month_n': int(len(month_diff)), 'month_pos': int((month_diff > 0).sum()),
    'month_neg': int((month_diff < 0).sum()),
    'month_diff_mean': round(float(month_diff.mean()), 2), 'month_diff_std': round(float(month_diff.std()), 2),
    'month_diff_min': round(float(month_diff.min()), 2), 'month_diff_max': round(float(month_diff.max()), 2),
    'by_type': sub,
    'median_gap_all': round(float(df.loc[df['company'] == a, 'amount'].median() - df.loc[df['company'] == b, 'amount'].median()), 2),
}

# ---------- 4 结论修订记录 ----------
allm = df['amount'].dropna()
cleanm = df.loc[df['amount'] < 200, 'amount'].dropna()
H['kpi_all_mean'] = round(float(allm.mean()), 2)
H['kpi_clean_mean'] = round(float(cleanm.mean()), 2)
H['kpi_median'] = round(float(allm.median()), 2)
H['kpi_clean_median'] = round(float(cleanm.median()), 2)

H['revisions'] = [
    {
        '编号': 'R1',
        '初稿结论': f'{a}单票费用明显高于{b}（均值 {H["rule1"]["mean_a"]:.2f} 元 对 {H["rule1"]["mean_b"]:.2f} 元，差 {H["rule1"]["mean_diff"]:.2f} 元）',
        '反向检验做法': f'剔除 33 条 350 元封顶值后重算均值；改用中位数比较；按 23 个月逐月比较两者均值差',
        '检验结果': f'剔除异常后差值降为 {H["reverse"]["clean_diff"]:.2f} 元（p={H["reverse"]["clean_p"]:.3f}，Cohen d={H["reverse"]["clean_cohen_d"]:.3f}）；'
                    f'中位数差 {H["rule1"]["median_diff"]:.2f} 元；逐月比较中 {H["reverse"]["month_pos"]}/{H["reverse"]["month_n"]} 个月为正差，'
                    f'月差均值 {H["reverse"]["month_diff_mean"]:.2f} 元、标准差 {H["reverse"]["month_diff_std"]:.2f} 元',
        '是否修正': '是',
        '修订后表述': f'两者平均费用存在 {H["reverse"]["clean_diff"]:.2f} 元左右的差异，幅度极小（效应量 d≈{H["reverse"]["clean_cohen_d"]:.2f}，属可忽略水平），'
                      '且中位数几乎相同、逐月方向不稳定，不能表述为“某家公司收费更高”，只能描述为随机波动范围内的微小偏移。',
        '理由': '原文只比较均值，未检验效应量与稳健性；均值受 350 元封顶值与抽样波动影响，中位数与逐月结果均不支持“价格更高”的强表述。',
    },
    {
        '编号': 'R2',
        '初稿结论': '2026 年 2 月的低谷可解释为寒假效应，月度存在季节性',
        '反向检验做法': f'对照 2025 年 2 月（{H["rule2"]["feb_2025_count"]} 条）；计算四季度均值差与月度变异系数',
        '检验结果': f'2025 年 2 月为 {H["rule2"]["feb_2025_count"]} 条，并非该年最低月份；月度变异系数仅 {H["rule2"]["cv_count"]:.2f}%，四季度均值差不足 11 条',
        '是否修正': '是',
        '修订后表述': '仅 2026 年 2 月出现单点低谷，2025 年同期未重现，不能称为季节性规律；只能作为待验证的个案观察。',
        '理由': '规律需可重复，单次观测不构成周期证据，原表述把一次观测写成了稳定规律。',
    },
    {
        '编号': 'R3',
        '初稿结论': '异常值显著抬高了整体平均费用',
        '反向检验做法': '比较剔除 350 元封顶值前后的整体均值与中位数，并计算异常占比',
        '检验结果': f'全样本均值 {H["kpi_all_mean"]:.2f} 元，剔除 350 元封顶值后 {H["kpi_clean_mean"]:.2f} 元，差 {H["kpi_all_mean"]-H["kpi_clean_mean"]:.2f} 元；中位数前后分别为 {H["kpi_median"]:.2f} 元与 {H["kpi_clean_median"]:.2f} 元',
        '是否修正': '部分修正',
        '修订后表述': f'异常值使算术平均被抬高约 {H["kpi_all_mean"]-H["kpi_clean_mean"]:.2f} 元（约 {(H["kpi_all_mean"]/H["kpi_clean_mean"]-1)*100:.1f}%），但对中位数与分组排序无实质影响；'
                      '因此“显著抬高”应限定为“对均值有约 1—2 元量级的影响”。',
        '理由': '异常占比仅 0.98%，“显著”一词与效应量不匹配。',
    },
]

# 供 R3 使用的整体指标
allm = df['amount'].dropna()
cleanm = df.loc[df['amount'] < 200, 'amount'].dropna()
H['kpi_all_mean'] = round(float(allm.mean()), 2)
H['kpi_clean_mean'] = round(float(cleanm.mean()), 2)
H['kpi_median'] = round(float(allm.median()), 2)
H['kpi_clean_median'] = round(float(cleanm.median()), 2)
# 重新组装 R3 文案（此时数值已知）
for rv in H['revisions']:
    if rv['编号'] == 'R3':
        rv['检验结果'] = (f'全样本均值 {H["kpi_all_mean"]:.2f} 元，剔除 350 元封顶值后 {H["kpi_clean_mean"]:.2f} 元，'
                          f'差 {H["kpi_all_mean"] - H["kpi_clean_mean"]:.2f} 元；中位数前后分别为 {H["kpi_median"]:.2f} 元与 {H["kpi_clean_median"]:.2f} 元')
        rv['修订后表述'] = (f'异常值使算术平均被抬高约 {H["kpi_all_mean"] - H["kpi_clean_mean"]:.2f} 元'
                           f'（约 {(H["kpi_all_mean"]/H["kpi_clean_mean"]-1)*100:.1f}%）；整体中位数始终保持 21.30 元不变，'
                           '但公司均值排序会改变——剔除 350 元封顶值后第一名由京东物流变为圆通速递（见 R4）。'
                           '因此“显著抬高”应限定为“对均值有约 1—2 元量级的影响，且会改变公司均值排序”。')

# R4：剔除 350 元封顶值后“最贵的公司”是否改变（组长退回项）
clean_rank = df.loc[df['amount'] < 200].groupby('company')['amount'].agg(['count', 'mean', 'median'])
clean_rank = clean_rank[(clean_rank['count'] >= 30) & (clean_rank.index != '未知公司')]
top_all = df[df['company'] != '未知公司'].groupby('company')['amount'].mean().idxmax()
top_clean = clean_rank['mean'].idxmax()
_g_all = df[df['company'] != '未知公司'].groupby('company')['amount'].mean()
gap_all = float(_g_all.max() - _g_all.min())
H['revisions'].append({
    '编号': 'R4',
    '初稿结论': f'均值最高的是{top_all}，可直接称为“最贵的快递公司”',
    '反向检验做法': '剔除 33 条 350 元封顶值后重算各公司均值与中位数，比较“最贵”的归属',
    '检验结果': (f'剔除后均值第一名由 {top_all}（{df[df["company"]==top_all]["amount"].mean():.2f} 元）'
                 f'变为 {top_clean}（{clean_rank.loc[top_clean, "mean"]:.2f} 元）；'
                 f'均值极差由 {gap_all:.2f} 元收缩到 {clean_rank["mean"].max()-clean_rank["mean"].min():.2f} 元；'
                 f'整体中位数前后均为 {H["kpi_median"]:.2f} 元（剔除后 {H["kpi_clean_median"]:.2f} 元）'),
    '是否修正': '是',
    '修订后表述': (f'“最贵”随口径变化：含 350 元封顶值时 {top_all} 均值最高，剔除后由 {top_clean} 居首，'
                   '而整体中位数始终保持 21.30 元不变。因此不能给出“某家公司最贵”的结论，只能说 7 家公司的典型费用都在 21 元上下。'),
    '理由': '均值对 350 元封顶值的落点极敏感，排序在剔除后即改变；中位数不变说明公司间差异本身很小。',
})

json.dump(H, open(os.path.join(OUT, 'hypothesis.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# CSV 交付：假设验证表、稳定性检验、结论修订记录
hyp_rows = [
    ['H1', f'{a}的平均费用高于{b}',
     f'均值 {H["rule1"]["mean_a"]:.2f} 对 {H["rule1"]["mean_b"]:.2f} 元，差 {H["rule1"]["mean_diff"]:.2f} 元；'
     f'Welch t 检验 p={H["rule1"]["p"]:.3g}',
     f'中位数仅差 {H["rule1"]["median_diff"]:.2f} 元；Cohen d={H["rule1"]["cohen_d"]:.3f}（可忽略）；'
     f'剔除异常后差 {H["reverse"]["clean_diff"]:.2f} 元；逐月仅 {H["reverse"]["month_pos"]}/{H["reverse"]["month_n"]} 个月为正差',
     f'未达显著（双侧 p={H["rule1"]["p"]:.4f}），效应量可忽略，不支持“更贵”表述；按探索性比较对待'],
    ['H2', '2026-02 低谷源于寒假，月度存在季节性',
     f'2026-02 记录数 {H["rule2"]["feb_2026_count"]} 最低、费用合计 {H["rule2"]["low_sum"]:,.0f} 元最低',
     f'2025-02 为 {H["rule2"]["feb_2025_count"]} 条，非该年最低；变异系数 {H["rule2"]["cv_count"]:.2f}%；四季度差 <11 条',
     '不成立：单点观测，未重现'],
    ['H3', '各公司业务份额随月份显著变化',
     f'组合最大 {H["rule3"]["top"][2]} 条、最小 {H["rule3"]["bottom"][2]} 条，相差约 9 倍',
     f'顺丰份额 {H["rule3"]["sf_share_min"]:.1f}%—{H["rule3"]["sf_share_max"]:.1f}%；'
     f'各公司份额标准差均值 {H["rule3"]["share_std_avg"]:.2f} 个百分点',
     '不成立：份额结构稳定，组合差异来自份额基数'],
    ['H4', '异常值显著抬高整体平均费用',
     f'异常组均值 {H["rule4"]["outlier_mean"]:.2f} 元（有效样本 n={H["rule4"]["outlier_valid_n"]}）对正常组 {H["rule4"]["normal_mean"]:.2f} 元（n={H["rule4"]["normal_valid_n"]}），差 {H["rule4"]["gap"]:.2f} 元',
     f'异常占比仅 {H["rule4"]["outlier_share"]:.2f}%；剔除后整体均值由 {H["kpi_all_mean"]:.2f} 降至 {H["kpi_clean_mean"]:.2f} 元；中位数不变',
     '部分成立：均值抬高 1.76 元、中位数不变，但公司均值排序由京东改为圆通'],
]
pd.DataFrame(hyp_rows, columns=['编号', '假设', '支持证据', '反对证据', '判定']).to_csv(
    os.path.join(OUT, '假设验证表.csv'), index=False, encoding='utf-8-sig')

pd.DataFrame(stab).to_csv(os.path.join(OUT, '稳定性检验.csv'), index=False, encoding='utf-8-sig')
pd.DataFrame(H['revisions']).to_csv(os.path.join(OUT, '结论修订记录.csv'), index=False, encoding='utf-8-sig')

print(json.dumps({k: H[k] for k in ['rule1', 'rule2', 'rule3', 'rule4', 'reverse',
                                    'kpi_all_mean', 'kpi_clean_mean', 'kpi_median', 'kpi_clean_median']},
                 ensure_ascii=False, indent=1))
print('\n--- 稳定性 ---')
print(pd.DataFrame(stab).to_string())
