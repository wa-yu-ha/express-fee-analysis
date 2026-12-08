# 03-validation · 成员 C：规律探索与深度验证

对应任务 **#3**，分支 `task/c-validation`。本目录存放成员 C 的全部代码、过程记录、输出与报告，供下游审核与组长复核。

**本次为 PR #6 退回后的整改版**，针对组长提出的三条意见逐条修改，整改对照见第五、六节，复跑证据见 `docs/复跑证据.md`。

## 一、本目录做了什么

1. 从 `data/raw/10_快递费用统计系统.csv`（只读，未改动）出发，完成数据画像与清洗，得到 6,195 条分析用数据。
2. 按四条线索提炼规律：公司费用均值与中位数、月度高峰低谷、公司与月份交叉、异常与正常记录差异。
3. 把规律改写为 4 个可证伪假设，给出支持证据、反对证据与判定（Welch t、Mann-Whitney U、Cohen d）。
4. 用 8 组对照实验（E0—E3d）检验稳定性，并对 H1 执行 4 条路径的反向检验，记录结论修订过程。
5. 说明样本局限，全文不把相关关系写成因果关系。

## 二、主要结论（修订后口径）

| 编号 | 结论 | 支撑材料 |
|---|---|---|
| 1 | 7 家公司单票费用高度同质：均值极差 2.52 元（11.48%），中位数极差 1.45 元，四分位区间几乎完全重叠 | `output/analysis.json`、`output/figs/fig1_company.png`、`fig6_box.png` |
| 2 | 均值排序不稳健：剔除 350 元封顶值后极差降到 0.60 元，均值最高的公司由京东变为圆通（21.68 元） | `output/稳定性检验.csv`、`output/figs/fig7_stability.png` |
| 3 | 月度总量平稳（变异系数 7.93%），仅 2026-02 出现单点低谷（212 条），2025 年同期未重现，不构成季节性 | `output/analysis.json`、`output/figs/fig2_month.png` |
| 4 | 公司与月份的组合差异由份额基数决定，各公司份额标准差平均 2.11 个百分点 | `output/analysis.json` |
| 5 | 异常记录 61 条占 0.98%，其中 350 元封顶 33 条、负值 28 条（已置空）；异常组均值 350.00 元（有效样本 n=33）把整体均值抬高 1.76 元，中位数不受影响 | `output/假设验证表.csv`、`output/figs/fig3_hist.png` |

假设判定：H1 **不成立**（双侧 p=0.0913，0.05 水平未达显著，按探索性比较表述）、H2 不成立、H3 不成立、H4 部分成立。

## 三、目录结构

```
03-validation/
  code/
    _paths.py           统一路径（仓库相对路径，可用 --raw/--template 或环境变量覆盖）
    00_profile.py       原始数据质量画像（只读）
    00b_check.py        补充核查（日期越界、金额异常样式、id 重复）
    01_clean.py         清洗 → 清洗后 CSV、逐条清洗日志、前后对照、摘要
    02_analyze.py       描述分析 → analysis.json（图表与文字的唯数据源）
    03_build_html.py    离线 HTML（附加成果，供 04-dashboard 参考）
    04_figs.py          报告静态图（fig1/fig2/fig3/fig6）
    06_hypothesis.py    假设检验 + 8 组对照 + 反向检验 → hypothesis.json 与 3 张 CSV
    07_figs.py          稳定性对照图 fig7
    08_build_report.py  生成第 5 章报告 Word
  output/               全部分析产物 + figs/
  assets/echarts.min.js ECharts 5.5.0（离线 HTML 的内嵌依赖，随仓库提供）
  report/templates/报告书模板.docx   课程发放的报告书模板副本
  docs/                 运行记录、复跑证据、自主判断与质疑、AI 使用说明、上下游交接
```

## 四、如何从零复跑

前置：Python 3.10+，依赖 `pandas numpy scipy matplotlib python-docx`（实测 pandas 3.1.2、numpy 2.x、scipy 1.18.1、matplotlib 3.11.2、python-docx 1.2.0）。

**不需要额外准备 ECharts**：`03_build_html.py` 默认读取仓库内的 `03-validation/assets/echarts.min.js`（版本 5.5.0，已随本 PR 提交，约 1.0 MB）。若该文件缺失或要换版本，可执行：

```bash
# 只在该文件缺失时才需要；放到 03-validation/assets/ 下即可
curl -L -o 03-validation/assets/echarts.min.js https://cdn.jsdelivr.net/npm/echarts@5.5.0/dist/echarts.min.js
```

也可用 `--echarts <路径>` 或环境变量 `ECHARTS_JS` 指向其他位置的副本；找不到文件时脚本会直接给出提示与下载地址，不会静默失败。

脚本全部按**仓库相对路径**定位：`_paths.py` 以自身位置推导出 `03-validation/` 与仓库根，原始数据固定读仓库根的 `data/raw/10_快递费用统计系统.csv`，模板读 `03-validation/report/templates/报告书模板.docx`。因此在任意克隆路径下都能直接跑，无需改代码。

```bash
pip install pandas numpy scipy matplotlib python-docx

# 在仓库根目录执行（顺序不可颠倒：02 依赖 01，06 依赖清洗结果，03/04/07/08 依赖 JSON）
python 03-validation/code/01_clean.py
python 03-validation/code/02_analyze.py
python 03-validation/code/06_hypothesis.py
python 03-validation/code/03_build_html.py
python 03-validation/code/04_figs.py
python 03-validation/code/07_figs.py
python 03-validation/code/08_build_report.py
```

可选参数：`--raw <csv 路径>`、`--template <docx 路径>`，或环境变量 `RAW_CSV`、`REPORT_TEMPLATE`，用于把数据或模板放到别的目录时复跑。

