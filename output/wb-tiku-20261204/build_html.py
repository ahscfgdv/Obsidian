# -*- coding: utf-8 -*-
"""从 questions.json 生成 5 份排版优化的 HTML（题目+答案紧邻）。"""
import json, os, html

ROOT = "D:/Project/Notes/output/wb-tiku-20261204"
with open(os.path.join(ROOT, "questions.json"), encoding="utf-8") as f:
    DATA = json.load(f)

OUT_DIR = os.path.join(ROOT, "html")
os.makedirs(OUT_DIR, exist_ok=True)

TYPE_ORDER = ["单选题", "多选题", "选择题", "判断题"]

def esc(s):
    return html.escape(s or "", quote=False)

def qblock(q, idx):
    """单题 HTML：题干 + 选项 + 紧邻答案"""
    parts = []
    parts.append(f'<div class="q">')
    head = f'<div class="q-head"><span class="q-no">{idx}.</span> <span class="q-stem">{esc(q["stem"])}</span></div>'
    parts.append(head)
    opts = q.get("options", [])
    # 判断题不重复显示"正确/错误"选项
    if opts and q["type"] != "判断题":
        parts.append('<div class="q-opts">')
        for letter, content in opts:
            parts.append(f'<div class="q-opt"><span class="q-letter">{esc(letter)}.</span> {esc(content)}</div>')
        parts.append('</div>')
    ans = q.get("answer", "")
    if ans:
        # 多选题答案加空格分隔
        ans_show = " / ".join(ans) if len(ans) > 1 and q["type"] != "判断题" and ans.isalpha() else ans
        parts.append(f'<div class="q-ans"><span class="ans-label">答案</span><span class="ans-val">{esc(ans_show)}</span></div>')
    else:
        parts.append('<div class="q-ans q-ans-missing"><span class="ans-label">答案</span><span class="ans-val">原资料未提供</span></div>')
    if q.get("explanation"):
        parts.append(f'<div class="q-expl"><span class="expl-label">解析</span>{esc(q["explanation"])}</div>')
    parts.append('</div>')
    return "".join(parts)

def build(name, qs):
    groups = {}
    for q in qs:
        t = q["type"]
        groups.setdefault(t, []).append(q)
    # 按题型顺序
    ordered = [(t, groups[t]) for t in TYPE_ORDER if t in groups]
    total = len(qs)
    with_ans = sum(1 for q in qs if q["answer"])

    title = name
    safe = name.replace("&", "和").replace("\\", "").replace("/", "")
    css = """
    :root {
      --color-primary: #1a3a6b;
      --color-text: #222222;
      --color-muted: #777777;
      --color-light: #999999;
      --color-border: #dddddd;
      --color-answer: #c0392b;
      --color-white: #ffffff;
      --ff-body: "Microsoft YaHei", "微软雅黑", "SimSun", 宋体, sans-serif;
      --fs-title: 28pt;
      --fs-h1: 20pt;
      --fs-h2: 15pt;
      --fs-sub: 14pt;
      --fs-body: 12pt;
      --fs-small: 10.5pt;
      --fs-tiny: 10pt;
    }
    @page { size: A4; margin: 2.2cm 2cm 2cm 2cm;
            @bottom-center { content: "第 " counter(page) " 页"; }
            @top-right { content: "题库整理"; } }
    @page cover { @bottom-center { content: none; } @top-right { content: none; } }
    section[role="cover"] { page: cover; }
    body { font-family: var(--ff-body);
           font-size: var(--fs-body); color: var(--color-text); line-height: 1.65; }
    .cover-title { font-size: var(--fs-title); font-weight: 700; text-align: center;
                   margin-top: 6cm; color: var(--color-primary); }
    .cover-sub { font-size: var(--fs-sub); text-align: center; color: var(--color-muted); margin-top: 0.8cm; }
    .cover-meta { font-size: var(--fs-tiny); text-align: center; color: var(--color-light); margin-top: 3cm; }
    .doc-title { font-size: var(--fs-h1); font-weight: 700; color: var(--color-primary);
                 text-align: center; margin: 0 0 0.3cm 0; }
    .doc-meta { font-size: var(--fs-small); color: var(--color-muted); text-align: center;
                margin: 0 0 0.7cm 0; }
    h2.type-title { font-size: var(--fs-h2); color: var(--color-primary); font-weight: 700;
                    border-bottom: 2px solid var(--color-primary); padding-bottom: 4px;
                    margin: 0.8cm 0 0.35cm 0; }
    .q { margin: 0 0 0.36cm 0; padding: 0.08cm 0; }
    .q-head { margin: 0 0 0.12cm 0; }
    .q-no { font-weight: 700; color: var(--color-primary); }
    .q-stem { font-weight: 600; }
    .q-opts { margin: 0.08cm 0 0.12cm 0.6cm; }
    .q-opt { margin: 0.03cm 0; }
    .q-letter { font-weight: 600; color: var(--color-text); }
    .q-ans { margin-top: 0.1cm; font-size: var(--fs-small); }
    .ans-label { display: inline-block; background: var(--color-primary); color: var(--color-white);
                 padding: 1px 7px; border-radius: 3px; margin-right: 6px; font-size: var(--fs-tiny); }
    .ans-val { font-weight: 700; color: var(--color-answer); }
    .q-ans-missing .ans-label { background: var(--color-light); }
    .q-ans-missing .ans-val { color: var(--color-light); font-weight: 400; }
    .q-expl { margin-top: 0.08cm; font-size: var(--fs-small); color: var(--color-muted); }
    .expl-label { color: var(--color-primary); font-weight: 600; margin-right: 5px; }
    .note { font-size: var(--fs-tiny); color: var(--color-light); margin-top: 0.6cm;
            border-top: 1px solid var(--color-border); padding-top: 0.2cm; }
    .type-intro { font-size: var(--fs-small); color: var(--color-muted); margin: 0 0 0.3cm 0; }
    """

    body = []
    body.append(f'<section role="cover"><p class="cover-title">{esc(title)}</p>'
                f'<p class="cover-sub">考试题库 · 整理版</p>'
                f'<p class="cover-meta">共 {total} 题 · 题目与答案对照排版<br>整理日期：2026-12-04</p></section>')
    body.append('<section role="body" data-page-restart="1">')
    body.append(f'<div class="doc-title">{esc(title)}</div>')
    body.append(f'<div class="doc-meta">共 {total} 题 · 含答案 {with_ans} 题 · 按题型分类</div>')
    idx = 0
    for t, group in ordered:
        body.append(f'<h2 class="type-title">{esc(t)}（{len(group)} 题）</h2>')
        body.append(f'<p class="type-intro">本部分共 {len(group)} 题，题目后紧邻列出答案，便于对照复习。</p>')
        for q in group:
            idx += 1
            body.append(qblock(q, idx))
    body.append('<p class="note">说明：本题库由原始考试资料整理排版而成，题目与答案紧邻呈现，便于对照复习。'
                '标注"原资料未提供"的题目表示源文件中未含答案，保留题目供参考。</p>')
    body.append('</section>')

    doc = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="docx-page-size" content="A4">
<title>{esc(title)}</title>
<style>{css}</style>
</head>
<body>
{"".join(body)}
</body>
</html>'''
    path = os.path.join(OUT_DIR, safe + ".html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc)
    print(f"{title}: {total} 题 -> {path}")
    return path

if __name__ == "__main__":
    for name, qs in DATA.items():
        build(name, qs)
