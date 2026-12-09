# 导入 streamlit，用来做网页界面
import streamlit as st
# 导入 json，用来解析结果文件
import json
# 导入 defaultdict，用来按版本聚合
from collections import defaultdict
# 从 scoring.py 导入评分表与评分函数
from scoring import RUBRIC, FORMAT, score_keyword, score_format

# 页面基础设置：标题 + 宽屏
st.set_page_config(page_title="PromptLab", layout="wide")
# 页面大标题
st.title("PromptLab · Prompt 对比评测")
# 副标题，说明对比维度
st.caption("同一批问题 × 多个 prompt 版本，按关键词命中、格式合规、token 成本三维度对比")

# 存放所有记录
rows = []
# 尝试读取结果文件
try:
    # 以 utf-8 打开
    with open("results/raw.jsonl", encoding="utf-8") as f:
        # 逐行遍历
        for line in f:
            # 跳过空行
            if line.strip():
                # 解析并收集
                rows.append(json.loads(line))
# 文件不存在时提示
except FileNotFoundError:
    # 显示错误
    st.error("找不到 results/raw.jsonl，请先运行 python main.py")
    # 中断渲染
    st.stop()

# 没有数据时提示
if not rows:
    # 显示警告
    st.warning("结果文件是空的")
    # 中断渲染
    st.stop()

# 统计容器：每个版本累计关键词分、格式分、跳过数、条数、token
stat = defaultdict(lambda: {"kw": 0, "fmt": 0, "skip": 0, "count": 0, "tokens": 0})
# badcase 容器
bad = []

# 逐条打分
for r in rows:
    # 取出该题关键词
    keywords = RUBRIC.get(r["question"], [])
    # 计算关键词分
    kw = score_keyword(r["answer"], keywords)
    # 取出该版本格式要求
    markers = FORMAT.get(r["prompt"])
    # 计算格式分
    fmt = score_format(r["answer"], markers)
    # 分数写回记录，展示时要用
    r["kw_score"] = kw
    r["fmt_score"] = fmt
    # 取该版本的统计对象
    item = stat[r["prompt"]]
    # 累加关键词分
    item["kw"] += kw
    # 累加条数
    item["count"] += 1
    # 累加 token
    item["tokens"] += r["tokens"]
    # 格式不参与评分时，记录跳过数
    if fmt is None:
        item["skip"] += 1
    # 参与评分时累加
    else:
        item["fmt"] += fmt
    # 关键词没满分或格式不合规，进 badcase
    if kw < 2 or fmt == 0:
        bad.append(r)

# 表格数据
table = []
# 逐版本计算
for name in sorted(stat):
    # 取统计对象
    item = stat[name]
    # 平均关键词分
    avg_kw = item["kw"] / item["count"]
    # 参与格式评分的条数
    valid = item["count"] - item["skip"]
    # 格式合规率，没参与就是 None
    fmt_rate = item["fmt"] / valid if valid > 0 else None
    # 平均 token
    avg_tok = round(item["tokens"] / item["count"], 1)
    # 综合分 = 关键词分 + 格式合规率
    total = round(avg_kw + (fmt_rate or 0), 2)
    # 追加一行
    table.append({
        "版本": name,
        "关键词分(2)": round(avg_kw, 2),
        "格式合规率": "不适用" if fmt_rate is None else f"{fmt_rate:.0%}",
        "平均 token": avg_tok,
        "综合分(3)": total,
    })

# 综合分最高的版本
best = max(table, key=lambda x: x["综合分(3)"])
# 平均 token 最少的版本
cheapest = min(table, key=lambda x: x["平均 token"])

# 三张指标卡
c1, c2, c3 = st.columns(3)
# 卡片一：最佳版本
c1.metric("综合分最高", best["版本"], f"{best['综合分(3)']} 分")
# 卡片二：最省 token
c2.metric("最省 token", cheapest["版本"], f"{cheapest['平均 token']} token/条")
# 卡片三：badcase 数量
c3.metric("Badcase", f"{len(bad)} 条", "需人工复核")

# 对比表
st.subheader("① 各版本对比")
# 渲染表格
st.dataframe(table, use_container_width=True)
# 结论条
st.success(f"综合分最高：{best['版本']}；token 最省：{cheapest['版本']}（{cheapest['平均 token']} token/条）")

# 柱状图
st.subheader("② 综合分对比")
# 画图
st.bar_chart({row["版本"]: row["综合分(3)"] for row in table})

# badcase 区
st.subheader(f"③ Badcase 复核（{len(bad)} 条）")
# 说明
st.caption("关键词没拿满或格式不合规的样本，人工判断是真答错，还是评分规则误判")
# 逐条展开
for i, r in enumerate(bad, 1):
    # 折叠块标题
    with st.expander(f"{i}. [{r['prompt']}] {r['question']} · 关键词 {r['kw_score']}/2"):
        # 显示完整回答
        st.write(r["answer"])
