# -*- coding: utf-8 -*-
"""从 5 份快照 JSON 抽取结构化题目，统一输出 questions.json。"""
import json, re, os

SRC = "D:/Project/Notes/output/wb-tiku-20261204/sources"
OUT = "D:/Project/Notes/output/wb-tiku-20261204/questions.json"

def load(name):
    with open(os.path.join(SRC, name + ".snapshot.json"), encoding="utf-8") as f:
        d = json.load(f)
    return d["content"]["blocks"]

def clean(s):
    if not s:
        return ""
    s = s.replace("\u3000", " ").replace("\xa0", " ")
    s = re.sub(r"[ \t]+", " ", s)
    return s.strip()

def txt(b):
    return clean(b.get("text", ""))

def is_blank(b):
    return not txt(b)

def qnum(s):
    """识别题号：1、 1. 1, （1） 1．"""
    m = re.match(r"^\s*(\d{1,3})\s*[、.,，．:：)）]\s*(.*)$", s)
    if m:
        return int(m.group(1)), m.group(2).strip()
    return None, None

ANS_WORDS = {"对": "正确", "正确": "正确", "错": "错误", "错误": "错误", "Y": "正确", "N": "错误", "TRUE": "正确", "FALSE": "错误"}

def is_answer_token(s):
    """判断纯答案行：对/错/正确/错误/B/ABCD/对。等"""
    s2 = s.strip().strip("。. ")
    if not s2:
        return None
    if s2 in ANS_WORDS:
        return ANS_WORDS[s2]
    if re.fullmatch(r"[A-Ea-e]{1,5}", s2):
        return s2.upper()
    return None

# ---------------- 第1份：表格题 ----------------
def parse_table_bank(name):
    blocks = load(name)
    questions = []
    for b in blocks:
        if b.get("type") != "table":
            continue
        tb = b.get("table") or {}
        cells = tb.get("cells", [])
        # 每个单元格用 paragraphs 取行（text 字段会丢失换行）
        flat = []
        for c in sorted(cells, key=lambda c: (c.get("row", 0), c.get("col", 0))):
            pgs = c.get("paragraphs") or []
            if pgs:
                for pg in pgs:
                    flat.append(clean(pg.get("text", "")))
            else:
                flat.append(clean(c.get("text", "")))
        joined = " / ".join(x for x in flat if x)
        if "标准答案" not in joined:
            continue
        questions.append(parse_table_cells(flat, name))
    return [q for q in questions if q]

def parse_table_cells(rows, src):
    # 表格按单元格顺序：序号 / 题干 / 分值 / A / B / C / D... / 标准答案 : / 答案 / 试题解析 : / 解析 / 用户答案 : / 用户答案
    flat = [r for r in rows if r]
    if len(flat) < 3:
        return None
    # 找关键标签位置
    def find_label(prefix):
        for i, x in enumerate(flat):
            if x.startswith(prefix):
                return i
        return -1
    ia = find_label("标准答案")
    iex = find_label("试题解析")
    iu = find_label("用户答案")
    # 题干与分值
    seq = flat[0]
    qtext = flat[1] if len(flat) > 1 else ""
    score = ""
    if len(flat) > 2 and flat[2] not in ("标准答案 :",) and "分" in flat[2]:
        score = flat[2]
    # 选项区：flat[2 或 3] 到 ia
    start_opt = 3 if score else 2
    opts = []
    for x in flat[start_opt:ia] if ia > 0 else []:
        if x.startswith("标准答案"):
            break
        m = re.match(r"^([A-Ea-e])\s*[.、,，:：]?\s*(.*)$", x)
        if m:
            opts.append((m.group(1).upper(), m.group(2).strip()))
    # 答案
    ans = ""
    if ia >= 0:
        end = iex if iex > ia else (iu if iu > ia else len(flat))
        for x in flat[ia + 1:end]:
            if x in ("标准答案 :", "标准答案："):
                continue
            ax = x.strip()
            if ax:
                ans = ax
                break
    # 解析
    expl = ""
    if iex >= 0:
        end = iu if iu > iex else len(flat)
        for x in flat[iex + 1:end]:
            if x.strip() and not x.startswith("用户答案"):
                expl = x.strip()
                break
    if expl in ("无", "无。"):
        expl = ""
    # 题型
    if not opts:
        qtype = "判断题"
    elif len(opts) <= 4 and re.fullmatch(r"[A-D]{1,4}", ans or ""):
        qtype = "单选题"
    else:
        qtype = "多选题"
    # 清理题干前序号（仅当确实带序号时覆盖）
    n, cleaned = qnum(qtext)
    if n is not None:
        qtext = cleaned
    return {"src": src, "type": qtype, "num": seq, "stem": qtext or "", "options": opts,
            "answer": ans, "explanation": expl, "score": score}

