import json
import os
import requests

# 从环境变量读取 key，避免把真实 key 写进代码（防止上传 GitHub 泄露）
# 本地运行前在 PowerShell 执行一次：$env:DEEPSEEK_API_KEY="sk-你的key"
API_KEY = os.environ.get("DEEPSEEK_API_KEY", "sk-你的key")
URL = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-chat"


def read_lines(path):
    with open(path, encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def read_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read().strip()


def ask(system_prompt, question):
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": question},
    ]
    headers = {
        "Authorization": f"Bearer {API_KEY.strip()}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": MODEL,
        "messages": messages,
    }

    resp = requests.post(URL, headers=headers, json=payload, timeout=60)
    if resp.status_code != 200:
        return None, resp.status_code, 0

    data = resp.json()
    content = data["choices"][0]["message"]["content"]
    tokens = data["usage"]["total_tokens"]
    return content, 200, tokens


questions = read_lines("data/questions.txt")
prompts = {
    "v1": read_text("prompts/v1.txt"),
    "v2": read_text("prompts/v2.txt"),
    "v3": read_text("prompts/v3.txt"),
}

print("问题数:", len(questions))
print("prompt 版本数:", len(prompts))

done = set()
try:
    with open("results/raw.jsonl", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                done.add((r["prompt"], r["question"]))
except FileNotFoundError:
    pass

print("已有:", len(done), "条，本次将跳过")

with open("results/raw.jsonl", "a", encoding="utf-8") as fout:
    for pname, ptext in prompts.items():
        for i, q in enumerate(questions, 1):
            if (pname, q) in done:
                continue
            answer, code, tokens = ask(ptext, q)
            record = {
                "prompt": pname,
                "question": q,
                "answer": answer,
                "status": code,
                "tokens": tokens,
            }
            fout.write(json.dumps(record, ensure_ascii=False) + "\n")
            fout.flush()
            print(f"{pname} | {i}/{len(questions)} | 状态 {code} | {tokens} token")

print("完成")