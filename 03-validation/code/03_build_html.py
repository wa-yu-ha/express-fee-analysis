# -*- coding: utf-8 -*-
"""生成离线自包含可视化 HTML（内嵌 ECharts，无需联网）。"""
import json, io, sys, os, argparse
import _paths  # 统一路径：仓库相对路径

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
BASE = str(_paths.VDIR)
OUT = os.path.join(BASE, "output")

# ECharts 依赖：默认用仓库内的 03-validation/assets/echarts.min.js（5.5.0，随仓库提供），
# 也可用 --echarts 或环境变量 ECHARTS_JS 指向其他副本。
_ap = argparse.ArgumentParser(description='生成离线可视化 HTML')
_ap.add_argument('--echarts', default=None, help='echarts.min.js 路径（默认 03-validation/assets/echarts.min.js）')
_args, _ = _ap.parse_known_args()
ECHARTS_JS = (_args.echarts or os.environ.get('ECHARTS_JS')
              or os.path.join(BASE, 'assets', 'echarts.min.js'))
if not os.path.isfile(ECHARTS_JS):
    sys.exit(f'找不到 ECharts 文件：{ECHARTS_JS}\n'
             '请从 https://cdn.jsdelivr.net/npm/echarts@5.5.0/dist/echarts.min.js 下载 5.5.0 版，'
             '放到 03-validation/assets/echarts.min.js，或用 --echarts 指定路径。')
ECHARTS = open(ECHARTS_JS, encoding='utf-8').read()
print('ECharts:', ECHARTS_JS)
R = json.load(open(os.path.join(OUT, 'analysis.json'), encoding='utf-8'))
YOY = (R['year_compare']['2026']['mean_of_total'] / R['year_compare']['2025']['mean_of_total'] - 1) * 100
# 同口径（1–11 月）月均费用合计
def jan_nov_mean(year):
    xs = [x['total'] for x in R['by_month']
          if x['month'].startswith(str(year)) and int(x['month'][5:7]) <= 11]
    return sum(xs) / len(xs), len(xs)
M25, N25 = jan_nov_mean(2025)
M26, N26 = jan_nov_mean(2026)
YOY_SAME = (M26 / M25 - 1) * 100
# 5–35 元区间占比
SHARE_5_35 = sum(x['share'] for x in R['histogram']
                 if x['range'] in ('5-10', '10-15', '15-20', '20-25', '25-30', '30-35'))

k, s, g, mo = R['kpi'], R['scope'], R['rule_group'], R['month_stats']
o, c, t, cr = R['rule_outlier'], R['by_company'], R['rule_time'], R['rule_cross']
d = R['amount_dist']

# ---------------- KPI 卡片 ----------------
kpi_cards = [
    ("有效记录数", f"{k['records']:,}", "条", f"原始 6,293 条，清洗后保留 {k['records']:,} 条"),
    ("费用总计", f"{k['total_amount']:,.1f}", "元", "清洗后 6,167 条有效金额之和"),
    ("平均费用", f"{k['mean_amount']:.2f}", "元/条", f"中位数 {k['median_amount']:.2f} 元，均值高于中位数"),
    ("最高 / 最低", f"{k['max_amount']:.0f} / {k['min_amount']:.0f}", "元", "最高值为封顶异常值 350 元"),
    ("寄件 / 收件", f"{k['send_records']:,} / {k['recv_records']:,}", "条", "收件占 57.2%，为主要业务"),
    ("异常记录占比", f"{o['outlier_share']:.2f}", "%", f"{o['outlier_count']} 条金额异常（负值或 ≥200 元）"),
]
kpi_html = "\n".join(
    f'<div class="kpi"><div class="kpi-label">{a}</div>'
    f'<div class="kpi-value">{b}<span class="kpi-unit">{cc}</span></div>'
    f'<div class="kpi-note">{dd}</div></div>' for a, b, cc, dd in kpi_cards)

# ---------------- 分组指标表 ----------------
rows = "".join(
    f"<tr><td class='tl'>{r['company']}</td><td>{r['records']:,}</td><td>{r['count']:,}</td><td>{r['share']:.2f}</td>"
    f"<td>{r['mean']:.2f}</td><td>{r['median']:.2f}</td><td>{r['total']:,.1f}</td></tr>" for r in c)
table_company = f"""<table class="tbl">
<thead><tr><th>快递公司</th><th>记录数（条）</th><th>有效金额（条）</th><th>占比（%）</th><th>平均费用（元）</th><th>中位数（元）</th><th>费用合计（元）</th></tr></thead>
<tbody>{rows}</tbody>
<tfoot><tr><td class="tl">合计</td><td>{k['records']:,}</td><td>100.00</td>
<td>{k['mean_amount']:.2f}</td><td>{k['median_amount']:.2f}</td><td>{k['total_amount']:,.1f}</td></tr></tfoot></table>"""