**Word 模板从哪来**：课程统一发放的报告书模板已复制到 `03-validation/report/templates/报告书模板.docx`，随仓库提交，脚本默认使用它；如课程更新模板，用 `--template` 指向新文件即可，无需改代码。

## 五、整改对照（针对 PR #6 退回意见）

| 退回意见 | 本版处理 | 证据 |
|---|---|---|
| ① 脚本要能从干净克隆跑通，读仓库内原始 CSV，修日期汇总报错，写清依赖与顺序 | 新增 `_paths.py`，9 个脚本全部改为仓库相对路径；模板随仓库提供；依赖与运行顺序见第四节 | `code/_paths.py`、本文件第四节、`docs/复跑证据.md` |
| ② 日期汇总报错 | 根因是 `groupby('amount').count()` 把“金额非空计数”当成了“记录数”。已改为按 `id` 计 `records`、另列 `amount_valid`，逐月、年度、峰值/谷值、交叉、公司表全部拆成两列输出 | 2025-03 现为 **306 条记录 / 304 条有效金额**；`analysis.json` 的 `by_month` 同时含 `count` 与 `amount_valid` |
| ③ 61 条异常的表述与有效样本 | 明确 61 = 33 条 350 元封顶 + 28 条负值置空；异常组均值一律标注 **n=33**，正常组 n=6,134 | `analysis.json.rule_outlier`、`hypothesis.json.rule4`、报告表 3 |
| ④ 剔除 350 后均值第一名改变 | 报告结论 2、稳定性检验 E2 明确写“京东 → 圆通（21.68 元），极差降至 0.60 元” | `output/稳定性检验.csv` |
| ⑤ H1 应按探索性比较表述 | 报告与假设表统一写“双侧 p=0.0913，0.05 水平未达显著，作探索性比较，不作显著性结论” | `hypothesis.json.rule1.conclusion_tag`、报告 5.6 节 |
| ⑥ Word 封面年级班级 | 改为「2026级 软件2601」 | `08_build_report.py` 第 38 行 |
| ⑦ 重提时附复跑证据并关联 #3 | 新增 `docs/复跑证据.md`，PR 正文写运行命令、关键输出与 Issue 关联 | `docs/复跑证据.md` |
| ⑧ 清洗日期汇总仍 TypeError | `01_clean.py` 先把日期解析为 datetime，再对**有效日期**取 min/max 并格式化为字符串，摘要另加 `date_valid` 计数 | `output/清洗摘要.json` 的 `date_min/date_max/date_valid` |
| ⑨ HTML 依赖系统 TEMP 的 echarts.min.js | 改为仓库内 `assets/echarts.min.js`（5.5.0），支持 `--echarts`/`ECHARTS_JS` 覆盖，缺文件时给出下载提示；版本与放置位置见第四节 | `03_build_html.py` 顶部、`assets/echarts.min.js` |
| ⑩ 报告与修订表旧表述 | 正文写明 61 条 = 33 条 350 元封顶 + 28 条负值置空、异常组均值有效样本 n=33；修订表新增 R4：剔除 350 元后中位数保持 21.30 元，但公司均值第一名由京东变圆通 | 报告 5.5 节、`output/结论修订记录.csv` R4 |
| ⑪ 结论 5 仍写“全部为 350 元封顶值” | 改为“61 条由 33 条 350 元封顶值与 28 条负值置空构成，异常组金额均值基于 33 条有效金额” | 报告结论 5 |
| ⑫ 京东 11 条异常被当成 11 条封顶值 | 新增 `cap350_by_co` / `cap350_rate_by_co`，表 1 增“封顶占/%”列，正文区分“异常率”与“封顶值占比”（京东 11 条异常／8 条封顶，1.29% / 0.94%） | 报告表 1、5.2 节、`hypothesis.json.rule4` |
| ⑬ R3 与 R4 表述冲突、H4 判定旧表述 | R3 改为“中位数保持 21.30，但公司均值第一名由京东变圆通（见 R4）”；H4 判定改为“均值抬高 1.76 元、中位数不变，但排序由京东改为圆通” | `output/结论修订记录.csv`、`output/假设验证表.csv` |

## 六、从空输出目录复跑（与本次提交一致）

删除 `03-validation/output/` 后按顺序执行，7 个脚本全部 exit 0：

```
01_clean.py       清洗摘要：raw 6293 → clean 6195，date_min 2025-01-01、date_max 2026-11-30、date_valid 6046
02_analyze.py     analysis.json：6167 条有效金额、23 个月
06_hypothesis.py  hypothesis.json + 3 张 CSV：9 组对照、4 条修订记录（含 R4）
03_build_html.py  ECharts: 03-validation/assets/echarts.min.js → HTML 1048.3 KB、7 张图
04_figs.py        fig1/fig2/fig3/fig6
07_figs.py        fig7_stability（23 个月，18 个正差）
08_build_report.py 第 5 章 Word 544 KB
```

关键数值：整体合计 142,990.70 元、均值 23.19、中位数 21.30；峰值 2025-03 为 **306 条记录 / 304 条有效金额**，合计 7,900.0 元；谷值 2026-02 为 212 条 / 4,869.0 元；月度变异系数 7.93%；异常 61 条（0.98%）= 33 条 350 元封顶 + 28 条负值置空，异常组均值 350.00 元（n=33）；H1 京东 24.50（n=849）vs 申通 21.98（n=366），t=1.690、双侧 p=0.0913、d=0.086、MWU p=0.375；剔除封顶值后差 0.33 元（p=0.502），均值最高变为圆通 21.68 元、极差 0.60 元。

`output/快递费用_清洗后.csv` 共 6,195 行 × 10 列，SHA256 前 16 位 `3f8e6fa5762924b4`，可用于核对是否同一份数据。