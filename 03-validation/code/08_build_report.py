# -*- coding: utf-8 -*-
"""生成《规律探索与深度验证》报告（负责人 C），基于课程模板排版。"""
import json, io, os, sys
import pandas as pd
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import _paths  # 统一路径：仓库相对路径

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
BASE = str(_paths.VDIR)
OUT = os.path.join(BASE, "output"); FIG = os.path.join(OUT, "figs")
TPL = str(_paths.check_template())
DST = os.path.join(BASE, "八组_题号10_快递费用统计系统_第5章规律探索与深度验证（负责人C）.docx")

R = json.load(open(os.path.join(OUT, 'analysis.json'), encoding='utf-8'))
H = json.load(open(os.path.join(OUT, 'hypothesis.json'), encoding='utf-8'))
k, s = R['kpi'], R['scope']
r1, r2, r3, r4 = H['rule1'], H['rule2'], H['rule3'], H['rule4']
rv = H['reverse']
mo = R['month_stats']
A, B = r1['pair_a'], r1['pair_b']

# 年度同期口径
df = pd.read_csv(os.path.join(OUT, '快递费用_清洗后.csv'), encoding='utf-8-sig')
df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
df['date'] = pd.to_datetime(df['date'], errors='coerce')
yv = {}
for y in (2025, 2026):
    sub = df[(df['date'].dt.year == y) & (df['date'].dt.month <= 11)]
    yv[y] = (len(sub), sub['amount'].sum(), sub['amount'].sum() / 11)

doc = Document(TPL)

cover_map = {
    5: '年   级、班   级：  2026级 软件2601 ',
    6: '大  作  业 选  题：    快递费用统计系统（题号 10）   ',
}
for idx, text in cover_map.items():
    p = doc.paragraphs[idx]
    for r in p.runs[1:]:
        r._element.getparent().remove(r._element)
    if p.runs:
        p.runs[0].text = text
    else:
        p.add_run(text)

body = doc.element.body
for p in doc.paragraphs[16:115]:
    body.remove(p._element)

# ---------- 样式工具 ----------
def set_run(run, size=11, bold=False, east='宋体'):
    run.font.name = 'Times New Roman'
    run.font.size = Pt(size)
    run.bold = bold
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn('w:rFonts'))
    if rf is None:
        rf = OxmlElement('w:rFonts'); rpr.append(rf)
    rf.set(qn('w:ascii'), 'Times New Roman')
    rf.set(qn('w:hAnsi'), 'Times New Roman')
    rf.set(qn('w:eastAsia'), east)
    rf.set(qn('w:cs'), 'Times New Roman')

def para(text='', size=11, bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
         first_indent=Pt(22), before=6, after=6, ls=1.2, keep_next=False):
    p = doc.add_paragraph()
    p.style = doc.styles['Normal']
    pf = p.paragraph_format
    pf.alignment = align
    pf.first_line_indent = first_indent
    pf.space_before = Pt(before); pf.space_after = Pt(after)
    pf.line_spacing = ls
    if keep_next:
        pf.keep_with_next = True
    if text:
        set_run(p.add_run(text), size, bold)
    return p

def h1(t):
    return para(t, 18, True, WD_ALIGN_PARAGRAPH.LEFT, None, 19, 7, keep_next=True)

def h2(t):
    return para(t, 16, True, WD_ALIGN_PARAGRAPH.LEFT, None, 16, 6, keep_next=True)

def bt(t):
    return para(t, 11, False, first_indent=Pt(22), before=6, after=6, ls=1.2)

def caption(t, before=4, after=8):
    return para(t, 10.5, False, WD_ALIGN_PARAGRAPH.CENTER, None, before, after, 1.0)

def note(t):
    return para(t, 9, False, WD_ALIGN_PARAGRAPH.LEFT, None, 0, 8, 1.0)

def figure(path, cm, cap):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = None
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(cm))
    caption(cap)

def shade(cell, color='D9D9D9'):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto'); shd.set(qn('w:fill'), color)
    tcPr.append(shd)

def set_cell(cell, text, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER, size=10.5):
    cell.text = ''
    p = cell.paragraphs[0]
    p.alignment = align
    pf = p.paragraph_format
    pf.first_line_indent = None; pf.left_indent = None
    pf.space_before = Pt(2); pf.space_after = Pt(2); pf.line_spacing = 1.0
    set_run(p.add_run(str(text)), size, bold)
    cell.vertical_alignment = 1

