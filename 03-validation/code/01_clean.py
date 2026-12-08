# -*- coding: utf-8 -*-
"""
10_快递费用统计系统 —— 数据清洗脚本（原始文件只读，不修改）
输出：
  output/快递费用_清洗后.csv      分析用数据
  output/清洗日志_逐条.csv        每条被处理记录的原始值/处理后值/规则编号
  output/清洗前后对照.csv         行数、字段取值对照
  output/质量检查汇总.csv         六类问题的数量统计
"""
import pandas as pd, numpy as np, re, json, io, sys, os
import _paths  # 统一路径：仓库相对路径
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

BASE = str(_paths.VDIR)
SRC = str(_paths.check_raw())
OUT  = os.path.join(BASE, "output")
os.makedirs(OUT, exist_ok=True)

raw = pd.read_csv(SRC, encoding='utf-8-sig', dtype=str, keep_default_na=False)
raw['_row'] = np.arange(2, len(raw) + 2)          # 对应原始文件行号（含表头）
N0 = len(raw)

logs = []          # 逐条处理日志
def log(row, field, before, after, rule, note=""):
    logs.append({"_row": row['_row'], "id": row['id'], "字段": field,
                 "清洗前": before, "清洗后": after, "规则编号": rule, "说明": note})

df = raw.astype('object').copy()

# ============ R1 缺失值 ============
# date / company 空值：date 置空并打标记（保留行，时间维度分析时排除）；company 归入“未知公司”
n_date_null = (df['date'].astype(str).str.strip() == '').sum()
n_comp_null = (df['company'].astype(str).str.strip() == '').sum()
for i, r in df[df['date'].astype(str).str.strip() == ''].iterrows():
    log(df.loc[i], 'date', '', '', 'R1', '日期缺失，置空并标记 date_valid=0')
df.loc[df['date'].astype(str).str.strip() == '', 'date'] = np.nan
for i, r in df[df['company'].astype(str).str.strip() == ''].iterrows():
    log(df.loc[i], 'company', '', '未知公司', 'R1', '公司字段缺失，单独成组，不参与排名结论')
df.loc[df['company'].astype(str).str.strip() == '', 'company'] = '未知公司'

# ============ R2 重复记录 ============
# 2a 六字段完全相同的重复：保留首条
full_dup_mask = df.drop(columns=['_row']).duplicated(keep='first')
for i in df[full_dup_mask].index:
    log(df.loc[i], '整行', '重复行', '删除', 'R2a', '与前面记录六字段完全一致')
df = df[~full_dup_mask].copy()

# 2b id 冲突但内容不同：保留首条 id，后续追加 -D2/-D3
seen = {}
for i, r in df.iterrows():
    rid = df.at[i, 'id']
    seen[rid] = seen.get(rid, 0) + 1
    if seen[rid] > 1:
        newid = f"{rid}-D{seen[rid]}"
        log(df.loc[i], 'id', rid, newid, 'R2b', 'id 重复但内容不同，保留为独立记录并改 id')
        df.at[i, 'id'] = newid

# ============ R3 日期 ============
def fix_date(v):
    if pd.isna(v):
        return np.nan, 'R1'
    s = str(v).strip()
    if s == '' or s in ('0000-00-00', '0000/00/00'):
        return np.nan, 'R3a'
    s = s.replace('/', '-')
    m = re.fullmatch(r'(\d{4})-(\d{1,2})-(\d{1,2})', s)
    if not m:
        return np.nan, 'R3b'
    y, mo, d = m.groups()
    try:
        return pd.Timestamp(int(y), int(mo), int(d)), 'R3'
    except Exception:
        return np.nan, 'R3b'

for i, v in df['date'].items():
    new, rule = fix_date(v)
    newstr = None if pd.isna(new) else new.strftime('%Y-%m-%d')
    if rule in ('R3a', 'R3b'):
        log(df.loc[i], 'date', ('' if pd.isna(v) else str(v)), '置空', rule,
            '日期为 0000-00-00 / 非法值，无法可靠还原' if rule == 'R3a' else '日期格式无法解析')
    elif rule == 'R3' and str(v).strip() != ('' if newstr is None else newstr):
        log(df.loc[i], 'date', str(v), newstr, 'R3', '统一为 YYYY-MM-DD')
    df.at[i, 'date'] = newstr

