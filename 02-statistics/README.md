# 02-statistics｜成员 B 工作目录

> 任务书对应：第 4 节「成员B：统计与指标设计」、第 7 节「阶段交接与交叉复核」、第 11 节「GitHub 项目管理与提交规范」。
> 统一仓库：`yangyishuo1124/express-fee-analysis` ／ 工作目录：`02-statistics/` ／ 分支：`task/b-statistics` ／ Issue：`#2`。

## 一、B 必须做的事（对照任务书逐条）

### 统计计算
1. 按 `company` 统计记录数、占比、费用均值。
2. 按月统计记录数及费用合计。
3. 计算 `amount` 的均值、最大值、最小值、中位数。
4. 完成公司×月份、公司×类型的交叉统计。

### 口径与复核
5. 明确每个指标的分母、筛选条件、单位、缺失值处理口径（见 `指标说明.md`）。
6. 至少用两种方法复核 3 项指标（脚本内置 Decimal 与浮点 fsum 双路径 + Excel 人工复核表）。
7. 比较 A 提供的两种清洗方案，解释记录数、总费用、均值的统计差异。
8. 提出至少 3 个值得研究的现象交给 C 验证（脚本按真实结果生成 `给C的待验证现象.md`，本次为 5 组）。

### 协作与交付
9. 与 A 完成「数据确认」：对比清洗方案、确认规则及指标口径。
10. 与 C 完成「统计确认」：提交统计结果，讨论并确定验证假设。
11. 验收时现场改变筛选条件后重新计算并解释依据。

## 二、本目录文件清单（以下为实际存在的文件）

| 文件 | 作用 | 状态 |
| --- | --- | --- |
| `statistics.py` | 全部统计逻辑、双路径复核、输出生成（仅标准库） | 已完成，已在真实数据上跑通（5853 行） |
| `config.json` | 筛选条件、缺失值口径、清洗方案名、容差配置 | 已完成（keep 主方案） |
| `指标说明.md` | 分母、筛选条件、单位、缺失值口径 + A 规则衔接 | 已完成 |
| `清洗方案对比.md` | keep/drop 真实对比 + 采用 keep 的理由（决策文档） | 已完成 |
| `数据接口说明.md` | 给 D 的 JSON 字段说明与读取示例 | 已完成 |
| `与C的交接说明.md` | 统计确认交接、is_outlier 用法、5 组待验证现象 | 已完成 |
| `提交清单.md` | 交上去的文件、待补内容、Commit 建议 | 已完成 |
| `提交说明.md` | 本包的边界与剩余待办 | 已完成 |
| `最终核验与标注.md` | 三遍核验记录与本轮问题修正清单 | 已完成 |
| `过程记录.md` | 第 8 节：真实问题、AI 追问与质疑、自主决策、验证、协作（本人撰写） | 已完成 |
| `与D对账说明.md` | 与 D（5820 条）的逐项对账、差异原因、复跑方式 | 已完成 |
| `outputs/company_stats.csv` | 7 家公司记录数、占比、合计、均值、中位数、极值 | 已生成 |
| `outputs/monthly_stats.csv` | 23 个月记录数与费用合计等 | 已生成 |
| `outputs/amount_summary.csv` | 均值 23.32 / 最大 350 / 最小 8 / 中位数 21.4 / 合计 136506.70 | 已生成 |
| `outputs/cross_company_month.csv` | 公司×月份交叉统计（161 组） | 已生成 |
| `outputs/cross_company_type.csv` | 公司×类型交叉统计（14 组） | 已生成 |
| `outputs/供D调用的结构化数据.json` | D 直接读取的唯一结构化入口 | 已生成 |
| `outputs/复核记录.md` | 双路径复核 5/5 通过 + Excel 人工复核（5 项差异均为 0） | 已完成 |
| `outputs/Excel复核表.xlsx` | Excel 复核工作簿（5 个公式及其结果，可现场打开） | 已生成 |
| `outputs/Excel复核截图.png` | Excel 复核结果截图（复核证据） | 已生成 |
| `outputs/type_stats.csv` | 寄件 / 收件两类的记录数、合计、均值、中位数 | 已生成 |
| `outputs/stat_result.json` | 给 D 对账的结构化结果（keep 口径，5853） | 已生成 |
| `outputs/stat_result_drop.json` | 给 D 对账的结构化结果（drop 口径，5820，与 D 页面一致） | 已生成 |
| `output/stat_result.json`、`output/stat_result_drop.json` | 同上两份，沿用 D 脚本约定的 `02-statistics/output/` 路径 | 已生成 |
| `outputs/给C的待验证现象.md` | 5 组待验证现象（真实数据驱动） | 已生成 |
| `outputs/清洗方案对比.json` / `.md` | keep/drop 差异（解释由脚本按实际数字生成） | 已生成 |
| `outputs/run_log.txt` | 输入路径、SHA-256、行数、未归月/金额缺失行数、筛选条件、复核结论 | 已生成 |
| `outputs/README.md` | 输出文件说明 | 已生成 |