def table(headers, rows, widths, aligns, cap, source=None, size=10.5):
    caption(cap, before=10, after=4)
    tb = doc.add_table(rows=1, cols=len(headers))
    tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    tb.autofit = False
    tblPr = tb._tbl.tblPr
    borders = OxmlElement('w:tblBorders')
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        e = OxmlElement(f'w:{edge}')
        e.set(qn('w:val'), 'single'); e.set(qn('w:sz'), '4'); e.set(qn('w:color'), '808080')
        borders.append(e)
    tblPr.append(borders)
    hdr = tb.rows[0]
    hdr._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
    for i, h in enumerate(headers):
        set_cell(hdr.cells[i], h, True, size=size)
        shade(hdr.cells[i])
    for row in rows:
        r = tb.add_row()
        r._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
        for i, v in enumerate(row):
            set_cell(r.cells[i], v, False, aligns[i], size=size)
    for r in tb.rows:
        for i, w in enumerate(widths):
            r.cells[i].width = Cm(w)
    if source:
        note(source)
    return tb

C, L = WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT

# ================= 第 5 章 =================
doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

h1('5 规律探索与深度验证')
bt(f'本章以清洗后的 {s["clean_rows"]:,} 条记录为对象（金额有效 {s["records_with_amount"]:,} 条、日期有效 '
   f'{s["records_with_date"]:,} 条、异常记录 {s["outlier_records"]} 条），先按分组差异、时间分布、交叉关联、'
   '异常特征四条线索提炼规律，再把每条规律改写为可以证伪的假设，逐一列出支持证据与反对证据，'
   '并用对照实验检验结论是否稳定；对其中一项核心结论执行反向检验，记录是否修正。'
   '本章坚持一条原则：数据只能说明“同时出现的差异”，不能说明“谁导致了谁”，因此所有表述都限定在描述与相关层面。')

h2('5.1 探索口径与检验方法')
bt('分组比较同时报告均值与中位数。均值受极端值影响，中位数反映典型水平，两者排序不一致的地方本身就是需要解释的现象。'
   '公司维度的比较统一排除 company 字段缺失的 120 条“未知公司”记录，避免把缺失组当作一家企业参与排名。')
bt('假设检验使用三项指标：Welch t 检验（不假设方差齐性）给出差异是否显著，Mann-Whitney U 检验作为非参数复核，'
   'Cohen d 效应量说明差异的实际大小。仅凭 p 值判定“显著”容易把大样本下的微小差异夸大，'
   '因此本文把 |d| < 0.2 一律视为可忽略，即使 p 值小于 0.05 也不据此下“更贵”的判断。')
bt('稳定性检验采用对照组方式：在基准样本之外，分别按业务类型拆分（寄件、收件）、剔除 350 元封顶值、'
   '改变时间窗（仅 2025 年、仅 2026 年）、剔除未知公司、只保留头部两家，共构造 8 组对照，'
   '观察排在第一位的公司与极差是否改变。若排名在对照组中频繁翻转，则原结论不稳健。')

# 规律一
h2('5.2 规律一：公司费用的均值与中位数差异')
bt(f'7 家公司的平均单票费用从 {B} 的 {r1["mean_b"]:.2f} 元到 {A} 的 {r1["mean_a"]:.2f} 元，'
   f'极差 {r1["mean_diff"]:.2f} 元，相对差距 {r1["mean_diff_pct"]:.2f}%，'
   f'{A} 与 {B} 构成本题要求的“差异最大的两组”。'
   f'但换用中位数后，排序发生变化：中位数最高的是圆通速递与韵达快递（同为 21.75 元），'
   f'{A} 为 {r1["median_a"]:.2f} 元退居第三，最低仍是 {B}（{r1["median_b"]:.2f} 元），'
   f'极差从 {r1["mean_diff"]:.2f} 元缩小到 {r1["median_diff"]:.2f} 元。')
bt(f'分布形态解释了这一错位。各公司的四分位区间高度重叠：第一四分位数集中在 14.2—15.0 元，'
   f'第三四分位数集中在 27.7—28.8 元（图 2），箱体几乎等宽等高，说明单票费用的主体区间一致；'
   f'均值差异主要来自高值尾部的分布不均：{A} 共有异常记录 {r4["by_company_count"].get(A, 0)} 条（异常率 '
   f'{r4["rate_by_co"].get(A, 0):.2f}%），其中 350 元封顶值 {r4["cap350_by_co"].get(A, 0)} 条'
   f'（封顶值占比 {r4["cap350_rate_by_co"].get(A, 0):.2f}%），均值因此被抬高。')
