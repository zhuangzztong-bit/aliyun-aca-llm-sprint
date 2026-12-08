import json
import pathlib
import re

BASE_DIR = pathlib.Path(r"D:\antigravity\ACA大模型工程师认证备考")
RAW_DIR = BASE_DIR / "raw_scraped"

REQUIRED_DELIVERABLES = [
    "00_零基础2天极限冲刺作战指南与备考建议.md",
    "01_阿里云ACA大模型工程师_零基础大白话极限通关宝典.md",
    "02_精华冲刺卷一_官网母题通关卷_试题版.md",
    "02_精华冲刺卷一_答案与大白话精析.md",
    "03_精华冲刺卷二_场景选型拔高卷_试题版.md",
    "03_精华冲刺卷二_答案与大白话精析.md",
    "04_精华冲刺卷三_终极防坑押题卷_试题版.md",
    "04_精华冲刺卷三_答案与大白话精析.md",
    "05_离线全真计时模考系统.html",
    "06_官网20道真实模拟原题与错题深度复盘.md",
    "07_真题重构卷四_217题库模考D_试题版.md",
    "07_真题重构卷四_答案与大白话精析.md",
    "08_真题重构卷五_剩余35题全覆盖_试题版.md",
    "08_真题重构卷五_答案与大白话精析.md",
]

REQUIRED_RAW = [
    "ACA_Exam_Syllabus_V2.4.pdf",
    "ACA_Release_Notes.txt",
    "official_lessons_1_to_5.md",
    "official_lessons_6_to_11.md",
    "official_course_content.md",
    "official_mock_20_real.md",
    "official_questions_raw.json",
    "official_questions_raw.md",
    "distilled_150_questions.json",
]

print("=== 1. 文件存在性与基础内容检查 ===")
for fname in REQUIRED_DELIVERABLES:
    p = BASE_DIR / fname
    assert p.exists(), f"Missing deliverable: {p}"
    txt = p.read_text(encoding="utf-8")
    assert len(txt.strip()) > 1000, f"File too small: {p}"
    assert "TODO" not in txt and "Lorem ipsum" not in txt.lower(), f"Placeholder found in {p}"
    print(f"[OK] {fname} ({p.stat().st_size} bytes)")

for fname in REQUIRED_RAW:
    p = RAW_DIR / fname
    assert p.exists() and p.stat().st_size > 100, f"Missing/empty raw file: {p}"
    print(f"[OK] raw_scraped/{fname} ({p.stat().st_size} bytes)")

print("\n=== 2. 试卷结构、权重、零重复与答案合法性检查 ===")
bundle = json.loads((RAW_DIR / "distilled_150_questions.json").read_text(encoding="utf-8"))
assert len(bundle) == 5, f"Expected 5 papers, got {len(bundle)}"

seen_stems = {}
total_q = 0
official_mock_count = 0
bank_217_count = 0

for paper in bundle:
    qs = paper["questions"]
    expected_n = 35 if paper["key"] == "paper5" else 50
    assert len(qs) == expected_n, f"{paper['key']} count != {expected_n}"
    singles = [q for q in qs if q["type"] == "single"]
    multis = [q for q in qs if q["type"] == "multi"]
    if expected_n == 50:
        assert len(singles) == 35, f"{paper['key']} single != 35"
        assert len(multis) == 15, f"{paper['key']} multi != 15"

    mod_counts = {}
    for q in qs:
        total_q += 1
        mod_counts[q["module"]] = mod_counts.get(q["module"], 0) + 1
        norm_stem = re.sub(r"[\s\W_]+", "", q["stem"]).lower()
        assert norm_stem not in seen_stems, f"Duplicate stem: {q['id']} vs {seen_stems[norm_stem]}"
        seen_stems[norm_stem] = q["id"]

        opts = set(q["options"].keys())
        ans_chars = list(q["answer"])
        assert all(c in opts for c in ans_chars), f"Invalid answer option in {q['id']}: {q['answer']}"
        if q["type"] == "single":
            assert len(ans_chars) == 1, f"Single question answer len != 1 in {q['id']}"
        else:
            assert len(ans_chars) >= 2, f"Multi question answer len < 2 in {q['id']}"
        assert len(q["explanation"].strip()) >= 10, f"Explanation too short in {q['id']}"

        if "官网真实模拟原题" in q["source"]:
            official_mock_count += 1
        elif "217原题库" in q["source"]:
            bank_217_count += 1

    print(f"[OK] {paper['key']}: {len(qs)} 题 ({len(singles)}单+{len(multis)}多), 模块分布={mod_counts}")

assert total_q == 235, f"Total questions != 235: {total_q}"
assert official_mock_count == 20, f"Expected 20 official mock questions, got {official_mock_count}"
assert bank_217_count == 215, f"Expected 215 unique 217-bank questions, got {bank_217_count}"
print(f"[OK] 总计 {total_q} 题（官网20原题 + 217题库去重215题），归一化去重 0 重复")

print("\n=== 3. 试题版无剧透 & 解析版完整性检查 ===")
for idx, tag, expected_n in [(2, "一", 50), (3, "二", 50), (4, "三", 50), (7, "四", 50), (8, "五", 35)]:
    q_files = list(BASE_DIR.glob(f"0{idx}_*试题版.md"))
    a_files = list(BASE_DIR.glob(f"0{idx}_*精析.md"))
    assert len(q_files) == 1 and len(a_files) == 1
    q_txt = q_files[0].read_text(encoding="utf-8")
    a_txt = a_files[0].read_text(encoding="utf-8")
    assert "【标准答案】" not in q_txt, f"Spoiler found in {q_files[0]}"
    assert a_txt.count("【标准答案】") == expected_n, f"Expected {expected_n} answers in {a_files[0]}"
    assert a_txt.count("【大白话精析】") == expected_n, f"Expected {expected_n} explanations in {a_files[0]}"
    print(f"[OK] 卷{tag} 试题版零剧透、解析版 {expected_n} 题全解析完整")

print("\n=== 4. 离线 HTML 模考系统校验 ===")
html_txt = (BASE_DIR / "05_离线全真计时模考系统.html").read_text(encoding="utf-8")
assert "transition: all" not in html_txt.lower(), "Forbidden 'transition: all' found in HTML CSS"
m = re.search(r"const PAPERS = (\[.*?\]);\s*\n\s*const LS_KEY", html_txt, flags=re.S)
assert m, "Could not locate embedded PAPERS JSON in HTML"
embedded_str = m.group(1).replace("<\\/", "</")
embedded_data = json.loads(embedded_str)
assert sum(len(p["questions"]) for p in embedded_data) == 235, "HTML embedded question count != 235"
print("[OK] HTML 内嵌 JSON 解析成功 (235 题)，无 transition: all")

print("\nALL CHECKS PASSED (self_check)!")
