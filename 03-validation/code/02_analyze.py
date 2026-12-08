# -*- coding: utf-8 -*-
"""基于清洗后数据完成 6.4 数据分析 + 6.5 规律探索，输出 analysis.json 供 HTML 与报告共用。"""
import pandas as pd, numpy as np, json, io, sys, os
import _paths  # 统一路径：仓库相对路径
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

BASE = str(_paths.VDIR)
OUT = os.path.join(BASE, "output")
df = pd.read_csv(os.path.join(OUT, '快递费用_清洗后.csv'), encoding='utf-8-sig')
df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
df['date'] = pd.to_datetime(df['date'], errors='coerce')

N = len(df)
amt = df['amount'].dropna()
R = {}
R['scope'] = {
    'raw_rows': 6293, 'clean_rows': N,
    'records_with_amount': int(amt.size),
    'records_with_date': int(df['date'].notna().sum()),
    'date_start': df['date'].min().strftime('%Y-%m-%d'),
    'date_end': df['date'].max().strftime('%Y-%m-%d'),
    'months': int(df['yearmonth'].nunique()),
    'companies': int((df['company'] != '未知公司').sum() and df.loc[df['company'] != '未知公司', 'company'].nunique()),
    'outlier_records': int(df['is_outlier'].sum()),
}

# ---------- 总体指标 ----------
R['kpi'] = {
    'records': N,
    'total_amount': round(float(amt.sum()), 2),
    'mean_amount': round(float(amt.mean()), 2),
    'median_amount': round(float(amt.median()), 2),
    'max_amount': round(float(amt.max()), 2),
    'min_amount': round(float(amt.min()), 2),
    'q1': round(float(amt.quantile(.25)), 2), 'q3': round(float(amt.quantile(.75)), 2),
    'std_amount': round(float(amt.std()), 2),
    'send_records': int((df['type'] == '寄件').sum()),
    'recv_records': int((df['type'] == '收件').sum()),
    'send_mean': round(float(df.loc[df['type'] == '寄件', 'amount'].mean()), 2),
    'recv_mean': round(float(df.loc[df['type'] == '收件', 'amount'].mean()), 2),
    'send_total': round(float(df.loc[df['type'] == '寄件', 'amount'].sum()), 2),
    'recv_total': round(float(df.loc[df['type'] == '收件', 'amount'].sum()), 2),
    'avg_per_month_records': round(N / 23, 1),
}

# ---------- 6.4(1) 分组比较 ----------
g = df.groupby('company')['amount'].agg(['count', 'mean', 'median', 'sum',
                                         lambda s: s.quantile(.25), lambda s: s.quantile(.75)])
g.columns = ['amount_valid', 'mean', 'median', 'sum', 'q1', 'q3']
g['records'] = df['company'].value_counts().reindex(g.index)
g['share'] = g['records'] / N * 100
g = g.sort_values('records', ascending=False)
R['by_company'] = [{
    'company': i, 'records': int(r['records']), 'count': int(r['amount_valid']),
    'share': round(r['share'], 2),
    'mean': round(r['mean'], 2), 'median': round(r['median'], 2),
    'total': round(r['sum'], 2), 'q1': round(r['q1'], 2), 'q3': round(r['q3'], 2),
} for i, r in g.iterrows()]

# ---------- 6.4(2) 时间趋势 ----------
# 注意：记录数按“有日期的记录行”计，有效金额数按“amount 非空”计，两者必须分开报告，
# 不能像初版那样把 amount 的非空计数当成记录数（2025-03 为 306 条记录 / 304 条有效金额）。
m = df.dropna(subset=['date']).groupby('yearmonth').agg(
    records=('id', 'size'),
    amount_valid=('amount', 'count'),
    total=('amount', 'sum'),
    mean=('amount', 'mean'),
    median=('amount', 'median'))
R['by_month'] = [{'month': i, 'count': int(r['records']), 'amount_valid': int(r['amount_valid']),
                  'total': round(r['total'], 2), 'mean': round(r['mean'], 2)}
                 for i, r in m.iterrows()]
R['month_stats'] = {
    'peak_count_month': m['records'].idxmax(), 'peak_count': int(m['records'].max()),
    'peak_count_amount_valid': int(m.loc[m['records'].idxmax(), 'amount_valid']),
    'low_count_month': m['records'].idxmin(), 'low_count': int(m['records'].min()),
    'low_count_amount_valid': int(m.loc[m['records'].idxmin(), 'amount_valid']),
    'peak_total_month': m['total'].idxmax(), 'peak_total': round(float(m['total'].max()), 2),
    'low_total_month': m['total'].idxmin(), 'low_total': round(float(m['total'].min()), 2),
    'count_cv': round(float(m['records'].std() / m['records'].mean() * 100), 2),
}
# 两个年度的同期对比（2025 vs 2026 的 1-11 月）
yoy = {}
for y in ['2025', '2026']:
    sub = m[m.index.str.startswith(y)]
    yoy[y] = {'months': len(sub), 'count': int(sub['records'].sum()),
              'amount_valid': int(sub['amount_valid'].sum()),
              'total': round(float(sub['total'].sum()), 2),
              'mean_of_total': round(float(sub['total'].mean()), 2)}