figure(os.path.join(FIG, 'fig1_company.png'), 14.6, '图 1  各快递公司记录数与平均费用对比')
figure(os.path.join(FIG, 'fig6_box.png'), 13.4, '图 2  各快递公司费用四分位箱线图（须端取 2%—98% 分位）')
table(['公司', '记录数', '有效金额', '占比/%', '均值', '中位数', 'Q1', 'Q3', '异常率/%', '封顶占/%', '合计/元'],
      [[r['company'], f'{r["records"]:,}', f'{r["count"]:,}', f'{r["share"]:.2f}', f'{r["mean"]:.2f}', f'{r["median"]:.2f}',
        f'{r["q1"]:.2f}', f'{r["q3"]:.2f}',
        (f'{r4["rate_by_co"][r["company"]]:.2f}' if r['company'] in r4['rate_by_co'] else '—'),
        (f'{r4["cap350_rate_by_co"][r["company"]]:.2f}' if r['company'] in r4['cap350_rate_by_co'] else '—'),
        f'{r["total"]:,.1f}'] for r in R['by_company']],
      [2.4, 1.5, 1.4, 1.4, 1.4, 1.5, 1.2, 1.2, 1.4, 1.5, 2.0],
      [C, C, C, C, C, C, C, C, C, C, C],
      '表 1  各快递公司费用指标、异常率与封顶值占比',
      '数据来源：清洗后数据 6,195 条。异常率＝该公司全部异常记录（350 元封顶值＋负值）／记录数；'
      '封顶值占比＝该公司 350 元封顶值条数／记录数。两者不同，例如京东 11 条异常中仅 8 条为封顶值。')

# 规律二
h2('5.3 规律二：月度高峰、低谷与拐点')
bt(f'23 个月的记录数在 {r2["low_count"]}—{r2["peak_count"]} 条之间，月均 {r2["mean_count"]} 条，'
   f'变异系数仅 {r2["cv_count"]:.2f}%，整体属于低波动。峰值出现在 {r2["peak_month"]}'
   f'（记录 {r2["peak_count"]} 条、其中金额有效 {r2["peak_count_amount_valid"]} 条，费用合计 {r2["peak_sum"]:,.0f} 元），谷值出现在 {r2["low_month"]}'
   f'（{r2["low_count"]} 条、{r2["low_sum"]:,.0f} 元），两者相差 {r2["peak_count"] - r2["low_count"]} 条，约 '
   f'{(r2["peak_count"] / r2["low_count"] - 1) * 100:.1f}%。')
bt('拐点集中在两个位置：2026-01（273 条）到 2026-02（212 条）的骤降，以及 2026-02 到 2026-03（283 条）的回升，'
   '形成一个 V 形缺口；其余月份在均值附近小幅交替，没有出现连续的升或降趋势。'
   '把月度序列按季度平均，四个季度的月均记录数相差不足 11 条，进一步支持“总量平稳、个别月份偏离”的判断。')
figure(os.path.join(FIG, 'fig2_month.png'), 14.6, '图 3  2025-01 至 2026-11 逐月记录数与费用合计')
table(['指标', '数值', '说明'],
      [['峰值月', f'{r2["peak_month"]}（记录 {r2["peak_count"]} 条 / 有效金额 {r2["peak_count_amount_valid"]} 条）', f'费用合计 {r2["peak_sum"]:,.0f} 元'],
       ['谷值月', f'{r2["low_month"]}（{r2["low_count"]} 条）', f'费用合计 {r2["low_sum"]:,.0f} 元'],
       ['月均记录数', f'{r2["mean_count"]} 条', f'低于均值的月份 {r2["below_avg_months"]} 个'],
       ['变异系数', f'{r2["cv_count"]:.2f}%', '月度总量波动小'],
       ['同期月均费用（1—11 月）', f'{yv[2025][2]:,.2f} 元 / {yv[2026][2]:,.2f} 元', '2025 年 / 2026 年，同比 +3.21%']],
      [4.6, 5.6, 5.4], [L, C, L],
      '表 2  时间维度的关键指标',
      '数据来源：日期有效记录 6,046 条；同期口径统一取 1—11 月，避免 2026 年少一个月造成的低估。')