# ---------------- 寄收结构表 ----------------
rows2 = "".join(
    f"<tr><td class='tl'>{x['company']}</td><td>{x['send']}</td><td>{x['recv']}</td>"
    f"<td>{x['send_ratio']:.2f}</td></tr>"
    for x in sorted(cr['send_ratio_by_company'], key=lambda y: -y['send_ratio']))
table_type = f"""<table class="tbl"><thead><tr><th>快递公司</th><th>寄件（条）</th><th>收件（条）</th><th>寄件占比（%）</th></tr></thead>
<tbody>{rows2}</tbody></table>"""

# ---------------- 图表清单表 ----------------
rows3 = "".join(
    f"<tr><td class='tl'>图 {i}</td><td>{ch['title']}</td><td>{ch['type']}</td>"
    f"<td>{ch['x']} / {ch['y']}</td><td>{ch['source']}</td></tr>"
    for i, ch in enumerate(R['charts'], 1))
table_charts = f"""<table class="tbl"><thead><tr><th>图号</th><th>图表标题</th><th>图表类型</th><th>坐标轴与单位</th><th>数据来源</th></tr></thead>
<tbody>{rows3}</tbody></table>"""

# ---------------- 结论 ----------------
concl = [
    ("结论一：费用水平由统一计价规则主导，公司之间差异有限",
     f"顺丰速运记录数最多（{c[0]['records']:,} 条，占 {c[0]['share']:.2f}%），但其平均费用仅 {c[0]['mean']:.2f} 元，"
     f"在 7 家实际公司中排第 5；京东物流均值最高（{g['highest_mean']['mean']:.2f} 元），申通快递最低（{g['lowest_mean']['mean']:.2f} 元），"
     f"两者仅差 {g['mean_gap']:.2f} 元（{g['mean_gap_pct']:.2f}%）。中位数排序更集中：7 家中 6 家落在 21.0–21.75 元区间。"
     "说明本数据集中单票费用主要由统一计价区间决定，快递公司品牌并非费用的主要解释变量。",
     "图 1、图 6、表 1"),
    ("结论二：月度业务量平稳，波动幅度不到 8%，未见明显季节性",
     f"23 个月中记录数最高为 {mo['peak_count_month']}（{mo['peak_count']} 条），最低为 {mo['low_count_month']}（{mo['low_count']} 条），"
     f"月度记录数的变异系数仅 {mo['count_cv']:.2f}%。峰值月同时也是费用合计最高月（{mo['peak_total']:,.0f} 元）。"
     f"同口径比较：2026 年 1–11 月月均费用合计 {M26:,.0f} 元，较 2025 年同期 {M25:,.0f} 元仅 {YOY_SAME:+.2f}%，"
     "两年之间没有出现明显的规模变化。",
     "图 2"),
    ("结论三：金额分布为右偏的宽峰分布，平均值被极值抬高",
     f"amount 均值 {d['mean']:.2f} 元、中位数 {d['median']:.2f} 元、标准差 {d['std']:.2f} 元，偏度 {d['skew']:.2f}；"
     f"56.35% 的记录低于均值，P90 为 {d['p90']:.2f} 元、P99 仅为 {d['p99']:.2f} 元，而最大值达 {d['max']:.0f} 元。"
     f"5–35 元区间集中了 {SHARE_5_35:.2f}% 的记录，100 元以上仅 33 条（0.54%），全部为 350 元的封顶异常值。"
     "因此描述“单票成本”时中位数比均值更稳健。",
     "图 3、图 7"),
    ("结论四：收件略多于寄件，但两类业务的单票费用几乎相同",
     f"收件 {k['recv_records']:,} 条、寄件 {k['send_records']:,} 条，收件占 57.2%；"
     f"收件平均 {k['recv_mean']:.2f} 元、寄件平均 {k['send_mean']:.2f} 元，差异仅 {abs(k['recv_mean']-k['send_mean']):.2f} 元；"
     f"按合计计收件 {k['recv_total']:,.1f} 元（57.2%）、寄件 {k['send_total']:,.1f} 元（42.8%）。"
     "费用总额的差异来自件数结构而非单价结构。",
     "图 5、表 2"),
    ("结论五：记录最集中的组合是“顺丰速运 × 2025-06”，公司结构在各月高度稳定",
     f"交叉统计中记录数最多的组合为 {cr['top_combo']['company']} × {cr['top_combo']['month']}（{cr['top_combo']['count']} 条），"
     f"最少的为 {cr['bottom_combo']['company']} × {cr['bottom_combo']['month']}（{cr['bottom_combo']['count']} 条）；"
     f"顺丰速运在各月的份额稳定在 23.1%–30.5% 之间，波动仅 7.4 个百分点。"
     "说明各公司之间的业务量结构在时间上是稳定的，没有出现某家公司被集中替换的情况。",
     "图 4"),
]