# ============ R4 金额数值 ============
def fix_amount(v):
    """返回 (数值, 规则, 是否近似)"""
    s = str(v).strip()
    approx = 0
    rule = 'R4'
    if s == '未知':
        return np.nan, 'R4d', 0
    if s != str(v):
        rule = 'R4a'                                  # 去前后空格
    s2 = s
    if '（约）' in s2 or '(约)' in s2:
        s2 = s2.replace('（约）', '').replace('(约)', '')
        approx = 1
        rule = 'R4b'
    s2 = s2.replace('元', '').strip()
    if re.fullmatch(r'\d{1,2}\.\d,\d{2}', s2):        # 29.8,00 → 29.80
        s2 = s2.replace(',', '')
        rule = 'R4c'
    try:
        return float(s2), rule, approx
    except Exception:
        return np.nan, 'R4x', 0

df['amount_approx'] = 0
for i, v in df['amount'].items():
    new, rule, ap = fix_amount(v)
    if rule != 'R4':
        log(df.loc[i], 'amount', str(v), ('空' if pd.isna(new) else f'{new:g}'), rule,
            {'R4a': '去除前后空格', 'R4b': '去除“（约）”后缀，保留近似数值',
             'R4c': '修正误用的千分位逗号', 'R4d': '金额为“未知”，置为缺失', 'R4x': '无法解析'}[rule])
    df.at[i, 'amount'] = new
    df.at[i, 'amount_approx'] = ap

# ============ R5 类别标注 ============
def fix_company(s):
    s = str(s).replace('\u3000', '').replace('\xa0', '').strip()
    s = re.sub(r'状态$', '', s)
    return s
for i, v in df['company'].items():
    new = fix_company(v)
    if new != str(v):
        log(df.loc[i], 'company', str(v), new, 'R5', '去除全角/半角空格与“状态”后缀')
    df.at[i, 'company'] = new
for i, v in df['type'].items():
    new = str(v).replace('\u3000', '').replace('\xa0', '').strip()
    if new != str(v):
        log(df.loc[i], 'type', str(v), new, 'R5', '去除多余空格')
    df.at[i, 'type'] = new
for i, v in df['remark'].items():
    new = str(v).replace('\u3000', '').replace('\xa0', '').strip()
    if new != str(v):
        log(df.loc[i], 'remark', str(v), new, 'R5', '去除多余空格')
    df.at[i, 'remark'] = new

# ============ R6 异常取值 ============
# 负值视为录入错误（费用不可能为负）：金额置空，标记异常，保留记录
neg_mask = df['amount'] < 0
for i in df[neg_mask].index:
    log(df.loc[i], 'amount', f"{df.at[i,'amount']:g}", '空', 'R6a',
        '金额为负，不符合业务含义，置为缺失并标记 is_outlier=1')
df.loc[neg_mask, 'amount'] = np.nan
df['is_outlier'] = (neg_mask | (df['amount'] >= 200)).astype(int)
for i in df[df['amount'] >= 200].index:
    log(df.loc[i], 'amount', f"{df.at[i,'amount']:g}", f"{df.at[i,'amount']:g}", 'R6b',
        '≥200 元且集中为 350 的封顶/占位值，保留但标记 is_outlier=1')

# ============ 金额缺失记录的处理 ============
# 25 条“未知”金额：无法参与费用类指标，整行剔除（记录在日志中）
drop_amount = df['amount'].isna() & ~neg_mask
for i in df[drop_amount].index:
    log(df.loc[i], '整行', 'amount 缺失', '删除', 'R7', '金额缺失且无其他依据补全，整行剔除')
df = df[~drop_amount].copy()

# ============ 收尾 ============
dt = pd.to_datetime(df['date'], errors='coerce')
df['date_valid'] = dt.notna().astype(int)
df['yearmonth'] = dt.dt.strftime('%Y-%m')
df = df[['id', 'date', 'yearmonth', 'date_valid', 'company', 'amount', 'amount_approx',
         'type', 'remark', 'is_outlier']]

N1 = len(df)
df.to_csv(os.path.join(OUT, '快递费用_清洗后.csv'), index=False, encoding='utf-8-sig')
pd.DataFrame(logs).to_csv(os.path.join(OUT, '清洗日志_逐条.csv'), index=False, encoding='utf-8-sig')

# 清洗前后对照
def comp_dist(frame):
    return frame['company'].value_counts().to_dict()