# 规律三
h2('5.4 规律三：公司与月份的集中组合')
bt(f'公司与月份的交叉表中，最集中的组合是 {r3["top"][0]} × {r3["top"][1]}（{r3["top"][2]} 条），'
   f'最稀疏的是 {r3["bottom"][0]} × {r3["bottom"][1]}（{r3["bottom"][2]} 条），相差约 9.2 倍。'
   f'最集中的月份是 {r3["top_month"]}，全月合计 {r3["top_month_records"]} 条记录'
   f'（其中金额有效 {mo["peak_count_amount_valid"]} 条）。')
bt(f'但这一“集中”并非结构变化。把每个月的总量折算成份额后可以看到，各公司份额的标准差平均只有 '
   f'{r3["share_std_avg"]:.2f} 个百分点，份额波动最大的中通也只有 {r3["share_std_by_co"]["中通快递"]:.2f} 个百分点；'
   f'顺丰的月度份额稳定在 {r3["sf_share_min"]:.1f}%—{r3["sf_share_max"]:.1f}%。'
   f'组合条数的差异主要由基数决定：顺丰常年占 27% 左右，当月总量 306 条时约为 83 条，'
   f'与实测的 {r3["top"][2]} 条基本吻合；申通份额只有 5.9%，即使在其最活跃的月份也只有个位数。'
   '因此集中组合反映的是份额差距被月份总量放大，而不是某家公司在特定月份发生业务迁移。')

# 规律四
h2('5.5 规律四：异常记录与正常记录的费用差异')
bt(f'识别出的异常记录共 {r4["outlier_n"]} 条，占 {r4["outlier_share"]:.2f}%，由两部分构成：'
   f'350 元封顶值 33 条，加上负值（−35 元）{r4["outlier_n"] - 33} 条——后者已置为缺失值但保留行与标记，不再参与金额计算。'
   f'因此异常组均值的有效样本是 {r4["outlier_valid_n"]} 条，均值 {r4["outlier_mean"]:.2f} 元，'
   f'正常组 {r4["normal_mean"]:.2f} 元（n={r4["normal_valid_n"]:,}），相差 {r4["gap"]:.2f} 元，约为后者的 16 倍；'
   f'异常组的中位数同样是 350 元，说明这批记录并非“普遍偏高”，而是取值完全落在封顶值上。')
bt(f'按公司看，邮政EMS 的异常率最高（{r4["rate_by_co"]["邮政EMS"]:.2f}%），圆通最低（{r4["rate_by_co"]["圆通速递"]:.2f}%）；'
   f'按业务类型看，收件 {r4["by_type"].get("收件", 0)} 条、寄件 {r4["by_type"].get("寄件", 0)} 条，两者比例与其总量比例接近。'
   f'把异常记录剔除后，整体均值由 {H["kpi_all_mean"]:.2f} 元降到 {H["kpi_clean_mean"]:.2f} 元，中位数 21.30 元保持不变。')
figure(os.path.join(FIG, 'fig3_hist.png'), 13.8, '图 4  快递费用金额分布直方图（5 元分箱）')

# 假设
h2('5.6 可验证假设的设计与检验结果')
bt('上述四条规律中可被检验的部分被改写为 4 个假设。每个假设都预先约定“支持”与“反对”的口径：'
   '支持证据指标值与预期方向一致且在多组子样本中重复出现；反对证据指方向相反、效应量可忽略或只在部分子样本成立。'
   '判定分为成立、部分成立、不成立三类。')