> `复核数据/`（依 A 规则复现的清洗表）与 `参考资料/`（A 的《规则与交接.md》、`verify.py`）不随包提交，仅本地核验用。

## 三、运行方式

输入 CSV 必须包含 `id,date,company,amount,type,remark` 六列，编码 UTF-8（带 BOM 也可）；若含 `is_outlier` 会自动用于异常对照。脚本只用 Python 标准库。

```bash
cd 02-statistics

# 1）正式输入：A 仓库的清洗表（当前版本仅此一条必需，无第三方依赖）
python statistics.py --input ../01-cleaning/results/cleaned.csv

# 2）同时比较 A 的 drop 对照方案
python statistics.py --input ../01-cleaning/results/cleaned.csv \
                     --compare-input ../01-cleaning/results/cleaned_drop.csv

# 3）现场验收：改变筛选条件后重跑
python statistics.py --input ../01-cleaning/results/cleaned.csv --month 2025-03 --type 寄件
```

- 本地若保留复现表，把 `--input` 换成 `复核数据/cleaned_keep.csv`、`--compare-input` 换成 `复核数据/cleaned_drop.csv` 即可，结果应与仓库正式表一致（5853 行 / 136506.70 元）。
- 月份参数必须是 `YYYY-MM` 两位格式。
- 未指定 `--compare-input` 时，脚本自动按输入表的 `is_outlier=1` 派生出 drop 对照，`outputs/清洗方案对比.md` 仍会生成真实数字。
- 重跑会保留 `outputs/复核记录.md` 中已填好的 Excel 人工复核栏，不会被模板覆盖。
- 若双路径复核不通过，脚本会停止输出并打印不通过的指标，不会写出看似正确的结果。
- `--outdir` 可指定输出目录；默认写 `outputs/`，同时把给 D 的 `stat_result*.json` 复制一份到 `output/`（D 的 `compare_with_b.py` 约定路径）。
- 脚本运行失败时给出中文提示并返回退出码 1，不会抛出裸异常堆栈。

## 四、GitHub 提交流程（按任务书第 11 节）

```bash
# 只使用本人 GitHub 账号，禁止代交
git checkout task/b-statistics

# 三次真实 Commit，写明修改内容与依据
git add 02-statistics/
git commit -m "B初版：统计代码与指标口径定义，依据任务书第4节"
git commit -m "B验证版：双路径复核通过，补充Excel复核表与给C的待验证现象"
git commit -m "B最终版：接入A最终清洗规则，重跑统计并更新结构化数据"

# 通过 PR 提交到 main，由 C（下游）审核；回应意见、修改、重新验证后由组长合并
git push origin task/b-statistics
```

- 用本人账号在 Issue `#2` 评论认领，记录问题与交接。
- 不得直接向 `main` 提交个人成果；禁止上传密码、令牌及个人敏感信息（本包已不含本机绝对路径与用户名）。
- 最终验收依据：仓库代码 + 真实运行结果 + Issue 讨论 + Commit 历史 + PR 审核记录。

## 五、验收自检清单

- [ ] `statistics.py` 可现场改筛选条件重跑
- [ ] `指标说明.md` 写清分母、筛选、单位、缺失值口径
- [x] `outputs/复核记录.md` 双路径复核通过，Excel 栏已填真实结果（差异均为 0）
- [ ] `outputs/供D调用的结构化数据.json` 可被 D 直接读取，且 `meta.input_csv` 为相对路径
- [ ] 已比较 A 两套清洗方案并解释差异
- [ ] 已向 C 提交 ≥3 个待验证现象（本次 5 组）
- [x] `过程记录.md` 已补齐并放在本目录
- [ ] Issue #2、3 次 Commit、PR 审核记录齐全