rules = [
    ("规律一（分组差异）",
     f"京东物流与申通快递是均值差异最大的两组，平均费用相差 {g['max_diff_pair']['diff']:.2f} 元；"
     f"但中位数上差距缩小到 {g['median_rank'][0]['median'] - g['median_rank'][-1]['median']:.2f} 元"
     f"（{g['median_rank'][0]['company']} {g['median_rank'][0]['median']:.2f} 元 对 {g['median_rank'][-1]['company']} {g['median_rank'][-1]['median']:.2f} 元）。"
     "依据：箱线图显示 7 家公司的四分位区间高度重叠（Q1 均约 14.2–15.0 元，Q3 均约 27.7–28.8 元）。"
     "可能原因：数据为按业务规则生成的模拟数据，计费按统一价格区间抽取，因此公司标签只影响份额、不影响单价结构；"
     "均值差异主要由少数高价异常值分布不均造成。此为相关描述，不能推断为某家公司“更贵”。"),
    ("规律二（时间规律）",
     f"业务量呈“高位平台 + 单点低谷”形态：2025-03 为全年峰值（{mo['peak_count']} 条，费用 {mo['peak_total']:,.0f} 元），"
     f"2026-02 为最低谷（{mo['low_count']} 条，{mo['low_total']:,.0f} 元），两者相差 {mo['peak_count'] - mo['low_count']} 条（{(mo['peak_count']/mo['low_count']-1)*100:.1f}%）。"
     f"季节均值 Q1 {t['season']['Q1(1-3月)']:.1f} / Q2 {t['season']['Q2(4-6月)']:.1f} / Q3 {t['season']['Q3(7-9月)']:.1f} / Q4 {t['season']['Q4(10-12月)']:.1f} 条，"
     f"四季度差异不超过 11 条。判断：仅 2026-02 存在可识别的拐点（寒假月份，在校学生寄收件活动减少），其余月份无趋势性上升或下降。"),
    ("规律三（交叉规律）",
     f"按月交叉后，记录最集中的月份是 {cr['top_month_by_total']}（{cr['top_month_records']} 条），"
     f"该月顺丰速运占 {cr['sf_share_by_month'][cr['top_month_by_total']]:.1f}%；"
     f"公司层面顺丰速运在 23 个月中有 {sum(1 for v in cr['sf_share_by_month'].values() if v >= 26)} 个月份额超过 26%，是唯一的头部公司。"
     f"寄件占比在公司之间也稳定在 34%–46%（最低 {min(x['send_ratio'] for x in cr['send_ratio_by_company'] if x['company'] != '未知公司'):.2f}%、"
     f"最高 {max(x['send_ratio'] for x in cr['send_ratio_by_company']):.2f}%），未见“某家公司只寄不收”的组合特征。"),
    ("规律四（异常特征）",
     f"异常记录 {o['outlier_count']} 条、占 {o['outlier_share']:.2f}%，其中 350 元封顶值 {o['outlier_35_count']} 条、负值（-35 元）{o['neg_void_count']} 条（负值已置为缺失，不参与均值）。"
     f"异常记录平均费用 {o['outlier_mean']:.2f} 元，正常记录 {o['normal_mean']:.2f} 元，相差 {o['mean_gap']:.2f} 元，是正常均值的 {o['outlier_mean']/o['normal_mean']:.1f} 倍；"
     f"各公司异常率在 0.70%–1.64% 之间，邮政EMS 最高（{o['outlier_rate_by_company']['邮政EMS']:.2f}%）、圆通速递最低（0.70%）。"
     "判断：异常确实伴随显著的金额偏移，且 -35 与 350 呈规则分布，符合“系统占位值/测试值”特征，而非真实运费；"
     "异常与公司无强关联，不宜作为评价某家公司的依据。"),
]
concl_html = "\n".join(
    f'<div class="concl"><div class="concl-h">{h}</div><p>{p}</p>'
    f'<div class="concl-src">支撑材料：{src}</div></div>' for h, p, src in concl)
rules_html = "\n".join(
    f'<div class="rule"><div class="rule-h">{h}</div><p>{p}</p></div>' for h, p in rules)

scope_rows = f"""
<tr><td class="tl">数据来源</td><td>10_快递费用统计系统.csv（第 2 套 题号 10，业务类型：快递费用，软件 2601）</td></tr>
<tr><td class="tl">原始规模</td><td>6,293 条 × 6 字段（id、date、company、amount、type、remark），UTF-8 含 BOM</td></tr>
<tr><td class="tl">清洗后规模</td><td>{s['clean_rows']:,} 条（删除六字段完全重复 73 条、金额缺失 25 条）</td></tr>
<tr><td class="tl">时间范围</td><td>{s['date_start']} 至 {s['date_end']}，共 {s['months']} 个自然月；日期有效记录 {s['records_with_date']:,} 条（149 条日期缺失不参与时间维度）</td></tr>
<tr><td class="tl">金额有效记录</td><td>{s['records_with_amount']:,} 条（28 条负值置为缺失）</td></tr>
<tr><td class="tl">指标口径</td><td>记录数＝清洗后行数；占比＝该组记录数 / 6,195；平均费用＝组内 amount 算术平均（剔除缺失）；
中位数＝组内 amount 50% 分位；费用合计＝组内 amount 求和。异常＝amount&lt;0 或 ≥200 元。</td></tr>
"""

HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>第2套 题号10 快递费用统计系统 · 数据分析可视化报告</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#eef1f6;color:#1b2330;
 font-family:"Microsoft YaHei","PingFang SC","Source Han Sans SC","Hiragino Sans GB",sans-serif;
 font-size:15px;line-height:1.75}
.wrap{max-width:1180px;margin:0 auto;padding:0 20px 60px}
header.top{background:linear-gradient(135deg,#12386e 0%,#1f5fbf 55%,#2d7fd1 100%);color:#fff;
 padding:38px 0 30px;margin-bottom:26px;box-shadow:0 4px 18px rgba(18,56,110,.22)}
header.top .wrap{padding-bottom:0}
.badge{display:inline-block;background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.35);
 border-radius:999px;padding:3px 13px;font-size:12.5px;letter-spacing:.6px;margin-bottom:14px}
header.top h1{margin:0 0 8px;font-size:31px;font-weight:700;letter-spacing:1px}
header.top .sub{font-size:14px;opacity:.9}
header.top .meta{margin-top:16px;font-size:12.8px;opacity:.82;border-top:1px solid rgba(255,255,255,.22);padding-top:12px}
h2.sec{font-size:20px;margin:38px 0 6px;padding-left:12px;border-left:5px solid #1f5fbf;line-height:1.2}
h2.sec span{font-size:12.5px;color:#63748e;font-weight:400;margin-left:10px;letter-spacing:.5px}
p.lead{color:#4a5a70;margin:8px 0 18px;font-size:14px}
.card{background:#fff;border-radius:10px;padding:20px 22px;box-shadow:0 2px 10px rgba(28,48,80,.07);margin-bottom:18px}
.kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:16px 0 6px}
.kpi{background:#fff;border-radius:10px;padding:16px 18px;box-shadow:0 2px 10px rgba(28,48,80,.07);
 border-top:3px solid #1f5fbf}
.kpi-label{font-size:12.8px;color:#63748e;letter-spacing:.4px}
.kpi-value{font-size:27px;font-weight:700;color:#12386e;margin:4px 0 2px;font-variant-numeric:tabular-nums}
.kpi-unit{font-size:13px;font-weight:400;color:#63748e;margin-left:4px}
.kpi-note{font-size:12.2px;color:#8193a8;line-height:1.5}
figure{margin:0 0 18px}
figure .cap{font-size:13px;color:#3c4c62;margin:6px 2px 0}
figure .cap b{color:#12386e}
figure .src{font-size:12px;color:#93a3b8;margin:2px 2px 0}
.chart{width:100%;height:400px}
.chart.tall{height:470px}
.tbl{width:100%;border-collapse:collapse;font-size:13.4px;font-variant-numeric:tabular-nums}
.tbl th{background:#f2f6fc;color:#12386e;font-weight:600;padding:9px 10px;text-align:right;border-bottom:2px solid #d8e3f2;
 white-space:nowrap}
.tbl td{padding:8px 10px;text-align:right;border-bottom:1px solid #eef2f8}
.tbl tbody tr:hover{background:#f8fbff}
.tbl tfoot td{font-weight:600;background:#f7f9fd;border-top:2px solid #d8e3f2;border-bottom:none}
.tbl .tl{text-align:left;white-space:nowrap}
.tbl.kv td{text-align:left}
.tbl.kv td:first-child{width:130px;color:#12386e;font-weight:600}
.concl{border-left:4px solid #1f5fbf;background:#f7faff;border-radius:0 8px 8px 0;padding:14px 18px;margin-bottom:12px}
.concl-h{font-weight:700;color:#12386e;font-size:14.6px;margin-bottom:6px}
.concl p{margin:0;color:#33445c;font-size:14px}
.concl-src{font-size:12px;color:#8193a8;margin-top:6px}
.rule{background:#fff;border-radius:10px;padding:16px 20px;box-shadow:0 2px 10px rgba(28,48,80,.07);margin-bottom:12px;
 border-left:4px solid #e07b39}
.rule-h{font-weight:700;color:#a1521c;font-size:14.6px;margin-bottom:6px}
.rule p{margin:0;color:#33445c;font-size:14px}
.note{background:#fff8ec;border:1px solid #f3dcb6;border-radius:8px;padding:14px 18px;font-size:13.4px;color:#6b4a17}
.note b{color:#a1521c}
ul.lim{margin:6px 0 0;padding-left:22px;font-size:13.6px;color:#3c4c62}
ul.lim li{margin-bottom:5px}
footer{margin-top:34px;padding-top:18px;border-top:1px solid #d6dfec;font-size:12.2px;color:#8193a8;line-height:1.7}
@media (max-width:860px){.kpis{grid-template-columns:repeat(2,1fr)}header.top h1{font-size:23px}
 .chart{height:330px}.wrap{padding:0 14px 40px}}
@media print{body{background:#fff}.card,.kpi,figure{box-shadow:none;border:1px solid #dde5f0}}
</style>
</head>
<body>
<header class="top"><div class="wrap">
  <div class="badge">《大模型应用编程基础与实战》期末综合大作业 · 第 2 套</div>
  <h1>题号 10 · 快递费用统计系统</h1>
  <div class="sub">大学生快递收发费用统计与可视化分析　|　业务类型：快递费用　|　软件 2601</div>
  <div class="meta">数据文件：10_快递费用统计系统.csv（6,293 条 / 6 字段）　·　分析口径：清洗后 6,195 条　·　时间范围：__DATE_START__ 至 __DATE_END__（23 个自然月）</div>
</div></header>

<div class="wrap">

<h2 class="sec">一、关键指标<span>Key Metrics</span></h2>
<p class="lead">下列指标均基于清洗后数据计算，分母与筛选条件已在表 0 中明确。</p>
<div class="kpis">__KPI__</div>

<div class="card">
<div style="font-size:15px;font-weight:700;color:#12386e;margin-bottom:10px">表 0　数据范围与指标口径说明</div>
<table class="tbl kv"><tbody>__SCOPE__</tbody></table>
</div>

<h2 class="sec">二、分类比较：各快递公司记录数与费用水平<span>6.4(1)</span></h2>
<p class="lead">按 company 分组，统计各组记录数、占比与平均费用、中位数、费用合计。</p>
<figure class="card">
  <div id="chart1" class="chart"></div>
  <div class="cap"><b>图 1</b>　各快递公司记录数与平均费用对比（柱：记录数／折线：平均费用）</div>
  <div class="src">横轴：快递公司；左纵轴：记录数（条）；右纵轴：平均费用（元/条）。数据来源：清洗后数据 6,195 条。</div>
</figure>
<div class="card">
<div style="font-size:15px;font-weight:700;color:#12386e;margin-bottom:10px">表 1　各快递公司费用指标明细</div>
<table class="tbl">__TABLE_COMPANY__</table>
</div>

<h2 class="sec">三、时间趋势：逐月记录数与费用变化<span>6.4(2)</span></h2>
<p class="lead">按 date 汇总至自然月，展示 23 个月的记录数（折线）与费用合计（柱），日期缺失的 149 条不参与。</p>
<figure class="card">
  <div id="chart2" class="chart tall"></div>
  <div class="cap"><b>图 2</b>　2025-01 至 2026-11 逐月记录数与费用合计</div>
  <div class="src">横轴：月份（YYYY-MM）；左纵轴：费用合计（元）；右纵轴：记录数（条）。数据来源：日期有效记录 6,046 条。</div>
</figure>

<h2 class="sec">四、数值分析：amount 的分布特征<span>6.4(3)</span></h2>
<p class="lead">对 amount 计算平均值、最大值、最小值、中位数，并用直方图观察形态。</p>
<figure class="card">
  <div id="chart3" class="chart"></div>
  <div class="cap"><b>图 3</b>　快递费用金额分布直方图（按 5 元为主的分箱）</div>
  <div class="src">横轴：金额区间（元）；纵轴：记录数（条）。数据来源：金额有效记录 6,167 条；100 元以上 33 条全部为 350 元。</div>
</figure>

<h2 class="sec">五、交叉分析：公司与月度、公司与业务类型<span>6.4(4)</span></h2>
<p class="lead">将 company 与 date（按月）交叉统计记录数，并辅以 company × type 的寄收结构。</p>
<figure class="card">
  <div id="chart4" class="chart tall"></div>
  <div class="cap"><b>图 4</b>　快递公司 × 月份 记录数热力图</div>
  <div class="src">横轴：月份；纵轴：快递公司；色深表示记录数（条）。数据来源：清洗后数据 6,195 条（含“未知公司”组）。</div>
</figure>
<figure class="card">
  <div id="chart5" class="chart" style="height:360px"></div>
  <div class="cap"><b>图 5</b>　寄件 / 收件记录构成（环形饼图）</div>
  <div class="src">数据来源：清洗后数据 6,195 条；收件 3,543 条（57.2%）、寄件 2,652 条（42.8%）。</div>
</figure>

<h2 class="sec">六、规律探索：可验证的判断<span>6.5</span></h2>
<p class="lead">在描述统计基础上提炼规律，每条给出依据与样本局限。</p>
<figure class="card">
  <div id="chart6" class="chart"></div>
  <div class="cap"><b>图 6</b>　各快递公司费用四分位箱线图（Q1–Q3 为箱体，中位数为箱内横线）</div>
  <div class="src">横轴：快递公司；纵轴：费用（元）。数据来源：清洗后数据 6,195 条；为避免异常值压缩箱体，须端取 2%–98% 分位。</div>
</figure>
<figure class="card">
  <div id="chart7" class="chart" style="height:360px"></div>
  <div class="cap"><b>图 7</b>　异常记录与正常记录平均费用对比</div>
  <div class="src">横轴：记录类别；纵轴：平均费用（元）。异常＝amount&lt;0 或 ≥200 元，共 61 条；正常 6,134 条。</div>
</figure>
__RULES__

<h2 class="sec">七、分析结论<span>6.4 结论（每条均有图表或数值支撑）</span></h2>
__CONCL__

<div class="card">
<div style="font-size:15px;font-weight:700;color:#12386e;margin-bottom:10px">表 2　各快递公司寄件 / 收件结构</div>
<table class="tbl">__TABLE_TYPE__</table>
</div>

<h2 class="sec">八、数据局限与说明<span>Limitations</span></h2>
<div class="note"><b>请在报告中一并说明以下局限，避免把相关关系写成因果关系。</b>
<ul class="lim">
<li>本数据为按题目业务规则生成的模拟数据，费用取值集中在 8–35 元区间，方差被人工压缩，因此公司间的均值差异（最大 2.52 元）不能外推为真实市场中的价格差异。</li>
<li>原始数据存在 149 条日期缺失（含空值与 0000-00-00）、120 条公司缺失、25 条金额“未知”，清洗后按“保留可分析字段、剔除无法补全记录”的原则处理，占比 2.3%，可能对月度趋势的极值月份产生轻微影响。</li>
<li>28 条负值（-35 元）与 33 条 350 元封顶值判定为异常/占位值：负值置为缺失，350 元保留但标记 is_outlier，故“异常平均费用”等于 350 元本身，仅用于说明偏移幅度，不代表真实运费水平。</li>
<li>amount 字段无“重量、距离、时效”等解释变量，因此只能讨论费用分布与差异，无法建立计费归因模型；均值与中位数的排序不一致也提示应优先使用中位数描述“典型单票成本”。</li>
<li>“占比”“平均费用”的分母已固定为清洗后 6,195 条与金额有效 6,167 条，若组内改用其他分母（如仅统计日期有效记录），各组占比会有小幅变化，不影响排序结论。</li>
</ul></div>

<h2 class="sec">九、图表清单<span>Chart Inventory</span></h2>
<div class="card"><table class="tbl kv">__TABLE_CHARTS__</table></div>

<footer>
第 2 套 题号 10《快递费用统计系统》· 数据分析与可视化报告　|　共 7 幅图表、6 种图表类型（柱状图、折线图、直方图、环形饼图、热力图、箱线图）<br>
本页面为单文件离线 HTML，图表由 ECharts 5.5 渲染（已内嵌），双击即可在任意浏览器打开，无需联网。<br>
原始数据文件未做任何修改，全部清洗结果由 code/01_clean.py 另行输出。
</footer>
</div>

<script>__ECHARTS__</script>
<script>
var D = __DATA__;
var C1 = '#1f5fbf', C2 = '#e07b39', C3 = '#2f9e8f', GRID = '#e6ecf4', TXT = '#4a5a70';
var baseGrid = {left: 62, right: 66, top: 56, bottom: 64};
function money(v){return v.toLocaleString('zh-CN',{maximumFractionDigits:2});}

/* 图1 公司记录数 + 平均费用 */
(function(){
  var names = D.by_company.map(function(x){return x.company;});
  var cnt = D.by_company.map(function(x){return x.count;});
  var avg = D.by_company.map(function(x){return x.mean;});
  echarts.init(document.getElementById('chart1')).setOption({
    color:[C1,C2],
    tooltip:{trigger:'axis',axisPointer:{type:'shadow'},
      formatter:function(p){return p[0].axisValue+'<br/>'+p.map(function(i){
        return i.marker+i.seriesName+'：'+money(i.value)+(i.seriesName.indexOf('记录数')>=0?' 条':' 元');}).join('<br/>');}},
    legend:{data:['记录数','平均费用'],top:6,textStyle:{color:TXT}},
    grid:baseGrid,
    xAxis:{type:'category',data:names,axisLabel:{color:TXT,interval:0,rotate:18,fontSize:12},
      axisLine:{lineStyle:{color:'#c9d5e6'}},axisTick:{show:false}},
    yAxis:[
      {type:'value',name:'记录数（条）',nameTextStyle:{color:TXT},axisLabel:{color:TXT},
        splitLine:{lineStyle:{color:GRID}}},
      {type:'value',name:'平均费用（元）',nameTextStyle:{color:TXT},min:18,max:27,
        axisLabel:{color:TXT},splitLine:{show:false}}
    ],
    series:[
      {name:'记录数',type:'bar',data:cnt,barMaxWidth:44,
        itemStyle:{borderRadius:[4,4,0,0]},
        label:{show:true,position:'top',color:'#5a6b82',fontSize:11}},
      {name:'平均费用',type:'line',yAxisIndex:1,data:avg,smooth:true,symbol:'circle',symbolSize:9,
        lineStyle:{width:2.6},
        itemStyle:{borderColor:'#fff',borderWidth:1.5},
        emphasis:{scale:1.3}}
    ]
  });
})();

/* 图2 月度记录数 + 费用合计 */
(function(){
  var ms = D.by_month.map(function(x){return x.month;});
  var tot = D.by_month.map(function(x){return x.total;});
  var cnt = D.by_month.map(function(x){return x.count;});
  echarts.init(document.getElementById('chart2')).setOption({
    color:[C1,C2],
    tooltip:{trigger:'axis',formatter:function(p){return p[0].axisValue+'<br/>'+p.map(function(i){
      return i.marker+i.seriesName+'：'+money(i.value)+(i.seriesName==='记录数'?' 条':' 元');}).join('<br/>');}},
    legend:{data:['费用合计','记录数'],top:6,textStyle:{color:TXT}},
    grid:{left:70,right:70,top:56,bottom:70},
    xAxis:{type:'category',data:ms,axisLabel:{color:TXT,rotate:45,fontSize:11},
      axisLine:{lineStyle:{color:'#c9d5e6'}},axisTick:{show:false}},
    yAxis:[
      {type:'value',name:'费用合计（元）',nameTextStyle:{color:TXT},axisLabel:{color:TXT},
        splitLine:{lineStyle:{color:GRID}}},
      {type:'value',name:'记录数（条）',nameTextStyle:{color:TXT},min:150,max:340,
        axisLabel:{color:TXT},splitLine:{show:false}}
    ],
    series:[
      {name:'费用合计',type:'bar',data:tot,barMaxWidth:26,
        itemStyle:{borderRadius:[4,4,0,0]},
        markLine:{silent:true,symbol:'none',
          data:[{type:'average',name:'月均',
            lineStyle:{color:C2,type:'dashed',width:1.2},
            label:{formatter:function(p){
                var s=0;D.by_month.forEach(function(x){s+=x.total;});
                return '月均 '+money(s/D.by_month.length)+' 元';},
              color:C2,position:'insideStartTop',fontSize:11}}]}},
      {name:'记录数',type:'line',yAxisIndex:1,data:cnt,smooth:true,symbol:'circle',symbolSize:8,
        lineStyle:{width:2.6},itemStyle:{borderColor:'#fff',borderWidth:1.5}}
    ]
  });
})();

/* 图3 直方图 */
(function(){
  var hs = D.histogram;
  echarts.init(document.getElementById('chart3')).setOption({
    color:[C3],
    tooltip:{trigger:'axis',axisPointer:{type:'shadow'},
      formatter:function(p){var d=hs[p[0].dataIndex];
        return d.range+' 元<br/>记录数：'+d.count+' 条<br/>占比：'+d.share.toFixed(2)+'%';}},
    grid:{left:64,right:34,top:56,bottom:64},
    xAxis:{type:'category',data:hs.map(function(x){return x.range;}),
      name:'金额区间（元）',nameLocation:'middle',nameGap:42,nameTextStyle:{color:TXT},
      axisLabel:{color:TXT,rotate:30,fontSize:11},axisLine:{lineStyle:{color:'#c9d5e6'}},axisTick:{show:false}},
    yAxis:{type:'value',name:'记录数（条）',nameTextStyle:{color:TXT},
      axisLabel:{color:TXT},splitLine:{lineStyle:{color:GRID}}},
    series:[{type:'bar',data:hs.map(function(x){return x.count;}),barCategoryGap:'12%',
      itemStyle:{color:function(p){return p.dataIndex===10?'#c0392b':C3;},borderRadius:[3,3,0,0]},
      label:{show:true,position:'top',color:'#5a6b82',fontSize:11,
        formatter:function(p){return p.value?p.value:'';}}}]
  });
})();

/* 图4 热力图 */
(function(){
  var cm = D.cross_company_month, mx = 0;
  var data = [];
  cm.companies.forEach(function(co, y){
    cm.months.forEach(function(m, x){
      var v = cm.matrix[y][x];
      if (v > mx) mx = v;
      data.push([x, y, v]);
    });
  });
  echarts.init(document.getElementById('chart4')).setOption({
    tooltip:{formatter:function(p){return cm.months[p.value[0]]+'<br/>'+cm.companies[p.value[1]]+'：'+p.value[2]+' 条';}},
    grid:{left:96,right:76,top:34,bottom:88},
    xAxis:{type:'category',data:cm.months,splitArea:{show:true},
      axisLabel:{color:TXT,rotate:45,fontSize:10.5},axisLine:{lineStyle:{color:'#c9d5e6'}},axisTick:{show:false}},
    yAxis:{type:'category',data:cm.companies,splitArea:{show:true},
      axisLabel:{color:TXT,fontSize:11.5},axisLine:{lineStyle:{color:'#c9d5e6'}},axisTick:{show:false}},
    visualMap:{min:0,max:mx,calculable:true,orient:'vertical',right:6,top:'middle',
      itemWidth:13,itemHeight:150,
      text:['多','少'],textGap:6,textStyle:{color:TXT,fontSize:11},
      inRange:{color:['#eef4fc','#a8c6ee','#5c94d8','#1f5fbf','#12386e']}},
    series:[{type:'heatmap',data:data,
      label:{show:false},
      emphasis:{itemStyle:{borderColor:'#12386e',borderWidth:1.2}},
      itemStyle:{borderColor:'#fff',borderWidth:1}}]
  });
})();

/* 图5 环形饼图 */
(function(){
  echarts.init(document.getElementById('chart5')).setOption({
    color:[C1,C2],
    tooltip:{trigger:'item',formatter:'{b}：{c} 条（{d}%）'},
    legend:{bottom:4,textStyle:{color:TXT}},
    series:[{type:'pie',radius:['46%','70%'],center:['50%','46%'],avoidLabelOverlap:true,
      itemStyle:{borderColor:'#fff',borderWidth:3},
      label:{formatter:'{b}\n{c} 条 · {d}%',color:TXT,fontSize:12.5,lineHeight:19},
      labelLine:{length:16,length2:14},
      data:[{name:'收件',value:D.kpi.recv_records},{name:'寄件',value:D.kpi.send_records}]}]
  });
})();

/* 图6 箱线图 */
(function(){
  var names = Object.keys(D.rule_group.boxplot);
  var box = names.map(function(n){var b=D.rule_group.boxplot[n];
    return [b.min,b.q1,b.median,b.q3,b.max];});
  echarts.init(document.getElementById('chart6')).setOption({
    color:[C1],
    tooltip:{trigger:'item',formatter:function(p){
      if(!Array.isArray(p.value)) return p.name;
      var b=p.value;
      return p.name+'<br/>2% 分位：'+Number(b[0]).toFixed(2)+' 元<br/>Q1：'+Number(b[1]).toFixed(2)+' 元<br/>中位数：'+Number(b[2]).toFixed(2)+
        ' 元<br/>Q3：'+Number(b[3]).toFixed(2)+' 元<br/>98% 分位：'+Number(b[4]).toFixed(2)+' 元';}},
    grid:{left:64,right:34,top:40,bottom:64},
    xAxis:{type:'category',data:names,axisLabel:{color:TXT,interval:0,rotate:18,fontSize:11.5},
      axisLine:{lineStyle:{color:'#c9d5e6'}},axisTick:{show:false}},
    yAxis:{type:'value',name:'费用（元）',nameTextStyle:{color:TXT},min:6,max:38,
      axisLabel:{color:TXT},splitLine:{lineStyle:{color:GRID}}},
    series:[{type:'boxplot',data:box,
      itemStyle:{color:'#dfeafa',borderColor:C1,borderWidth:1.6},
      emphasis:{itemStyle:{color:'#c7dbf7',borderColor:'#12386e'}}}]
  });
})();

/* 图7 异常 vs 正常 */
(function(){
  echarts.init(document.getElementById('chart7')).setOption({
    color:[C2,C1],
    tooltip:{trigger:'axis',formatter:'{b}<br/>平均费用：{c} 元'},
    grid:{left:76,right:40,top:48,bottom:56},
    xAxis:{type:'category',data:['正常记录（6,134 条）','异常记录（61 条）'],
      axisLabel:{color:TXT,fontSize:12.5},axisLine:{lineStyle:{color:'#c9d5e6'}},axisTick:{show:false}},
    yAxis:{type:'value',name:'平均费用（元）',nameTextStyle:{color:TXT},
      axisLabel:{color:TXT},splitLine:{lineStyle:{color:GRID}}},
    series:[{type:'bar',barMaxWidth:96,
      data:[{value:D.rule_outlier.normal_mean,itemStyle:{color:C1,borderRadius:[5,5,0,0]}},
            {value:D.rule_outlier.outlier_mean,itemStyle:{color:C2,borderRadius:[5,5,0,0]}}],
      label:{show:true,position:'top',fontSize:14,fontWeight:'bold',color:'#33445c',
        formatter:function(p){return p.value.toFixed(2)+' 元';}},
      markLine:{silent:true,symbol:'none',lineStyle:{color:'#8193a8',type:'dashed'},
        data:[{yAxis:D.rule_outlier.normal_mean,
          label:{formatter:'正常均值 21.43 元',color:'#8193a8',position:'insideEndTop',fontSize:11}}]}}]
  });
})();

window.addEventListener('resize',function(){
  ['chart1','chart2','chart3','chart4','chart5','chart6','chart7'].forEach(function(id){
    var el=document.getElementById(id); var inst=echarts.getInstanceByDom(el); if(inst) inst.resize();
  });
});
</script>
</body>
</html>
"""

HTML = (HTML.replace('__DATE_START__', s['date_start'])
            .replace('__DATE_END__', s['date_end'])
            .replace('__KPI__', kpi_html)
            .replace('__SCOPE__', scope_rows)
            .replace('__TABLE_COMPANY__', table_company)
            .replace('__TABLE_TYPE__', table_type)
            .replace('__TABLE_CHARTS__', table_charts)
            .replace('__RULES__', rules_html)
            .replace('__CONCL__', concl_html)
            .replace('__DATA__', json.dumps(R, ensure_ascii=False))
            .replace('__ECHARTS__', ECHARTS))

path = os.path.join(BASE, '10_快递费用统计系统_数据分析可视化.html')
open(path, 'w', encoding='utf-8').write(HTML)
print('written:', path, round(os.path.getsize(path) / 1024, 1), 'KB')
print('图表数量:', len(R['charts']))