# 导入 json，用来解析结果文件
import json
# 导入 defaultdict，用来按版本聚合
from collections import defaultdict
# 从 scoring.py 导入评分表与函数（只维护一份，避免两边不一致）
from scoring import FORMAT, score_keyword, score_format, get_keywords

# 存放所有记录
rows = []
# 以 utf-8 打开原始结果文件
with open("results/raw.jsonl", encoding="utf-8") as f:
    # 逐行遍历
    for line in f:
        # 跳过空行
        if line.strip():
            # 解析成字典并收集
            rows.append(json.loads(line))

# 统计字典：每个版本累计关键词分、格式分、跳过数、条数、token、失败数
stat = defaultdict(lambda: {"kw": 0, "fmt": 0, "skip": 0, "count": 0, "tokens": 0, "fail": 0})

# badcase 列表
badcases = []

# 逐条打分
for r in rows:
    # 先取该版本的统计对象（必须在累加前定义）
    st = stat[r["prompt"]]
    # 根据问题文本取关键词
    keywords = get_keywords(r["question"])
    # 计算关键词分
    kw_score = score_keyword(r["answer"], keywords)
    # 取该版本的格式要求
    markers = FORMAT.get(r["prompt"])
    # 计算格式分（0/1/None）
    fmt_score = score_format(r["answer"], markers)
    # None 表示该版本不参与格式评分
    if fmt_score is None:
        # 计分时按 0 处理
        fmt_score = 0
        # 但要记录跳过数，后面从分母里扣
        st["skip"] += 1
    # 分数写回记录，方便导出
    r["kw_score"] = kw_score
    r["fmt_score"] = fmt_score
    # 累加关键词分
    st["kw"] += kw_score
    # 累加格式分
    st["fmt"] += fmt_score
    # 累加条数
    st["count"] += 1
    # 累加 token
    st["tokens"] += r["tokens"]
    # 状态码不是 200 记一次失败
    if r["status"] != 200:
        st["fail"] += 1
    # 关键词没满分或格式不合规，进 badcase
    if kw_score < 2 or fmt_score == 0:
        badcases.append(r)

# 打印表头
print(f"{'版本':<6}{'关键词分':<10}{'格式合规率':<12}{'平均token':<12}{'综合分'}")
# 逐版本输出
for name in sorted(stat):
    # 取统计对象
    st = stat[name]
    # 平均关键词分
    avg_kw = st["kw"] / st["count"]
    # 参与格式评分的条数
    valid = st["count"] - st["skip"]
    # 格式合规率，没参与时显示 --
    fmt_str = f"{st['fmt'] / valid:.2f}" if valid > 0 else "--"
    # 平均 token
    avg_tok = st["tokens"] / st["count"]
    # 综合分 = 关键词分 + 格式合规率
    total = avg_kw + (st["fmt"] / valid if valid > 0 else 0)
    # 按列打印
    print(f"{name:<6}{avg_kw:<10.2f}{fmt_str:<12}{avg_tok:<12.1f}{total:.2f}")

# 把 badcase 写文件
with open("results/badcase2.jsonl", "w", encoding="utf-8") as f:
    # 逐条写入
    for r in badcases:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

# 打印 badcase 数量
print("badcase 数量:", len(badcases))