# ---------------- 第2份：行内答案（题号开头，末尾答案） ----------------
def parse_inline_bank(name):
    blocks = load(name)
    raw = [txt(b) for b in blocks]
    questions = []
    i = 0
    cur_section = ""
    while i < len(raw):
        s = raw[i]
        if not s:
            i += 1
            continue
        if s in ("判断：", "单选：", "多选题：", "选择题：", "判断题："):
            cur_section = s.rstrip("：:")
            i += 1
            continue
        num, rest = qnum(s)
        if num is None:
            i += 1
            continue
        # 收集题干后续行，直到下一题号或分节
        buf = [rest] if rest else []
        j = i + 1
        while j < len(raw):
            t = raw[j]
            if not t:
                j += 1
                continue
            if t in ("判断：", "单选：", "多选题：", "选择题：", "判断题："):
                break
            n2, r2 = qnum(t)
            if n2 is not None and not re.match(r"^[A-Ea-e]\s*[.、]", t):
                break
            buf.append(t)
            j += 1
        # 末尾答案：从最后一行取
        ans = ""
        if buf:
            # 优先从题干行(buf[0])末尾取答案
            first = buf[0]
            m = re.search(r"[\s。.．？?！!：:）)]([A-Ea-e]{1,5}|对|错|正确|错误)\s*[。.]?\s*$", first)
            if m:
                a = m.group(1)
                ans = ANS_WORDS[a] if a in ANS_WORDS else a.upper()
                buf[0] = first[:m.start()].rstrip(" 。.？?")
            # 再看最后一行
            if not ans:
                last = buf[-1]
                a = is_answer_token(last)
                if a:
                    ans = a
                    buf = buf[:-1]
                else:
                    m2 = re.search(r"[\s。.．？?！!：:）)]([A-Ea-e]{1,5}|对|错|正确|错误)\s*[。.]?\s*$", last)
                    if m2:
                        a = m2.group(1)
                        ans = ANS_WORDS[a] if a in ANS_WORDS else a.upper()
                        buf[-1] = last[:m2.start()].rstrip(" 。.")
        stem_parts = []
        opts = []
        for x in buf:
            m = re.match(r"^([A-Ea-e])\s*[.、,，:：]\s*(.*)$", x)
            if m:
                opts.append((m.group(1).upper(), m.group(2).strip()))
            else:
                stem_parts.append(x)
        stem = "".join(stem_parts).strip()
        # 清理源文档夹带的答题噪声（如 "答错了！"、"abcd/acd/ad" 等作答痕迹）
        stem = re.sub(r"(答错了|答对了)[！!。.]?\s*$", "", stem).strip()
        stem = re.sub(r"[\s，,]?[A-Ea-e]{1,5}([/\\、,，][A-Ea-e]{1,5})*\s*(答错了|答对了)?[！!。.]?\s*$", "", stem).strip()
        if not ans:
            # 无答案可能题干与答案分行（下一行是 对/错）
            if j < len(raw):
                a2 = is_answer_token(raw[j])
                if a2:
                    ans = a2
                    j += 1
        # 选项按字母序排序（源文档部分选项顺序错乱）
        opts = sorted(opts, key=lambda o: o[0] if o[0] in "ABCDE" else "Z")
        qtype = "判断题" if ans in ("正确", "错误") else ("选择题" if opts else "单选题")
        questions.append({"src": name, "type": qtype, "num": str(num), "stem": stem,
                          "options": opts, "answer": ans, "explanation": "", "score": ""})
        i = j
    return questions

# ---------------- 第3份：☑/口 标记 ----------------
def parse_check_bank(name):
    blocks = load(name)
    raw = [txt(b) for b in blocks]
    questions = []
    i = 0
    while i < len(raw):
        s = raw[i]
        if not s:
            i += 1
            continue
        num, rest = qnum(s)
        if num is None:
            i += 1
            continue
        stem = rest
        j = i + 1
        if not stem:
            while j < len(raw) and not raw[j]:
                j += 1
            if j < len(raw):
                stem = raw[j]
                j += 1
        opts = []
        ans = ""
        while j < len(raw):
            t = raw[j]
            if not t:
                j += 1
                continue
            n2, _ = qnum(t)
            if n2 is not None and not t.startswith("☑") and not t.startswith("口") and not t.startswith("□"):
                break
            m = re.match(r"^([☑口□])\s*([A-Ea-e])?\s*[、.．,，]?\s*(.*)$", t)
            if m:
                mark, letter, content = m.group(1), m.group(2), m.group(3).strip()
                if content in ("正确", "错误"):
                    opts.append(("正确" if content == "正确" else "错误", content, mark == "☑"))
                    if mark == "☑":
                        ans = "正确" if content == "正确" else "错误"
                elif letter:
                    opts.append((letter.upper(), content, mark == "☑"))
                    if mark == "☑":
                        ans += letter.upper()
                j += 1
                continue
            break
        # 尾部说明
        if j < len(raw) and raw[j].startswith("说明"):
            j += 1
        if not stem and not opts:
            i += 1
            continue
        qtype = "判断题" if opts and opts[0][0] in ("正确", "错误") else ("多选题" if len([o for o in opts if o[2]]) > 1 else "单选题")
        questions.append({"src": name, "type": qtype, "num": str(num), "stem": stem,
                          "options": [(o[0], o[1]) for o in opts], "answer": ans,
                          "explanation": "", "score": ""})
        i = j
    return questions

