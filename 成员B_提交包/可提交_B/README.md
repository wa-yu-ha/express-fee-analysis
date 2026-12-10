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
6. 至少用两种方法复核 3 项指标（脚本内置 Python 双路径 + Excel 人工复核表）。
7. 比较 A 提供的两种清洗方案，解释记录数、总费用、均值的统计差异。
8. 提出至少 3 个值得研究的现象交给 C 验证（脚本按真实结果生成 `给C的待验证现象.md`）。

### 协作与交付
9. 与 A 完成「数据确认」：对比清洗方案、确认规则及指标口径。
10. 与 C 完成「统计确认」：提交统计结果，讨论并确定验证假设。
11. 验收时现场改变筛选条件后重新计算并解释依据。

## 二、本目录文件清单

| 文件 | 作用 | 状态 |
| --- | --- | --- |
| `statistics.py` | 全部统计逻辑、双路径复核、输出生成（仅标准库） | 已完成，已用真实数据跑通 |
| `config.json` | 筛选条件、缺失值口径、清洗方案名、容差配置 | 已完成（keep 主方案） |
| `指标说明.md` | 分母、筛选条件、单位、缺失值口径 + A 规则衔接 | 已完成 |
| `清洗方案对比.md` | keep/drop 真实对比 + 采用 keep 的理由 | 已完成 |
| `数据接口说明.md` | 给 D 的 JSON 字段说明与读取示例 | 已完成 |
| `与C的交接说明.md` | 统计确认交接、is_outlier 用法、待验证现象 | 已完成 |
| `提交清单.md` | 交上去的文件、待补内容、Commit 建议 | 已完成 |
| `过程记录.md` | 任务书第 8 节要求的过程记录 | 模板，本人填真实过程 |
| `复核数据/` | 依 A 规则复现的清洗表，已与其公布总量核对一致 | 辅助证据，非正式交付 |
| `参考资料/` | A 的《规则与交接.md》与 `verify.py` | 参考资料，非 B 交付 |
| `outputs/*.csv` | 统计明细结果 | 已生成 |
| `outputs/供D调用的结构化数据.json` | D 直接读取的结构化入口 | 已生成 |
| `outputs/复核记录.md` | 双路径复核 5/5 通过 + Excel 复核表 | 已生成，Excel 栏待填 |
| `outputs/给C的待验证现象.md` | 5 组待验证现象（真实数据驱动） | 已生成 |
| `outputs/清洗方案对比.json/.md` | keep/drop 差异 | 已生成 |
| `outputs/run_log.txt` | 运行留痕（输入哈希 + 筛选条件 + 复核结果） | 已生成 |

## 三、运行方式

```bash
cd 02-statistics

# 1）用已核对的复核数据跑主方案（keep）
python statistics.py --input 复核数据/cleaned_keep.csv

# 2）同时比较 A 的 drop 对照方案
python statistics.py --input 复核数据/cleaned_keep.csv \
                     --compare-input 复核数据/cleaned_drop.csv

# 3）现场验收：改变筛选条件后重跑
python statistics.py --input 复核数据/cleaned_keep.csv --month 2025-03 --type 寄件

# 4）正式提交前：换成 A 仓库的真实清洗表
python statistics.py --input ../01-cleaning/results/cleaned.csv
```

- 输入 CSV 必须包含 `id,date,company,amount,type,remark` 六列，编码 UTF-8（带 BOM 也可）；若含 `is_outlier` 会自动用于异常对照。
- 脚本只用 Python 标准库，不需要安装 pandas。
- 若双路径复核不通过，脚本会停止输出并打印不通过的指标，不会写出看似正确的结果。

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
- 不得直接向 `main` 提交个人成果；禁止上传密码、令牌及个人敏感信息。
- 最终验收依据：仓库代码 + 真实运行结果 + Issue 讨论 + Commit 历史 + PR 审核记录。

## 五、验收自检清单

- [ ] `statistics.py` 可现场改筛选条件重跑
- [ ] `指标说明.md` 写清分母、筛选、单位、缺失值口径
- [ ] `outputs/复核记录.md` 双路径复核通过，Excel 栏已由本人填写真实结果
- [ ] `outputs/供D调用的结构化数据.json` 可被 D 直接读取
- [ ] 已比较 A 两套清洗方案并解释差异
- [ ] 已向 C 提交 ≥3 个待验证现象
- [ ] Issue #2、3 次 Commit、PR 审核记录齐全