R['year_compare'] = yoy

# ---------- 6.4(3) 数值分析 ----------
R['amount_dist'] = {
    'mean': R['kpi']['mean_amount'], 'median': R['kpi']['median_amount'],
    'max': R['kpi']['max_amount'], 'min': R['kpi']['min_amount'],
    'skew': round(float(amt.skew()), 2), 'std': R['kpi']['std_amount'],
    'p90': round(float(amt.quantile(.9)), 2), 'p99': round(float(amt.quantile(.99)), 2),
}
bins = [0, 5, 10, 15, 20, 25, 30, 35, 40, 50, 100, 400]
labels = ['0-5', '5-10', '10-15', '15-20', '20-25', '25-30', '30-35', '35-40', '40-50', '50-100', '100+']
cut = pd.cut(amt, bins=bins, labels=labels, right=False)
vc = cut.value_counts().reindex(labels).fillna(0)
R['histogram'] = [{'range': l, 'count': int(c), 'share': round(c / amt.size * 100, 2)}
                  for l, c in zip(labels, vc)]
R['amount_dist']['median_gt_lt'] = {
    'below_mean_share': round(float((amt < amt.mean()).mean() * 100), 2),
    'above_30_share': round(float((amt >= 30).mean() * 100), 2),
}

# ---------- 6.4(4) 交叉分析 ----------
ct = pd.crosstab(df['company'], df['yearmonth'])
R['cross_company_month'] = {
    'months': list(ct.columns), 'companies': list(ct.index),
    'matrix': ct.values.tolist(),
}
ct2 = pd.crosstab(df['company'], df['type'])
R['cross_company_type'] = [{'company': i, 'send': int(r.get('寄件', 0)),
                            'recv': int(r.get('收件', 0)),
                            'send_ratio': round(r.get('寄件', 0) / r.sum() * 100, 2)}
                           for i, r in ct2.iterrows()]
ctt = pd.crosstab(df['type'], df['remark'], values=df['amount'], aggfunc='mean').round(2)
R['cross_type_remark_mean'] = ctt.fillna(0).to_dict()

# ---------- 6.5 规律探索 ----------
# (1) 分组差异规律
gg = g.drop(index='未知公司', errors='ignore')
mean_rank = gg['mean'].sort_values()
R['rule_group'] = {
    'highest_mean': {'company': mean_rank.index[-1], 'mean': round(float(mean_rank.iloc[-1]), 2)},
    'lowest_mean': {'company': mean_rank.index[0], 'mean': round(float(mean_rank.iloc[0]), 2)},
    'mean_gap': round(float(mean_rank.iloc[-1] - mean_rank.iloc[0]), 2),
    'mean_gap_pct': round(float((mean_rank.iloc[-1] / mean_rank.iloc[0] - 1) * 100), 2),
    'median_rank': [{'company': i, 'median': round(float(v), 2)}
                    for i, v in gg['median'].sort_values(ascending=False).items()],
    'boxplot': {i: {'min': round(float(df.loc[df['company'] == i, 'amount'].quantile(.02)), 2),
                    'q1': round(float(df.loc[df['company'] == i, 'amount'].quantile(.25)), 2),
                    'median': round(float(df.loc[df['company'] == i, 'amount'].median()), 2),
                    'q3': round(float(df.loc[df['company'] == i, 'amount'].quantile(.75)), 2),
                    'max': round(float(df.loc[df['company'] == i, 'amount'].quantile(.98)), 2)}
                for i in gg.index},
}
# 差异最大两组（均值绝对差）
pairs = []
vals = gg['mean'].to_dict()
names = list(vals)
for a in range(len(names)):
    for b in range(a + 1, len(names)):
        pairs.append((names[a], names[b], abs(vals[names[a]] - vals[names[b]])))
pairs.sort(key=lambda x: -x[2])
R['rule_group']['max_diff_pair'] = {'a': pairs[0][0], 'b': pairs[0][1], 'diff': round(pairs[0][2], 2)}
R['rule_group']['pair_table'] = [{'a': a, 'b': b, 'diff': round(d, 2)} for a, b, d in pairs[:6]]

