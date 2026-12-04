# -*- coding: utf-8 -*-
"""从 questions.json 生成 5 份 Markdown 题库（题目+答案紧邻）。"""
import json, os

ROOT = "D:/Project/Notes/output/wb-tiku-20261204"
OUT_DIR = "D:/Project/Notes/题库"
with open(os.path.join(ROOT, "questions.json"), encoding="utf-8") as f:
    DATA = json.load(f)

TYPE_ORDER = ["单选题", "多选题", "选择题", "判断题"]

def q_md(q, idx):
    lines = []
    lines.append(f"### {idx}. {q['stem']}")
    lines.append("")
    opts = q.get("options", [])
    if opts and q["type"] != "判断题":
        for letter, content in opts:
            lines.append(f"- **{letter}.** {content}")
        lines.append("")
    ans = q.get("answer", "")
    if ans:
        ans_show = " / ".join(ans) if len(ans) > 1 and q["type"] != "判断题" and ans.isalpha() else ans
        lines.append(f"**答案：{ans_show}**")
    else:
        lines.append("**答案：原资料未提供**")
    if q.get("explanation"):
        lines.append("")
        lines.append(f"> 解析：{q['explanation']}")
    lines.append("")
    lines.append("---")
    lines.append("")
    return "\n".join(lines)

def build(name, qs):
    groups = {}
    for q in qs:
        groups.setdefault(q["type"], []).append(q)
    ordered = [(t, groups[t]) for t in TYPE_ORDER if t in groups]
    total = len(qs)
    with_ans = sum(1 for q in qs if q["answer"])

    lines = []
    lines.append(f"# {name}")
    lines.append("")
    lines.append(f"> 共 **{total}** 题 · 含答案 **{with_ans}** 题 · 整理日期：2026-12-04")
    lines.append("")
    lines.append('题目与答案紧邻呈现，便于对照复习。标注"原资料未提供"的题表示源文件中未含答案。')
    lines.append("")
    idx = 0
    for t, group in ordered:
        lines.append(f"## {t}（{len(group)} 题）")
        lines.append("")
        for q in group:
            idx += 1
            lines.append(q_md(q, idx))
    path = os.path.join(OUT_DIR, name + ".md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"{name}: {total} 题 -> {path}")

if __name__ == "__main__":
    for name, qs in DATA.items():
        build(name, qs)