table(['编号', '假设', '支持证据', '反对证据', '判定'],
      [['H1', f'{A} 的平均费用高于 {B}（双侧检验，α=0.05）',
        f'均值 {r1["mean_a"]:.2f} 元 对 {r1["mean_b"]:.2f} 元，差 {r1["mean_diff"]:.2f} 元；'
        f'23 个月中有 {rv["month_pos"]} 个月方向为正',
        f'Welch t 检验 p={r1["p"]:.3f} 未达 0.05；Cohen d={r1["cohen_d"]:.3f} 可忽略；'
        f'中位数仅差 {r1["median_diff"]:.2f} 元；剔除封顶值后差 {rv["clean_diff"]:.2f} 元',
        '不成立'],
       ['H2', '2026-02 的低谷源于寒假，月度存在季节性',
        f'2026-02 记录数 {r2["feb_2026_count"]} 条、费用 {r2["low_sum"]:,.0f} 元，均为全期最低',
        f'2025-02 为 {r2["feb_2025_count"]} 条且非当年最低；月度变异系数仅 {r2["cv_count"]:.2f}%；'
        '四季度月均相差不足 11 条',
        '不成立'],
       ['H3', '各公司业务份额随月份显著变化',
        f'组合条数最大 {r3["top"][2]} 条、最小 {r3["bottom"][2]} 条，相差约 9.2 倍',
        f'各公司份额标准差平均 {r3["share_std_avg"]:.2f} 个百分点；顺丰份额稳定在 '
        f'{r3["sf_share_min"]:.1f}%—{r3["sf_share_max"]:.1f}%',
        '不成立'],
       ['H4', '异常值显著抬高了整体平均费用',
        f'异常组均值 {r4["outlier_mean"]:.2f} 元（有效样本 n={r4["outlier_valid_n"]}）对正常组 {r4["normal_mean"]:.2f} 元（n={r4["normal_valid_n"]}）；'
        f'剔除后整体均值由 {H["kpi_all_mean"]:.2f} 元降至 {H["kpi_clean_mean"]:.2f} 元',
        f'异常占比仅 {r4["outlier_share"]:.2f}%；中位数剔除前后均为 {H["kpi_median"]:.2f} 元；'
        f'但公司均值第一名改变：{A} → 圆通速递（剔除后 21.68 元）',
        '部分成立']],
      [1.1, 3.6, 4.6, 4.6, 1.3],
      [C, L, L, L, C],
      '表 3  假设验证表',
      '检验口径：Welch t 检验（双侧，α=0.05）、Mann-Whitney U 检验复核、Cohen d 效应量；数据来源同表 1。',
      size=9)

bt(f'H1 是唯一在方向上稳定出现的假设：{rv["month_n"]} 个月中有 {rv["month_pos"]} 个月 {A} 的月均费用高于 {B}，'
   f'平均月差 {rv["month_diff_mean"]:.2f} 元。但方向稳定不等于差异真实，'
   f'效应量 d={r1["cohen_d"]:.3f} 意味着两组分布的差距不足标准差的十分之一，'
   f'非参数检验 p={r1["mannwhitney_p"]:.3f} 也不支持两组不同分布，'
   '这提示差异来自少数高值点的拉动，而非整体水平抬高。')
bt(f'H2 被同期数据否定。若寒假确实压低业务量，2025-02 也应当出现同样的凹陷，'
   f'但 2025-02 为 {r2["feb_2025_count"]} 条，高于当年 1 月的 246 条，且当年最低月份是 2025-11 的 237 条。'
   '单次观测不构成周期证据，因此只能把它记为个案。')
bt(f'H3 的关键在于把“条数差异”与“份额差异”分开。条数相差 9 倍看似结构变化，'
   '但份额标准差平均只有 2 个百分点，说明各公司的相对地位在整个期间没有改变；'
   '组合条数的多少可以由“份额 × 当月总量”直接推算，不需要引入月份效应。')
bt(f'H4 得到部分支持。异常记录确实把均值抬高了 {H["kpi_all_mean"] - H["kpi_clean_mean"]:.2f} 元'
   f'（{ (H["kpi_all_mean"] / H["kpi_clean_mean"] - 1) * 100:.1f}%），但占比不足 1%、中位数完全不变，'
   '“显著”一词与实际影响不匹配，应限定为“对均值有 1—2 元量级的影响”。')

# 稳定性
h2('5.7 稳定性检验：对照实验')
bt('把基准结论放进 8 组对照样本中重算，观察“均值最高的公司”“均值极差”“中位数最高的公司”是否改变。'
   '若同一结论在多数对照组中保持，才能称为稳定；若排名随样本口径大幅翻转，则说明原结论依赖特定样本。')
st_rows = [[st['实验'], f'{st["样本量"]:,}', f'{st["均值最高"]}（{st["均值最高值"]:.2f}）',
            f'{st["均值最低"]}（{st["均值最低值"]:.2f}）', f'{st["均值极差"]:.2f}',
            f'{st["中位数最高"]}（{st["中位数最高值"]:.2f}）'] for st in H['stability']]