# ---------------- 第4/5份：题号分行 + 对/错正文 或 绿色选项 ----------------
def parse_color_bank(name):
    blocks = load(name)
    questions = []
    i = 0
    while i < len(blocks):
        b = blocks[i]
        s = txt(b)
        if not s:
            i += 1
            continue
        num, rest = qnum(s)
        if num is None:
            i += 1
            continue
        j = i + 1
        # 题干：题号后同行 rest，或下一非空行
        stem_parts = []
        if rest:
            # 同行可能题干+答案（如 "2，公司对..."）
            stem_parts.append(rest)
        while j < len(blocks) and is_blank(blocks[j]):
            j += 1
        # 若题干在同号行且下一行是对/错，答案取下一行
        # 先收集题干：从 j 开始，直到遇到答案标记（对/错）或绿色选项或下一题号
        opts = []
        ans = ""
        # 判断题：紧接的两行 = 题干 + 对/错
        if j < len(blocks):
            t = txt(blocks[j])
            a2 = is_answer_token(t)
            if a2 in ("正确", "错误") and not stem_parts:
                # 题干在 j，答案在 j+1
                stem_parts = [t]
                ans = a2
                j += 1
                while j < len(blocks) and is_blank(blocks[j]):
                    j += 1
                if j < len(blocks):
                    a3 = is_answer_token(txt(blocks[j]))
                    if a3:
                        ans = a3
                        j += 1
        if not ans and j < len(blocks):
            # 选择题：题干在 j，之后 A/B/C/D 选项（绿色=答案）
            while j < len(blocks):
                bb = blocks[j]
                t = txt(bb)
                if not t:
                    j += 1
                    continue
                n2, _ = qnum(t)
                if n2 is not None:
                    break
                if t.startswith("注意") or t.startswith("说明"):
                    j += 1
                    continue
                mo = re.match(r"^([A-Ea-e])\s*[.、,，:：]\s*(.*)$", t)
                if mo:
                    runs = bb.get("runs", [])
                    is_green = any(r.get("rpr", {}).get("color") == "00B050" for r in runs)
                    opts.append((mo.group(1).upper(), mo.group(2).strip()))
                    if is_green:
                        ans += mo.group(1).upper()
                    j += 1
                    continue
                a3 = is_answer_token(t)
                if a3:
                    ans = a3
                    j += 1
                    continue
                stem_parts.append(t)
                j += 1
        stem = "".join(x for x in stem_parts if x).strip()
        if not stem:
            i += 1
            continue
        qtype = "判断题" if ans in ("正确", "错误") else ("多选题" if len(ans) > 1 else ("单选题" if opts else "单选题"))
        if qtype != "判断题":
            opts = sorted(opts, key=lambda o: o[0] if o[0] in "ABCDE" else "Z")
        questions.append({"src": name, "type": qtype, "num": str(num), "stem": stem,
                          "options": opts, "answer": ans, "explanation": "", "score": ""})
        i = j
    return questions

def main():
    tasks = [
        ("ASP服务规范1", parse_table_bank),
        ("ASP网络安全服务上岗考试", parse_inline_bank),
        ("超聚变FCIA考试题库", parse_check_bank),
        ("中国政企ASP服务规范性考试", parse_color_bank),
        ("中国政企网络安全服务上岗证", parse_color_bank),
    ]
    result = {}
    for name, fn in tasks:
        qs = fn(name)
        result[name] = qs
        with_ans = sum(1 for q in qs if q["answer"])
        print(f"{name}: {len(qs)} 题, 有答案 {with_ans}")
        types = {}
        for q in qs:
            types[q["type"]] = types.get(q["type"], 0) + 1
        print("  题型:", types)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("saved:", OUT)

if __name__ == "__main__":
    main()
