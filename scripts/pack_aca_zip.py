import pathlib
import zipfile

SRC_DIR = pathlib.Path(r"D:\antigravity\ACA大模型工程师认证备考")
RAW_DIR = SRC_DIR / "raw_scraped"
ZIP_PATH = pathlib.Path(r"D:\antigravity\阿里云ACA大模型工程师认证备考全套资料_V2.4.2.zip")

TOP_FILES = [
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
    "阿里云ACA大模型工程师认证_全站知识资料与235真题总集_V2.4.2.md",
]

RAW_REF_FILES = [
    "ACA_Exam_Syllabus_V2.4.pdf",
    "official_course_content.md",
    "official_mock_20_real.md",
    "user_217_bank.docx",
]

with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
    for name in TOP_FILES:
        p = SRC_DIR / name
        assert p.exists(), f"Missing file: {p}"
        zf.write(p, arcname=name)
    for name in RAW_REF_FILES:
        p = RAW_DIR / name
        assert p.exists(), f"Missing raw ref file: {p}"
        zf.write(p, arcname=f"官方参考原文/{name}")

with zipfile.ZipFile(ZIP_PATH, "r") as zf:
    bad = zf.testzip()
    assert bad is None, f"Corrupted zip entry: {bad}"
    infos = zf.infolist()
    print(f"Created ZIP: {ZIP_PATH} ({ZIP_PATH.stat().st_size} bytes), entries={len(infos)}, testzip=OK (self_check)")
    for info in infos:
        print(f" - {info.filename} | orig={info.file_size} B | compressed={info.compress_size} B")