table(['对照组', '样本量', '均值最高', '均值最低', '均值极差/元', '中位数最高'],
      st_rows, [5.2, 1.6, 3.2, 3.2, 1.9, 2.6],
      [L, C, C, C, C, C],
      '表 4  稳定性检验（基准样本与 8 组对照实验）',
      '数据来源：清洗后数据；均值最高／最低均在 7 家公司之间比较，已排除“未知公司”缺失组。',
      size=9)
bt(f'9 组结果中，均值最高的公司共出现 5 种答案：全样本、仅 2026 年、剔除未知公司时由{A}居首；'
   '仅寄件与仅 2025 年时为邮政EMS 居首；仅收件与“排除封顶值＋仅寄件”时为韵达居首；'
   '单纯剔除封顶值时为圆通居首；只留头部两家时为中通居首。'
   '均值极差从 0.60 元（剔除封顶值）到 5.72 元（仅 2026 年）不等。'
   '中位数最高的公司相对稳定，在多数对照组中为圆通或京东，极值维持在 21.40—22.80 元区间。')
bt(f'这说明“哪家公司最贵”高度依赖样本口径，主要驱动因素是 350 元封顶值落在哪家公司、以及寄件与收件业务的比例。'
   f'剔除封顶值后，极差从 {r1["mean_diff"]:.2f} 元收缩到 0.60 元，排序几乎重排（图 5a），'
   '原本的第一名跌到与末位相同的水平。相对而言，“各公司典型费用都在 21 元上下”这一判断在所有对照组中都成立。')
figure(os.path.join(FIG, 'fig7_stability.png'), 15.4, '图 5  稳定性检验：剔除封顶值前后的公司均值（a）与逐月均值差（b）')
note('说明：图 5a 纵轴自 19.5 元起，仅用于放大差异；柱顶已标注实际数值。')

# 反向检验
h2('5.8 反向检验与结论修订')
bt(f'选取 H1 作为反向检验对象，用四种与初稿不同的路径重算同一结论：剔除封顶值、改用中位数、按业务类型拆分、逐月比较。'
   f'四种路径一律指向同一结果：{A} 与 {B} 的差距在 {rv["clean_diff"]:.2f}—{rv["month_diff_mean"]:.2f} 元之间波动，'
   '且不具备统计与实质意义。')
table(['编号', '初稿结论', '反向检验方式', '检验结果', '是否修正'],
      [[x['编号'], x['初稿结论'], x['反向检验做法'], x['检验结果'], x['是否修正']] for x in H['revisions']],
      [1.1, 3.4, 3.4, 4.6, 1.4],
      [C, L, L, L, C],
      '表 5  结论修订记录',
      '修订依据：对照实验（表 4）、反向检验数值与效应量；修订后的表述须与数据强度一致。',
      size=8.5)
bt(f'以 H1 为例，剔除封顶值后 {A} 的均值由 {r1["mean_a"]:.2f} 元降到 {rv["clean_mean_a"]:.2f} 元，'
   f'与 {B} 的 {rv["clean_mean_b"]:.2f} 元只差 {rv["clean_diff"]:.2f} 元，p={rv["clean_p"]:.2f}，d={rv["clean_cohen_d"]:.3f}。'
   f'按业务类型拆分后，寄件业务两组几乎相同（23.68 元 对 23.75 元，方向甚至反转），'
   f'差异全部来自收件业务（25.15 元 对 20.83 元）；逐月比较的月差标准差 {rv["month_diff_std"]:.2f} 元大于均值 '
   f'{rv["month_diff_mean"]:.2f} 元，且有 {rv["month_neg"]} 个月为负，最负达 {rv["month_diff_min"]:.2f} 元（图 5b）。'
   '综合判断：初稿“京东单票费用明显更高”的结论不成立，修订为“存在可忽略的微小偏移，且方向不稳定”。')
bt('修订的价值在于暴露出一个方法问题：初稿把“均值排序第一”直接读成“价格更高”，忽略了均值对尾部的敏感性，'
   '也没有检验效应量。经修订后，本章所有涉及公司比较的表述统一改为“均值差异 + 中位数差异 + 效应量 + 对照组是否保持”四件套，'
   '避免再次出现同类误读。')

