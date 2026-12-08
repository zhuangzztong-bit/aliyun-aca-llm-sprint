import json
import pathlib

BASE_DIR = pathlib.Path(r"D:\antigravity\ACA大模型工程师认证备考")
RAW_DIR = BASE_DIR / "raw_scraped"
OUT_MD = BASE_DIR / "阿里云ACA大模型工程师认证_全站知识资料与235真题总集_V2.4.2.md"

guide_md = (BASE_DIR / "00_零基础2天极限冲刺作战指南与备考建议.md").read_text(encoding="utf-8").strip()
handbook_md = (BASE_DIR / "01_阿里云ACA大模型工程师_零基础大白话极限通关宝典.md").read_text(encoding="utf-8").strip()
mock20_md = (BASE_DIR / "06_官网20道真实模拟原题与错题深度复盘.md").read_text(encoding="utf-8").strip()
papers = json.loads((RAW_DIR / "distilled_150_questions.json").read_text(encoding="utf-8"))

total_q = sum(len(p["questions"]) for p in papers)

lines = [
    "# 阿里云 ACA 大模型工程师认证（V2.4.2）· 全站知识、资料与 235 真题总集",
    "",
    "> **一文件全收录说明**：本文件整合了在线学习站（https://aliyun-aca-llm-sprint-nsbvtvyup6e.qoder.website）中的全部备考指南、大白话通关宝典、官网 V2.4.2 11 课时考纲权重、官网 20 道真实模拟原题与错题深度复盘，以及 5 套全真重构试卷共 **235 道独立真题（试题 + 速查答案卡 + 逐题标准答案与大白话精析）**，方便离线阅读、打印、全文搜索或导入笔记软件（Notion / Obsidian / Typora）。",
    "",
    "## 总目录",
    "",
    "1. [第一篇：零基础 2 天极限冲刺作战指南与备考建议](#第一篇零基础-2-天极限冲刺作战指南与备考建议)",
    "2. [第二篇：零基础大白话极限通关宝典（全 11 课时核心考点）](#第二篇零基础大白话极限通关宝典全-11-课时核心考点)",
    "3. [第三篇：官网 V2.4.2 全部 11 课时对照与考纲权重](#第三篇官网-v242-全部-11-课时对照与考纲权重)",
    "4. [第四篇：官网 20 道真实模拟原题与 6 道错题深度复盘](#第四篇官网-20-道真实模拟原题与-6-道错题深度复盘)",
    f"5. [第五篇：5 套全真重构试卷全量题库与逐题精析（共 {total_q} 题）](#第五篇5-套全真重构试卷全量题库与逐题精析共-{total_q}-题)",
    "",
    "---",
    "",
    "## 第一篇：零基础 2 天极限冲刺作战指南与备考建议",
    "",
    guide_md,
    "",
    "---",
    "",
    "## 第二篇：零基础大白话极限通关宝典（全 11 课时核心考点）",
    "",
    handbook_md,
    "",
    "---",
    "",
    "## 第三篇：官网 V2.4.2 全部 11 课时对照与考纲权重",
    "",
    "| 认证模块 | 考纲占比 | 50 题卷题量 | 对应官网 V2.4.2 课时 |",
    "| :--- | :---: | :---: | :--- |",
    "| **大模型概念** | 18% | 约 7～9 题 | 课时 1、课时 2 |",
    "| **提示词工程** | 20% | 约 6～10 题 | 课时 3 |",
    "| **增强大模型应用的能力** | 22% | 约 8～11 题 | 课时 4 |",
    "| **大模型微调** | 12% | 约 6～8 题 | 课时 5 |",
    "| **大模型 Agent** | 16% | 约 8～9 题 | 课时 6、7、8、9 |",
    "| **大模型安全合规** | 12% | 约 6～9 题 | 课时 10、11 |",
    "",
    "---",
    "",
    "## 第四篇：官网 20 道真实模拟原题与 6 道错题深度复盘",
    "",
    mock20_md,
    "",
    "---",
    "",
    f"## 第五篇：5 套全真重构试卷全量题库与逐题精析（共 {total_q} 题）",
    "",
]

for p_idx, p in enumerate(papers, 1):
    qs = p["questions"]
    s_cnt = sum(1 for q in qs if q["type"] == "single")
    m_cnt = sum(1 for q in qs if q["type"] == "multi")
    max_score = len(qs) * 2
    pass_score = int(max_score * 0.8 + 0.9999)

    lines.extend([
        f"### {p['title']}",
        "",
        f"> **{p['subtitle']}**",
        f"> - 题量规格：共 {len(qs)} 题（单选 {s_cnt} 题 + 多选 {m_cnt} 题），满分 {max_score} 分，{pass_score} 分及格，多选少选/多选/错选均不得分。",
        "",
        "#### 速查答案卡",
        "",
        "| 题号 | 答案 | 题号 | 答案 | 题号 | 答案 | 题号 | 答案 | 题号 | 答案 |",
        "| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for r in range(0, len(qs), 5):
        cells = []
        for c in range(r, r + 5):
            if c < len(qs):
                cells.append(f"{c + 1} | `{qs[c]['answer']}`")
            else:
                cells.append(" | ")
        lines.append("| " + " | ".join(cells) + " |")
    lines.append("")
    lines.append("#### 逐题完整试题、标准答案与大白话精析")
    lines.append("")

    for idx, q in enumerate(qs, 1):
        kind = "单选题" if q["type"] == "single" else "多选题"
        lines.append(f"**{idx}. [{kind} · {q['module']}] {q['stem']}**")
        lines.append("")
        for k, v in q["options"].items():
            lines.append(f"- {k}. {v}")
        lines.append("")
        lines.append(f"- **标准答案**：`{q['answer']}`")
        lines.append(f"- **来源**：{q['source']}")
        lines.append(f"- **精析**：{q['explanation']}")
        lines.append("")
    lines.append("---")
    lines.append("")

OUT_MD.write_text("\n".join(lines), encoding="utf-8")
print(f"Built single all-in-one file: {OUT_MD} ({OUT_MD.stat().st_size} bytes, {len(lines)} lines, {total_q} questions)")