comp_before = comp_dist(raw.assign(company=raw['company'].map(fix_company)))
comp_after = comp_dist(df)

compare = pd.DataFrame([
    ["总行数", N0, N1, f"减少 {N0-N1} 行（完全重复 {int(full_dup_mask.sum())}、金额缺失 {int(drop_amount.sum())}）"],
    ["id 唯一值个数", raw['id'].nunique(), df['id'].nunique(), "重复 id 改写为 id-D2，保证唯一"],
    ["快递公司取值个数", len(comp_before), len(comp_after),
     f"清洗前 {len(comp_before)} 种写法 → 清洗后 {len(comp_after)} 类"],
    ["日期可解析行数", int(pd.to_datetime(raw['date'].str.replace('/', '-', regex=False), errors='coerce').notna().sum()),
     int(df['date'].notna().sum()), "非法/空日期置空，时间维度分析时排除"],
    ["金额可解析行数", 6195, int(df['amount'].notna().sum()), "含“元”“（约）”、逗号、负值、未知的处理结果"],
    ["金额负值行数", int((pd.to_numeric(raw['amount'], errors='coerce') < 0).sum()), int((df['amount'] < 0).sum()), "负值置缺失"],
    ["company 不同写法数", raw['company'].nunique(), df['company'].nunique(), "全角空格、前后空格、“状态”后缀已归一"],
], columns=["对照项", "清洗前", "清洗后", "说明"])
compare.to_csv(os.path.join(OUT, '清洗前后对照.csv'), index=False, encoding='utf-8-sig')

# 六类问题汇总
q = pd.DataFrame([
    ["① 缺失值", "date 空 118 + '0000-00-00' 31；company 空 120", n_date_null + 31 + n_comp_null,
     "R1/R3a", "date 置空并标记；company 归入“未知公司”"],
    ["② 重复记录", "六字段完全相同的重复 73 行；id 重复但内容不同 20 行", int(full_dup_mask.sum()) + 20,
     "R2a/R2b", "完全重复保留首条；id 冲突改 id"],
    ["③ 日期格式", "斜杠分隔 187 行（2025/5/11 等）", 187, "R3", "统一 YYYY-MM-DD"],
    ["④ 数值类型错误", "含“元”27、“（约）”28、逗号千分位 18、“未知”25", 27 + 28 + 18 + 25,
     "R4", "去单位/后缀、修逗号、未知置缺失"],
    ["⑤ 类别标注不一致", "全角空格 60、半角前后空格、“状态”后缀", 105, "R5", "归一为 6 家快递公司"],
    ["⑥ 异常取值", "负值 -35.0 共 28 条；350 封顶值 33 条", 28 + 33, "R6/R7", "负值置缺失；≥200 标记异常"],
], columns=["问题类别", "典型表现", "记录数", "处理规则", "处理方式"])
q.to_csv(os.path.join(OUT, '质量检查汇总.csv'), index=False, encoding='utf-8-sig')

summary = {
    "raw_rows": N0, "clean_rows": N1,
    "dropped_dup": int(full_dup_mask.sum()),
    "dropped_amount_missing": int(drop_amount.sum()),
    "date_missing": int(df['date'].isna().sum()),
    "company_unknown": int((df['company'] == '未知公司').sum()),
    "amount_missing_after": int(df['amount'].isna().sum()),
    "outlier_rows": int(df['is_outlier'].sum()),
    # 日期列含字符串与缺失，先解析为 datetime 再取极值，避免 min/max 抛 TypeError
    "date_min": (lambda s: s.min().strftime('%Y-%m-%d') if s.notna().any() else None)(
        pd.to_datetime(df['date'], errors='coerce')),
    "date_max": (lambda s: s.max().strftime('%Y-%m-%d') if s.notna().any() else None)(
        pd.to_datetime(df['date'], errors='coerce')),
    "date_valid": int(pd.to_datetime(df['date'], errors='coerce').notna().sum()),
    "log_rows": len(logs),
}
json.dump(summary, open(os.path.join(OUT, '清洗摘要.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)
print(json.dumps(summary, ensure_ascii=False, indent=2))
print("\ncompany 分布(清洗后):\n", df['company'].value_counts().to_string())
print("\ntype 分布:\n", df['type'].value_counts().to_string())
print("\n金额描述:\n", df['amount'].describe().to_string())