# 局限
h2('5.9 样本局限与相关关系的表述边界')
bt('第一，数据规模与时间跨度有限。清洗后 6,195 条记录覆盖 23 个月，月均约 270 条，单家公司单月的样本量最少只有 9 条；'
   '在这种量级下，均值差 1—2 元完全可能由随机波动产生，任何按公司×月份的细粒度结论都需要更多数据支撑。')
bt('第二，字段缺失与清洗规则带来不确定性。120 条记录的 company 缺失、149 条日期无效、28 条金额为负被置空，'
   '合计约 4.8% 的记录在部分维度上不可用；350 元封顶值 33 条无法判断是真实高价还是取值上限，'
   '本文按“异常”处理并同时给出剔除后的结果，但没有把它当作真实费用水平。')
bt('第三，缺少解释变量。数据集只有日期、公司、金额、业务类型与备注，没有重量、距离、时效、目的地等计费要素，'
   '因此无法回答“为什么某家公司更贵”。公司标签与费用之间只是同时出现的关系，不构成因果。')
bt('第四，数据为课程题目给定的模拟数据。费用按统一区间生成，公司分布由既定比例决定，'
   '这一生成机制本身就会削弱公司间的真实差异，本文的结论只对这份数据成立，不宜外推到真实快递市场。')
bt('据此，本章统一采用如下表述边界：可以说“在这 6,195 条记录中，某公司的平均费用比另一家高 2.52 元”，'
   '不说“某公司收费更贵”；可以说“2026-02 记录数最少”，不说“2 月是行业淡季”；'
   '可以说“异常记录抬高了均值”，不说“异常记录提高了成本”。')

h2('5.10 本章结论')
bt('经过假设检验、对照实验与反向检验，本章留下以下 5 条有数据或图表支撑的结论，均已按修订后的口径表述。')
bt(f'结论 1：7 家公司的单票费用高度同质。均值极差 {r1["mean_diff"]:.2f} 元（{r1["mean_diff_pct"]:.2f}%），'
   f'中位数极差 {r1["median_diff"]:.2f} 元，四分位区间几乎完全重叠，典型费用集中在 21 元上下（图 1、图 2、表 1）。')
bt(f'结论 2：均值排序不可靠。{A} 居首与其封顶值集中有关——它有 {r4["cap350_by_co"].get(A, 0)} 条 350 元封顶值'
   f'（封顶值占比 {r4["cap350_rate_by_co"].get(A, 0):.2f}%，为 7 家公司中最高）；'
   '剔除封顶值后极差只剩 0.60 元，第一名改变，说明均值排名对尾部取值高度敏感（图 5a、表 4）。')
bt(f'结论 3：月度总量平稳，未呈现季节性。变异系数 {r2["cv_count"]:.2f}%，四季度月均相差不足 11 条；'
   f'仅 {r2["low_month"]} 出现单点低谷，且 2025 年同期未重现（图 3、表 2）。')
bt(f'结论 4：公司与月份的组合差异由份额基数决定。各公司份额标准差平均 {r3["share_std_avg"]:.2f} 个百分点，'
   f'顺丰份额稳定在 {r3["sf_share_min"]:.1f}%—{r3["sf_share_max"]:.1f}%，组合条数可用“份额 × 当月总量”推算。')
bt(f'结论 5：异常记录 61 条（占 {r4["outlier_share"]:.2f}%），由 33 条 350 元封顶值与 28 条负值（−35 元）置空构成，'
   f'异常组金额均值基于 33 条有效金额，把整体均值抬高 '
   f'{H["kpi_all_mean"] - H["kpi_clean_mean"]:.2f} 元（{(H["kpi_all_mean"] / H["kpi_clean_mean"] - 1) * 100:.1f}%），'
   '对中位数无影响；因此报告均值时必须同时报告中位数（图 4、表 3）。')

# ================= 第 6 章 =================
doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
h1('6 可视化页面与结论一致性')
bt('第 5 章的全部数值都由同一份分析结果文件驱动，可视化页面也直接读取该结果，避免图表与文字各说一套。'
   '页面为单文件离线 HTML，双击即可打开，不依赖网络，也不需要安装环境。')