# (2) 时间规律
mm = m.copy()
R['rule_time'] = {
    'peak_count_month': R['month_stats']['peak_count_month'],
    'peak_count': R['month_stats']['peak_count'],
    'low_count_month': R['month_stats']['low_count_month'],
    'low_count': R['month_stats']['low_count'],
    'peak_total_month': R['month_stats']['peak_total_month'],
    'peak_total': R['month_stats']['peak_total'],
    'cv': R['month_stats']['count_cv'],
    'avg_month_count': round(float(mm['records'].mean()), 1),
    'season': {s: round(float(v), 1) for s, v in {
        'Q1(1-3月)': mm[mm.index.isin([f'{y}-{x:02d}' for y in ['2025', '2026'] for x in (1, 2, 3)])]['records'].mean(),
        'Q2(4-6月)': mm[mm.index.isin([f'{y}-{x:02d}' for y in ['2025', '2026'] for x in (4, 5, 6)])]['records'].mean(),
        'Q3(7-9月)': mm[mm.index.isin([f'{y}-{x:02d}' for y in ['2025', '2026'] for x in (7, 8, 9)])]['records'].mean(),
        'Q4(10-12月)': mm[mm.index.isin([f'{y}-{x:02d}' for y in ['2025', '2026'] for x in (10, 11, 12)])]['records'].mean(),
    }.items()},
    'yoy_growth_pct': round(float((yoy['2026']['count'] / (yoy['2025']['count'] * 11 / 12) - 1) * 100), 2),
}

# (3) 交叉规律
mx = ct.drop(index='未知公司', errors='ignore')
flat = mx.stack()
R['rule_cross'] = {
    'top_combo': {'company': flat.idxmax()[0], 'month': flat.idxmax()[1], 'count': int(flat.max())},
    'bottom_combo': {'company': flat.idxmin()[0], 'month': flat.idxmin()[1], 'count': int(flat.min())},
    'top_month_by_total': ct.sum(axis=0).idxmax(),
    'top_month_records': int(ct.sum(axis=0).max()),
    'sf_share_by_month': {c: round(float(ct.loc['顺丰速运', c] / ct[c].sum() * 100), 1) for c in ct.columns},
    'send_ratio_by_company': R['cross_company_type'],
}

# (4) 异常特征规律
out = df[df['is_outlier'] == 1]
nor = df[df['is_outlier'] == 0]
R['rule_outlier'] = {
    'outlier_count': int(len(out)),
    'outlier_valid_n': int(out['amount'].notna().sum()),
    'outlier_share': round(len(out) / N * 100, 2),
    'outlier_mean': round(float(out['amount'].mean()), 2),
    'outlier_mean_note': '异常 61 条中，28 条负值已置空，参与均值计算的有效样本为 33 条',
    'normal_mean': round(float(nor['amount'].mean()), 2),
    'normal_valid_n': int(nor['amount'].notna().sum()),
    'mean_gap': round(float(out['amount'].mean() - nor['amount'].mean()), 2),
    'outlier_median': round(float(out['amount'].median()), 2),
    'normal_median': round(float(nor['amount'].median()), 2),
    'outlier_35_count': int((df['amount'] == 350).sum()),
    'neg_void_count': 28,
    'outlier_by_company': {k: int(v) for k, v in out['company'].value_counts().items()},
    'outlier_rate_by_company': {k: round(v / (g.loc[k, 'records']) * 100, 2)
                                for k, v in out['company'].value_counts().items()},
    'outlier_by_type': {k: int(v) for k, v in out['type'].value_counts().items()},
}

# ---------- 图表清单 ----------
R['charts'] = [
    {"id": "chart1", "title": "各快递公司记录数与平均费用对比", "type": "柱状图+折线（双轴）",
     "x": "快递公司", "y": "记录数（条）／平均费用（元）", "source": "清洗后数据 6195 条"},
    {"id": "chart2", "title": "2025-01 至 2026-11 逐月记录数与费用合计", "type": "折线图+柱状",
     "x": "月份", "y": "记录数（条）／费用合计（元）", "source": "日期有效记录 6046 条"},
    {"id": "chart3", "title": "快递费用金额分布直方图", "type": "直方图（分箱柱状）",
     "x": "金额区间（元）", "y": "记录数（条）", "source": "金额有效记录 6167 条"},
    {"id": "chart4", "title": "快递公司 × 月份 记录数热力图", "type": "热力图",
     "x": "月份", "y": "快递公司", "source": "清洗后数据 6195 条"},
    {"id": "chart5", "title": "寄件/收件记录构成", "type": "环形饼图",
     "x": "业务类型", "y": "记录数占比（%）", "source": "清洗后数据 6195 条"},
    {"id": "chart6", "title": "各快递公司费用四分位箱线图", "type": "箱线图",
     "x": "快递公司", "y": "费用（元）", "source": "清洗后数据 6195 条"},
    {"id": "chart7", "title": "异常记录与正常记录平均费用对比", "type": "柱状图",
     "x": "记录类别", "y": "平均费用（元）", "source": "异常 61 条 / 正常 6134 条"},
]

json.dump(R, open(os.path.join(OUT, 'analysis.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(json.dumps({k: R[k] for k in ['scope', 'kpi', 'month_stats', 'year_compare',
                                    'rule_group', 'rule_time', 'rule_cross', 'rule_outlier']},
                 ensure_ascii=False, indent=1)[:6000])