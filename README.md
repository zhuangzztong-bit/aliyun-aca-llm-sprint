# 阿里云 ACA 大模型工程师认证（V2.4.2）全套备考与刷题站

- **在线学习与全真模考网址**：https://aliyun-aca-llm-sprint-nsbvtvyup6e.qoder.website
- **一文件全收录总集**：[`阿里云ACA大模型工程师认证_全站知识资料与235真题总集_V2.4.2.md`](./阿里云ACA大模型工程师认证_全站知识资料与235真题总集_V2.4.2.md)（整合全部冲刺指南、大白话通关宝典、官网 20 道真实模拟原题复盘、5 套共 235 道独立真题与逐题精析）
- **离线单文件模考系统**：双击打开 [`05_离线全真计时模考系统.html`](./05_离线全真计时模考系统.html) 即可断网计时刷 5 套卷（共 235 题）

## 项目结构

```text
.
├── 阿里云ACA大模型工程师认证_全站知识资料与235真题总集_V2.4.2.md   # 全站知识+资料+235题单一总集
├── 00_零基础2天极限冲刺作战指南与备考建议.md
├── 01_阿里云ACA大模型工程师_零基础大白话极限通关宝典.md
├── 02_精华冲刺卷一_官网母题通关卷_试题版.md / 答案与大白话精析.md   # 50题（含官网20道真实模拟原题）
├── 03_精华冲刺卷二_场景选型拔高卷_试题版.md / 答案与大白话精析.md   # 50题（217题库全真模考B）
├── 04_精华冲刺卷三_终极防坑押题卷_试题版.md / 答案与大白话精析.md   # 50题（217题库全真模考C）
├── 05_离线全真计时模考系统.html                                    # 离线浏览器单文件计时模考系统
├── 06_官网20道真实模拟原题与错题深度复盘.md                        # 官网20原题+6道高频错题深度诊断
├── 07_真题重构卷四_217题库模考D_试题版.md / 答案与大白话精析.md     # 50题（217题库全真模考D）
├── 08_真题重构卷五_剩余35题全覆盖_试题版.md / 答案与大白话精析.md   # 35题（217题库剩余原题全覆盖）
├── web-site/dist/                                                  # 在线学习与刷题站静态构建产物
├── web-site-apple-preview/                                         # 苹果风前端预览版源码
├── raw_scraped/                                                    # 官方考纲PDF、11课时原文、217题库及结构化JSON
└── scripts/                                                        # 题库解析、试卷生成、网页构建与校验脚本
```

## 本地构建与校验

```powershell
python scripts/parse_user_217_bank.py
python scripts/build_papers_from_217.py
python scripts/build_aca_exams.py
python scripts/build_all_in_one_doc.py
python scripts/verify_aca_deliverables.py
python scripts/pack_aca_zip.py
python scripts/build_aca_webapp.py
python scripts/verify_webapp_dist.py
```