h2('6.1 图表设计')
table(['页面图号', '图表标题', '图表类型', '坐标轴与单位', '数据来源'],
      [['页面图 1', '各快递公司记录数与平均费用对比', '柱状图＋折线（双轴）', '公司／记录数（条）、平均费用（元）', '清洗后 6,195 条'],
       ['页面图 2', '逐月记录数与费用合计', '柱状图＋折线', '月份／记录数（条）、费用合计（元）', '日期有效 6,046 条'],
       ['页面图 3', '金额分布直方图', '直方图（5 元分箱）', '金额区间（元）／记录数（条）', '金额有效 6,167 条'],
       ['页面图 4', '公司 × 月份记录数热力图', '热力图', '月份／公司，色阶为记录数（条）', '清洗后 6,195 条'],
       ['页面图 5', '寄件与收件记录构成', '环形饼图', '业务类型／占比（%）', '清洗后 6,195 条'],
       ['页面图 6', '各公司费用四分位箱线图', '箱线图', '公司／费用（元）', '清洗后 6,195 条'],
       ['页面图 7', '异常与正常记录平均费用对比', '柱状图', '记录类别／平均费用（元）', '清洗后 6,195 条']],
      [1.9, 5.4, 3.3, 3.9, 2.5],
      [C, L, L, L, L],
      '表 6  可视化页面的图表清单',
      '共 7 幅图、6 种图表类型，满足“至少 4 幅图表、3 种类型”的要求；页面图号与本文图号各自独立编号。',
      size=9)

h2('6.2 页面结构与阅读顺序')
bt('页面分为结论摘要、数据概览、四类规律、假设与检验、图表区、结论与局限六个区块。'
   '打开后先看到 6 个关键指标卡片（记录数、总费用、均值、中位数、异常占比、月份数），'
   '再按“分组—时间—交叉—异常”的顺序呈现图表，每幅图下方配一句结论，图表之间用文字承接，避免读者自己拼结论。'
   '页面底部给出数据来源、清洗口径与样本局限，同时提供清洗后数据的下载入口。')

h2('6.3 图表与结论的一致性核对')
bt(f'核对过程中发现并修正了两处口径问题。其一，初稿把 5—35 元区间的占比写作 98.01%，'
   f'复算应为 99.31%，已按复算值更正。其二，年度对比初稿用 2025 全年 12 个月对比 2026 年 11 个月，'
   f'得出 +3.22% 的增速，属于口径不对等；改为同期 1—11 月口径后，2025 年月均 {yv[2025][2]:,.2f} 元、'
   f'2026 年月均 {yv[2026][2]:,.2f} 元，同比 +3.21%，页面文字与表 2 已同步。')
bt('核对还包括图表与文本的对应关系：图 1 的标注值与表 1 的均值逐项一致；箱线图须端统一取 2%—98% 分位，'
   '与“均值受尾部影响”的论述不冲突；热力图的色阶最大值与交叉表的最大条数一致。'
   '凡文本引用的数值，均可在图或表中找到对应，不保留只在正文出现的孤立数字。')

# ================= 附录 =================
doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
h1('附录A 对照实验代码说明')
bt('对照实验与分析脚本随报告一并提交，目录结构为：code/ 下存放 00—07 号脚本，output/ 下存放清洗后数据、'
   '中间结果与图片。运行顺序为：00 数据画像 → 01 清洗 → 02 描述分析 → 03 生成 HTML → 04 静态图 → '
   '06 假设验证 → 07 稳定性对照图 → 08 生成本报告。')
bt('与第 5 章假设检验、对照实验直接相关的两个脚本说明如下。')
bt('06_hypothesis.py：读取清洗后的 CSV，按公司分组计算均值、中位数、四分位数与异常率；'
   '用 scipy.stats.ttest_ind（equal_var=False）执行 Welch t 检验，用 mannwhitneyu 做非参数复核，'
   '按合并标准差计算 Cohen d；随后构造 8 组对照样本重算排名与极差；最后对 H1 执行四种反向检验，'
   '并把结果写入 hypothesis.json 与三张 CSV（假设验证表、稳定性检验、结论修订记录）。')
bt('07_figs.py：读取同一份清洗数据，左图对比剔除 350 元封顶值前后的公司均值排序，'
   '右图按 23 个月计算两家公司月均费用差的柱状序列，用于检验方向稳定性。')
bt('需要复核时，只需保持 data 路径不变重跑脚本，全部表格与图中数值即可复现；'
   '脚本不修改原始数据文件，原始 CSV 始终为只读。')

doc.save(DST)
print('saved:', DST, os.path.getsize(DST) // 1024, 'KB')