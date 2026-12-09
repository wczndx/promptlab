# PromptLab · Prompt 对比评测

把"凭感觉调提示词"变成可量化对比的小工具。

## 解决什么问题

改了三版 prompt，说不清哪版更好；换了模型，不知道效果有没有退化。
这个工具用固定题集跑多个 prompt 版本，输出分数、token 成本与失败样本，让迭代有依据。

## 评测设计

- **题集**：10 道，覆盖概念解释、格式约束、拒答、安全（提示词注入）、判断类
- **三个维度**：
  - 关键词命中 → 内容准确度（0 / 1 / 2 分）
  - 格式标记 → 结构合规（0 / 1 分）
  - token 消耗 → 成本
- **评分规则**：关键词全中 2 分、命中一半 1 分；格式标记全含 1 分

## 结果
![评测页面](screenshot-1.png)
| 版本 | 关键词分 | 格式合规率 | 平均 token | 综合分 |
|---|---|---|---|---|
| v1 基线 | 1.30 | 不适用 | 179.2 | 1.30 |
| v2 结构化 | 1.50 | 100% | 154.0 | 2.50 |
| v3 规则约束 | 1.80 | 不适用 | 124.1 | 1.80 |

**结论**

- v3 内容最准且最省 token：加了拒答规则后，不该答的题不再编造
- v2 综合分最高：格式要求让答案结构稳定
- v1 既不准也不省：没有约束，模型长篇发挥

## 快速开始

```bash
pip install requests streamlit

# 设置 API key（Windows PowerShell）
$env:DEEPSEEK_API_KEY="sk-你的key"

python main.py          # 10 题 × 3 版本，结果写入 results/raw.jsonl
python score2.py        # 命令行打印分数表
streamlit run app.py    # 打开可视化页面
```

## 已知局限

- 关键词评分对同义表达不敏感，需要人工复核 badcase
- 题集只有 10 条，统计意义有限
- 单次运行受模型随机性影响，建议跑 2~3 次取平均

## 目录结构

```
promptlab/
├── main.py          # 批量调用，写入 results/raw.jsonl，支持断点续跑
├── score2.py        # 命令行打分与 badcase 导出
├── scoring.py       # 评分规则（唯一来源，页面与脚本共用）
├── app.py           # Streamlit 可视化
├── data/questions.txt
├── prompts/v1.txt v2.txt v3.txt
└── results/
```
