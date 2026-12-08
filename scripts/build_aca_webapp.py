import html
import json
import pathlib
import re
import shutil

BASE_DIR = pathlib.Path(r"D:\antigravity\ACA大模型工程师认证备考")
RAW_DIR = BASE_DIR / "raw_scraped"
ZIP_SRC = pathlib.Path(r"D:\antigravity\阿里云ACA大模型工程师认证备考全套资料_V2.4.2.zip")
SITE_ROOT = BASE_DIR / "web-site"
DIST_DIR = SITE_ROOT / "dist"
DATA_DIR = DIST_DIR / "data"
DL_DIR = DIST_DIR / "downloads"

for d in (DIST_DIR, DATA_DIR, DL_DIR):
    d.mkdir(parents=True, exist_ok=True)


DECISION_TREE_HTML = """
<div class="decision-tree" role="region" aria-label="技术选型万能决策树">
  <div class="dt-root">遇到业务问题：AI 表现不够理想，该选谁？</div>
  <div class="dt-grid">
    <div class="dt-step">
      <div class="dt-badge">第 1 步 · 成本最低首选</div>
      <div class="dt-q">只是回答笼统、格式乱、缺要素、爱拍马屁？</div>
      <div class="dt-a"><strong>提示词工程（Prompt）</strong><span>补四要素 + 正反样例 + 藏立场防谄媚</span></div>
    </div>
    <div class="dt-step">
      <div class="dt-badge">第 2 步 · 补知识防幻觉</div>
      <div class="dt-q">缺企业私有资料、最新动态，或总胡编乱造？</div>
      <div class="dt-a"><strong>RAG 检索增强生成</strong><span>先查知识库原文再答，补知识看 RAG</span></div>
    </div>
    <div class="dt-step">
      <div class="dt-badge">第 3 步 · 接手脚查实时</div>
      <div class="dt-q">需要查实时天气/地图、算精准账或操作外部系统？</div>
      <div class="dt-a"><strong>工具调用 / MCP</strong><span>大模型决策，外部工具执行，MCP 管能力</span></div>
    </div>
    <div class="dt-step">
      <div class="dt-badge">第 4 步 · 稳行为或离线内化</div>
      <div class="dt-q">部署环境无法检索，或要固化特殊风格/格式/小模型降本？</div>
      <div class="dt-a"><strong>大模型微调（LoRA 等）</strong><span>不占窗口无推理延迟的 LoRA 最主流</span></div>
    </div>
    <div class="dt-step">
      <div class="dt-badge">第 5 步 · 多步骤端到端</div>
      <div class="dt-q">步骤多，需读本地文件 + 调工具 + 自检修正？</div>
      <div class="dt-a"><strong>Agent 智能体 + 自检闭环</strong><span>Harness + Loop（停止设上限），非必要不上图</span></div>
    </div>
    <div class="dt-step">
      <div class="dt-badge">第 6 步 · 固化团队 SOP</div>
      <div class="dt-q">同类多步骤任务每周都要按固定栏目标准重复做？</div>
      <div class="dt-a"><strong>叠加 Skill（技能）</strong><span>渐进式披露，Skill 管方法，沉淀可复用 SOP</span></div>
    </div>
  </div>
</div>
""".strip()


def inline_md(text: str) -> str:
    s = html.escape(text, quote=False)
    # inline code first (protect content inside backticks)
    code_slots = []
    def repl_code(m):
        code_slots.append(f"<code>{m.group(1)}</code>")
        return f"\x00CODE{len(code_slots)-1}\x00"
    s = re.sub(r"`([^`]+)`", repl_code, s)
    # markdown links
    s = re.sub(r"\[([^\]]+)\]\((https?://[^\)]+)\)", r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>', s)
    # bold & italic
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)
    # restore inline code
    for idx, val in enumerate(code_slots):
        s = s.replace(f"\x00CODE{idx}\x00", val)
    return s


def md_to_html_with_toc(md_text: str, id_prefix: str):
    lines = md_text.splitlines()
    out = []
    toc = []
    i = 0
    n = len(lines)
    h_count = 0

    def is_table_sep(line: str) -> bool:
        stripped = line.strip()
        return "|" in stripped and bool(re.match(r"^\|?[\s:\-\|]+\|?$", stripped)) and "-" in stripped

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # horizontal rule
        if re.match(r"^-{3,}$", stripped):
            out.append("<hr />")
            i += 1
            continue

        # fenced code block / mermaid
        if stripped.startswith("```"):
            lang = stripped[3:].strip().lower()
            i += 1
            buf = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1  # skip closing ```
            if lang == "mermaid":
                out.append(DECISION_TREE_HTML)
            else:
                out.append(f'<pre class="code-block"><code>{html.escape(chr(10).join(buf))}</code></pre>')
            continue

        # headings
        m_h = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if m_h:
            level = len(m_h.group(1))
            raw_title = m_h.group(2).strip()
            h_count += 1
            hid = f"{id_prefix}-h{h_count}"
            if level in (2, 3):
                clean_title = re.sub(r"[*_`]", "", raw_title)
                toc.append({"id": hid, "level": level, "title": clean_title})
            out.append(f'<h{level} id="{hid}">{inline_md(raw_title)}</h{level}>')
            i += 1
            continue

        # blockquote
        if stripped.startswith(">"):
            bq_lines = []
            while i < n and lines[i].strip().startswith(">"):
                bq_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            bq_html = "<br />".join(inline_md(x) for x in bq_lines if x)
            out.append(f'<blockquote class="callout">{bq_html}</blockquote>')
            continue

        # table
        if "|" in stripped and i + 1 < n and is_table_sep(lines[i + 1]):
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows = []
            while i < n and "|" in lines[i] and lines[i].strip():
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            tbl = ['<div class="table-wrap"><table><thead><tr>']
            for hcell in headers:
                tbl.append(f"<th>{inline_md(hcell)}</th>")
            tbl.append("</tr></thead><tbody>")
            for row in rows:
                tbl.append("<tr>")
                for idx_c in range(len(headers)):
                    val = row[idx_c] if idx_c < len(row) else ""
                    tbl.append(f"<td>{inline_md(val)}</td>")
                tbl.append("</tr>")
            tbl.append("</tbody></table></div>")
            out.append("".join(tbl))
            continue

        # unordered / ordered list
        if re.match(r"^[-*]\s+", stripped) or re.match(r"^\d+\.\s+", stripped):
            ordered = bool(re.match(r"^\d+\.\s+", stripped))
            tag = "ol" if ordered else "ul"
            items = []
            while i < n:
                cur = lines[i].strip()
                if not cur:
                    break
                if ordered and re.match(r"^\d+\.\s+", cur):
                    items.append(re.sub(r"^\d+\.\s+", "", cur))
                    i += 1
                elif not ordered and re.match(r"^[-*]\s+", cur):
                    items.append(re.sub(r"^[-*]\s+", "", cur))
                    i += 1
                elif lines[i].startswith("  ") and items:
                    items[-1] += " " + cur
                    i += 1
                else:
                    break
            li_html = "".join(f"<li>{inline_md(it)}</li>" for it in items)
            out.append(f"<{tag}>{li_html}</{tag}>")
            continue

        # paragraph
        p_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if not nxt or nxt.startswith("#") or nxt.startswith(">") or nxt.startswith("```") or re.match(r"^[-*]\s+", nxt) or re.match(r"^\d+\.\s+", nxt) or re.match(r"^-{3,}$", nxt):
                break
            if "|" in nxt and i + 1 < n and is_table_sep(lines[i + 1]):
                break
            p_lines.append(nxt)
            i += 1
        out.append(f'<p>{inline_md(" ".join(p_lines))}</p>')

    return "\n".join(out), toc


guide_md = (BASE_DIR / "00_零基础2天极限冲刺作战指南与备考建议.md").read_text(encoding="utf-8")
handbook_md = (BASE_DIR / "01_阿里云ACA大模型工程师_零基础大白话极限通关宝典.md").read_text(encoding="utf-8")
papers = json.loads((RAW_DIR / "distilled_150_questions.json").read_text(encoding="utf-8"))

guide_html, guide_toc = md_to_html_with_toc(guide_md, "guide")
handbook_html, handbook_toc = md_to_html_with_toc(handbook_md, "hb")

# Copy downloadable official PDF & ZIP
pdf_dst = DL_DIR / "ACA_Exam_Syllabus_V2.4.pdf"
zip_dst = DL_DIR / "aliyun-aca-v242-materials.zip"
shutil.copy2(RAW_DIR / "ACA_Exam_Syllabus_V2.4.pdf", pdf_dst)
shutil.copy2(ZIP_SRC, zip_dst)

content_payload = {
    "meta": {
        "title": "阿里云 ACA 大模型工程师冲刺学习站",
        "version": "217题库+官网20原题（235题全覆盖）",
        "examSpec": "50题（35单选+15多选）· 60分钟 · 80分及格",
        "updatedAt": "2026-12-01",
    },
    "guide": {"html": guide_html, "toc": guide_toc},
    "handbook": {"html": handbook_html, "toc": handbook_toc},
    "papers": papers,
    "downloads": [
        {
            "title": "阿里云大模型工程师 ACA 考试大纲 V2.4（官方原件 PDF）",
            "desc": "阿里云官方认证中心下载的原始 V2.4 考试大纲，含最新六大模块权重与考察能力说明。",
            "size": f"{round(pdf_dst.stat().st_size / 1024)} KB",
            "url": "./downloads/ACA_Exam_Syllabus_V2.4.pdf",
            "filename": "ACA_Exam_Syllabus_V2.4.pdf",
            "badge": "官方原件 PDF"
        },
        {
            "title": "全套备考资料离线压缩包（含讲义 + 3套卷 + 离线网页 + 11课时原文）",
            "desc": "包含全部 9 份精炼文档、离线刷题 HTML、官方 V2.4 大纲 PDF 与 11 课时约 9 万字完整原文，解压即可离线永久保存。",
            "size": f"{round(zip_dst.stat().st_size / 1024)} KB",
            "url": "./downloads/aliyun-aca-v242-materials.zip",
            "filename": "阿里云ACA大模型工程师认证备考全套资料_V2.4.2.zip",
            "badge": "全套打包 ZIP"
        }
    ]
}

(DATA_DIR / "content.json").write_text(json.dumps(content_payload, ensure_ascii=False), encoding="utf-8")

# Write index.html
INDEX_HTML = """<!DOCTYPE html>
<html lang="zh-CN" data-theme="porcelain-cobalt" data-motion="precise">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <meta name="theme-color" content="#f5f7fb" />
  <title>阿里云 ACA 大模型工程师冲刺学习站 · V2.4.2</title>
  <link rel="preconnect" href="https://fonts.loli.net" />
  <link rel="preconnect" href="https://gstatic.loli.net" crossorigin />
  <link href="https://fonts.loli.net/css2?family=Newsreader:opsz,wght@6..72,500;6..72,600;6..72,700&family=Noto+Serif+SC:wght@500;600;700&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="./styles.css" />
</head>
<body>
  <header class="site-header">
    <div class="header-inner">
      <div class="brand">
        <span class="brand-mark" aria-hidden="true">ACA</span>
        <div class="brand-copy">
          <div class="brand-name">阿里云 ACA 大模型冲刺站</div>
          <div class="brand-sub">217题库 + 官网20原题 · 5套卷共235题全覆盖</div>
        </div>
      </div>

      <nav class="desktop-nav" aria-label="主导航">
        <button class="nav-pill active" data-tab="guide" type="button">冲刺指南</button>
        <button class="nav-pill" data-tab="handbook" type="button">通关宝典</button>
        <button class="nav-pill" data-tab="exam" type="button">刷题模考</button>
        <button class="nav-pill" data-tab="downloads" type="button">资料下载</button>
      </nav>

      <div class="header-right" id="headerRight">
        <span class="pill-stat" id="headerWrongStat">错题本 0</span>
      </div>
    </div>
  </header>

  <!-- 手机端吸顶 4 栏导航 -->
  <nav class="mobile-tabbar" aria-label="手机端快捷导航">
    <button class="tab-item active" data-tab="guide" type="button">
      <span class="tab-txt">冲刺指南</span>
    </button>
    <button class="tab-item" data-tab="handbook" type="button">
      <span class="tab-txt">通关宝典</span>
    </button>
    <button class="tab-item" data-tab="exam" type="button">
      <span class="tab-txt">刷题模考</span>
    </button>
    <button class="tab-item" data-tab="downloads" type="button">
      <span class="tab-txt">资料下载</span>
    </button>
  </nav>

  <main class="app-main">
    <!-- TAB 1: 冲刺指南 -->
    <section id="view-guide" class="view-pane active" aria-label="2天冲刺作战指南">
      <div class="hero-strip">
        <div class="hero-kicker">Alibaba Cloud ACA · V2.4.2 认证冲刺</div>
        <h1>先把这套路线看懂，再花 4 小时稳拿 80+</h1>
        <p>完整收录 217 题原题库与官网 20 道真实模拟原题（去重后 235 题，4 套 50 题全真卷 + 1 套 35 题补漏卷），不考写代码、不考底层数学公式，电脑手机随时刷。</p>
        <div class="hero-metrics" id="heroMetrics" aria-label="实时刷题进度">
          <div class="hm-cell"><div class="hm-num" id="hmTotal">235</div><div class="hm-lbl">真题总数</div></div>
          <div class="hm-cell"><div class="hm-num" id="hmDone">0</div><div class="hm-lbl">累计已刷</div></div>
          <div class="hm-cell"><div class="hm-num hm-warn" id="hmWrong">0</div><div class="hm-lbl">待灭错题</div></div>
          <div class="hm-cell"><div class="hm-num hm-ok" id="hmPassed">0/5</div><div class="hm-lbl">已通关卷</div></div>
        </div>
        <div class="hero-actions">
          <button class="btn-primary m-press" type="button" data-jump-tab="exam">立即开始刷题（235 题）<span class="m-arrow" aria-hidden="true"> →</span></button>
          <button class="btn-outline m-press" type="button" data-jump-tab="handbook">查看大白话通关宝典</button>
        </div>
      </div>
      <article id="guideArticle" class="doc-card prose"></article>
    </section>

    <!-- TAB 2: 通关宝典 -->
    <section id="view-handbook" class="view-pane" aria-label="零基础大白话通关宝典">
      <div class="handbook-toolbar">
        <div class="search-box">
          <input id="hbSearchInput" type="search" placeholder="搜索考点关键词，如：谄媚、LoRA、MCP、Skill、RIDE..." autocomplete="off" />
          <button id="hbSearchClear" type="button" class="btn-ghost" hidden>清除</button>
        </div>
        <button id="hbTocToggle" type="button" class="btn-outline mobile-only">目录跳转</button>
      </div>
      <div id="hbSearchMeta" class="search-meta" hidden></div>

      <div class="handbook-grid">
        <aside class="toc-sidebar" id="hbTocSidebar" aria-label="宝典章节目录">
          <div class="toc-head">
            <span>章节速跳</span>
            <button id="hbTocClose" type="button" class="btn-ghost mobile-only">关闭</button>
          </div>
          <nav id="hbTocList" class="toc-list"></nav>
        </aside>
        <article id="handbookArticle" class="doc-card prose"></article>
      </div>
    </section>

    <!-- TAB 3: 刷题模考与解析 -->
    <section id="view-exam" class="view-pane" aria-label="模拟试卷与全真考试系统">
      <div class="exam-top-card">
        <div class="paper-tabs" id="paperTabs" role="tablist" aria-label="选择试卷"></div>
        <div class="exam-controls-row">
          <div class="mode-switch" role="group" aria-label="刷题模式">
            <button type="button" class="mode-chip active" data-exam-mode="exam">计时模考</button>
            <button type="button" class="mode-chip" data-exam-mode="study">背题模式</button>
            <button type="button" class="mode-chip" data-exam-mode="review">全卷与解析</button>
          </div>
          <div class="exam-right-tools">
            <span id="timerDisplay" class="timer-pill">60:00</span>
            <button id="submitExamBtn" type="button" class="btn-primary btn-sm m-press">交卷批改</button>
            <button id="resetExamBtn" type="button" class="btn-outline btn-sm m-press">重做</button>
          </div>
        </div>
        <div id="paperSubtitle" class="paper-sub-note"></div>
      </div>

      <!-- 交卷成绩横幅 -->
      <div id="scoreBanner" class="score-banner" hidden>
        <div>
          <div id="scoreHeading" class="score-heading"></div>
          <div id="scoreSub" class="score-sub"></div>
        </div>
        <div id="scoreValue" class="score-value">0 分</div>
      </div>

      <!-- 单题刷题视图（计时模考 / 背题模式） -->
      <div id="singleExamView" class="exam-layout">
        <div id="questionCard" class="question-card" data-qtype="single">
          <div class="q-progress-track" aria-hidden="true"><div id="examProgressFill" class="q-progress-fill"></div></div>
          <div class="q-tags">
            <span id="qIdxTag" class="badge badge-idx"></span>
            <span id="qTypeTag" class="badge"></span>
            <span id="qModTag" class="badge"></span>
            <span id="qSrcTag" class="badge badge-warm"></span>
          </div>
          <h2 id="qStem" class="q-stem"></h2>
          <div id="optContainer" class="opt-stack"></div>

          <div id="expPanel" class="exp-panel" hidden>
            <div id="expAnswerLine" class="exp-answer-line"></div>
            <p id="expBody" class="exp-body"></p>
          </div>

          <div class="desktop-q-actions">
            <div class="btn-group">
              <button id="prevQBtn" type="button" class="btn-outline m-press">← 上一题</button>
              <button id="nextQBtn" type="button" class="btn-dark m-press">下一题 →</button>
              <button id="flagQBtn" type="button" class="btn-outline m-press">标记存疑</button>
            </div>
            <button id="revealQBtn" type="button" class="btn-ghost m-press">查看/隐藏本题解析</button>
          </div>
          <div class="kbd-hint" aria-hidden="true">快捷键：<kbd>A</kbd>–<kbd>D</kbd> 选答案 · <kbd>←</kbd> <kbd>→</kbd> 切题 · <kbd>Space</kbd> 看解析</div>
        </div>

        <aside class="sheet-sidebar" id="sheetSidebar">
          <div class="sheet-head">
            <span>答题卡</span>
            <button id="sheetCloseBtn" type="button" class="btn-ghost mobile-only">收起</button>
          </div>
          <div class="sheet-stats">
            <div class="stat-box"><div id="stAns" class="stat-num">0/50</div><div class="stat-lbl">已答</div></div>
            <div class="stat-box"><div id="stFlag" class="stat-num">0</div><div class="stat-lbl">存疑</div></div>
            <div class="stat-box"><div id="stWrong" class="stat-num">0</div><div class="stat-lbl">累计错题</div></div>
          </div>
          <div class="sheet-filter-row">
            <button id="onlyWrongBtn" type="button" class="btn-outline btn-sm" style="flex:1">只看错题</button>
            <button id="clearWrongBtn" type="button" class="btn-ghost btn-sm">清错题本</button>
          </div>
          <div class="sheet-legend">
            <span><i class="dot dot-ans"></i>已答</span>
            <span><i class="dot dot-ok"></i>正确</span>
            <span><i class="dot dot-err"></i>错误</span>
            <span><i class="dot dot-flag"></i>存疑</span>
          </div>
          <div id="sheetGrid" class="sheet-grid"></div>
        </aside>
      </div>

      <!-- 全卷与解析视图 -->
      <div id="fullReviewView" class="review-wrap" hidden>
        <div class="review-toolbar">
          <label class="toggle-label"><input type="checkbox" id="reviewShowAnsToggle" checked /> 显示标准答案与大白话精析</label>
          <button id="reviewOnlyWrongBtn" type="button" class="btn-outline btn-sm">仅看错题本题目</button>
        </div>
        <div id="reviewKeyCard" class="doc-card key-card"></div>
        <div id="reviewQuestionsList" class="review-list"></div>
      </div>

      <!-- 手机端刷题底部操作条 -->
      <div id="mobileExamBar" class="mobile-exam-bar" hidden>
        <button id="mPrevBtn" type="button" class="m-bar-btn">上一题</button>
        <button id="mFlagBtn" type="button" class="m-bar-btn">存疑</button>
        <button id="mRevealBtn" type="button" class="m-bar-btn">解析</button>
        <button id="mSheetBtn" type="button" class="m-bar-btn">答题卡 <span id="mProgressTxt">1/50</span></button>
        <button id="mNextBtn" type="button" class="m-bar-btn m-bar-primary">下一题</button>
      </div>
    </section>

    <!-- TAB 4: 资料下载 -->
    <section id="view-downloads" class="view-pane" aria-label="原始资料与离线包下载">
      <div class="doc-card">
        <h2 style="margin-top:0">离线资料包与官方原件下载</h2>
        <p class="muted">以下文件均直接托管在本站，手机或电脑均可一键下载保存，断网也能继续复习。</p>
        <div id="downloadsList" class="download-grid"></div>
        <hr class="soft-hr" />
        <h3>官网 V2.4.2 全部 11 课时对照与考纲权重</h3>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>认证模块</th><th>考纲占比</th><th>50 题卷题量</th><th>对应官网课时</th></tr>
            </thead>
            <tbody>
              <tr><td><strong>大模型概念</strong></td><td>18%</td><td>约 7～9 题</td><td>课时 1、课时 2</td></tr>
              <tr><td><strong>提示词工程</strong></td><td>20%</td><td>约 6～10 题</td><td>课时 3</td></tr>
              <tr><td><strong>增强大模型应用的能力</strong></td><td>22%</td><td>约 8～11 题</td><td>课时 4</td></tr>
              <tr><td><strong>大模型微调</strong></td><td>12%</td><td>约 6～8 题</td><td>课时 5</td></tr>
              <tr><td><strong>大模型 Agent</strong></td><td>16%</td><td>约 8～9 题</td><td>课时 6、7、8、9</td></tr>
              <tr><td><strong>大模型安全合规</strong></td><td>12%</td><td>约 6～9 题</td><td>课时 10、11</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>
  </main>

  <!-- 手机端遮罩 -->
  <div id="drawerBackdrop" class="drawer-backdrop" hidden></div>

  <script src="./app.js"></script>
</body>
</html>
"""
(DIST_DIR / "index.html").write_text(INDEX_HTML, encoding="utf-8")

# Write styles.css (Mobile-First + Warm Paper + Zero transition: all)
STYLES_CSS = """
:root {
  /* Porcelain & Cobalt — Apple HIG / Linear Light Clarity */
  --bg-page: #f4f6fa;
  --bg-card: #ffffff;
  --bg-subtle: #edf1f7;
  --bg-soft-blue: #eff5ff;
  --ink-main: #0f172a;
  --ink-body: #334155;
  --ink-muted: #64748b;
  --line-soft: #e2e8f0;
  --line-strong: #cbd5e1;
  --brand: #2563eb;
  --brand-hover: #1d4ed8;
  --brand-soft: #eff6ff;
  --brand-ring: rgba(37, 99, 235, 0.16);
  --brand-ink: #ffffff;
  --multi-accent: #7c3aed;
  --multi-soft: #f5f3ff;
  --ok-bg: #ecfdf5;
  --ok-ink: #047857;
  --ok-line: #6ee7b7;
  --err-bg: #fff1f2;
  --err-ink: #be123c;
  --err-line: #fda4af;
  --warn-bg: #fffbeb;
  --warn-ink: #b45309;
  --warn-line: #fcd34d;

  --radius-lg: 18px;
  --radius-md: 12px;
  --radius-sm: 8px;
  --shadow-card: 0 1px 2px rgba(15, 23, 42, 0.04), 0 6px 20px rgba(15, 23, 42, 0.035);
  --shadow-float: 0 10px 30px rgba(15, 23, 42, 0.08);

  /* Precise Motion Tokens (zero overshoot, composited properties only) */
  --dur-instant: 90ms;
  --dur-fast: 150ms;
  --dur-base: 220ms;
  --dur-moderate: 280ms;
  --ease-enter: cubic-bezier(0.05, 0.7, 0.1, 1);
  --ease-out-quick: cubic-bezier(0.22, 1, 0.36, 1);
  --ease-spring-snappy: linear(0, 0.0278, 0.0946, 0.1813, 0.2756, 0.3696, 0.4587, 0.5402, 0.6129, 0.6767, 0.7317, 0.7786, 0.8183, 0.8515, 0.8792, 0.9021, 0.9209, 0.9363, 0.9488, 0.959, 0.9673, 0.9739, 0.9793, 0.9836, 0.987, 0.9897, 0.9919, 0.9936, 1);
  --press-scale: 0.975;

  /* Claude-Style Editorial Serif (Newsreader + Noto Serif SC via fast CN CDN, ZERO jagged SimSun!) + Crisp UI Sans */
  --font-claude: "Newsreader", "Noto Serif SC", "Source Han Serif CN", "Georgia", "PingFang SC", "Microsoft YaHei UI", serif;
  --font-display: var(--font-claude);
  --font-sans: "PingFang SC", "HarmonyOS Sans SC", "Hiragino Sans GB", "Microsoft YaHei UI", "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
  --font-mono: "SF Mono", "Cascadia Mono", "JetBrains Mono", "Consolas", ui-monospace, monospace;
}

* { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }

html, body {
  margin: 0;
  padding: 0;
  background: var(--bg-page);
  color: var(--ink-main);
  font-family: var(--font-sans);
  font-size: 15px;
  line-height: 1.65;
  overflow-x: hidden;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  text-rendering: optimizeLegibility;
}

/* Header — Frosted Apple Navigation */
.site-header {
  position: sticky;
  top: 0;
  z-index: 30;
  background: rgba(255, 255, 255, 0.84);
  backdrop-filter: saturate(180%) blur(16px);
  -webkit-backdrop-filter: saturate(180%) blur(16px);
  border-bottom: 1px solid rgba(226, 232, 240, 0.85);
}
.header-inner {
  max-width: 1160px;
  margin: 0 auto;
  padding: 11px 18px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
}
.brand {
  display: flex;
  align-items: center;
  gap: 11px;
  min-width: 0;
}
.brand-mark {
  flex-shrink: 0;
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: linear-gradient(145deg, #3b82f6 0%, #1d4ed8 100%);
  color: #ffffff;
  font-family: var(--font-mono);
  font-weight: 700;
  font-size: 12px;
  letter-spacing: 0.04em;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 8px rgba(37, 99, 235, 0.28);
}
.brand-copy { min-width: 0; }
.brand-name {
  font-family: var(--font-display);
  font-weight: 700;
  font-size: 15.5px;
  letter-spacing: -0.015em;
  line-height: 1.25;
  color: var(--ink-main);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.brand-sub {
  font-size: 12px;
  color: var(--ink-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* Segmented Desktop Pill Nav */
.desktop-nav {
  display: flex;
  gap: 3px;
  padding: 4px;
  border-radius: 999px;
  background: var(--bg-subtle);
  border: 1px solid rgba(203, 213, 225, 0.55);
}
.nav-pill {
  border: none;
  background: transparent;
  color: var(--ink-muted);
  font-family: var(--font-sans);
  font-size: 13.5px;
  font-weight: 600;
  padding: 6px 15px;
  border-radius: 999px;
  cursor: pointer;
  transition: background-color var(--dur-fast) var(--ease-out-quick),
              color var(--dur-fast) var(--ease-out-quick),
              box-shadow var(--dur-fast) var(--ease-out-quick);
}
.nav-pill.active {
  background: #ffffff;
  color: var(--ink-main);
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.10);
}
@media (hover: hover) {
  .nav-pill:not(.active):hover {
    color: var(--ink-main);
  }
}

.pill-stat {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: 12px;
  font-weight: 600;
  padding: 5px 11px;
  border-radius: 999px;
  background: var(--err-bg);
  color: var(--err-ink);
  border: 1px solid var(--err-line);
  white-space: nowrap;
}

/* Main container */
.app-main {
  max-width: 1160px;
  margin: 0 auto;
  padding: 22px 18px 64px;
}
.view-pane { display: none; }
.view-pane.active { display: block; }

/* Hero Card */
.hero-strip {
  background: linear-gradient(135deg, #ffffff 0%, #f8fbff 60%, #eff5ff 100%);
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-lg);
  padding: 28px 30px;
  margin-bottom: 18px;
  box-shadow: var(--shadow-card);
}
.hero-kicker {
  display: inline-flex;
  align-items: center;
  font-family: var(--font-mono);
  font-size: 11.5px;
  font-weight: 600;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  color: var(--brand);
  background: var(--brand-soft);
  border: 1px solid rgba(37, 99, 235, 0.18);
  padding: 4px 10px;
  border-radius: 999px;
  margin-bottom: 12px;
}
.hero-strip h1 {
  margin: 0 0 10px;
  font-family: var(--font-display);
  font-size: clamp(22px, 3.2vw, 30px);
  font-weight: 700;
  letter-spacing: -0.025em;
  line-height: 1.25;
  color: var(--ink-main);
  text-wrap: balance;
}
.hero-strip p {
  margin: 0;
  max-width: 68ch;
  color: var(--ink-body);
  font-size: 14.5px;
  line-height: 1.72;
}
.hero-metrics {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  margin: 20px 0 22px;
}
.hm-cell {
  background: rgba(255, 255, 255, 0.92);
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-md);
  padding: 12px 14px;
  min-width: 0;
}
.hm-num {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: 22px;
  font-weight: 700;
  line-height: 1.2;
  letter-spacing: -0.02em;
  color: var(--ink-main);
}
.hm-num.hm-warn { color: var(--err-ink); }
.hm-num.hm-ok { color: var(--ok-ink); }
.hm-lbl {
  font-size: 12px;
  font-weight: 500;
  color: var(--ink-muted);
  margin-top: 3px;
}
.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

/* Buttons */
.btn-primary, .btn-outline, .btn-dark, .btn-ghost {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  font-family: var(--font-sans);
  font-size: 14px;
  font-weight: 600;
  padding: 10px 18px;
  border-radius: 10px;
  cursor: pointer;
  border: 1px solid transparent;
  transition: transform var(--dur-base) var(--ease-spring-snappy),
              background-color var(--dur-fast) var(--ease-out-quick),
              border-color var(--dur-fast) var(--ease-out-quick),
              color var(--dur-fast) var(--ease-out-quick),
              box-shadow var(--dur-fast) var(--ease-out-quick);
}
.btn-sm { padding: 7px 12px; font-size: 13px; border-radius: 8px; }
.btn-primary {
  background: var(--brand);
  color: var(--brand-ink);
  box-shadow: 0 1px 2px rgba(37, 99, 235, 0.25);
}
.btn-dark {
  background: var(--ink-main);
  color: #ffffff;
}
.btn-outline {
  background: #ffffff;
  color: var(--ink-main);
  border-color: var(--line-strong);
}
.btn-ghost {
  background: transparent;
  color: var(--ink-muted);
}
.btn-active {
  background: var(--brand-soft) !important;
  color: var(--brand) !important;
  border-color: rgba(37, 99, 235, 0.4) !important;
}
.m-press:active,
.opt-btn:active,
.paper-tab:active,
.mode-chip:active,
.s-btn:active {
  transform: scale(var(--press-scale));
  transition-duration: var(--dur-instant);
}
.btn-primary .m-arrow {
  display: inline-block;
  transition: transform var(--dur-fast) var(--ease-out-quick);
}
@media (hover: hover) {
  .btn-primary:hover { background: var(--brand-hover); }
  .btn-primary:hover .m-arrow { transform: translateX(3px); }
  .btn-dark:hover { background: #1e293b; }
  .btn-outline:hover { border-color: var(--brand); color: var(--brand); background: var(--brand-soft); }
  .btn-ghost:hover { background: var(--bg-subtle); color: var(--ink-main); }
}

/* Cards & Prose */
.doc-card {
  background: var(--bg-card);
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-lg);
  padding: 26px 30px;
  box-shadow: var(--shadow-card);
}
.muted { color: var(--ink-muted); }
.soft-hr { border: none; border-top: 1px solid var(--line-soft); margin: 24px 0; }

.prose h1 {
  font-family: var(--font-display);
  font-size: 24px;
  font-weight: 700;
  letter-spacing: -0.02em;
  margin: 0 0 14px;
  line-height: 1.3;
  color: var(--ink-main);
}
.prose h2 {
  font-family: var(--font-display);
  font-size: 19px;
  font-weight: 700;
  letter-spacing: -0.015em;
  margin: 28px 0 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--line-soft);
  color: var(--ink-main);
  scroll-margin-top: 76px;
}
.prose h3 {
  font-size: 16px;
  font-weight: 700;
  margin: 20px 0 8px;
  color: var(--ink-main);
  scroll-margin-top: 76px;
}
.prose p { margin: 10px 0; color: var(--ink-body); line-height: 1.76; }
.prose ul, .prose ol { margin: 10px 0; padding-left: 22px; color: var(--ink-body); }
.prose li { margin: 6px 0; line-height: 1.72; }
.prose strong { color: var(--ink-main); font-weight: 600; }
.prose blockquote {
  margin: 14px 0;
  padding: 12px 16px;
  border-left: 3px solid var(--brand);
  background: var(--bg-soft-blue);
  border-radius: 0 10px 10px 0;
  color: var(--ink-body);
}
.prose code {
  font-family: var(--font-mono);
  font-size: 0.88em;
  background: var(--bg-subtle);
  color: #1e40af;
  padding: 2px 6px;
  border-radius: 5px;
}
.prose pre {
  background: #0f172a;
  color: #e2e8f0;
  padding: 14px 16px;
  border-radius: 12px;
  overflow-x: auto;
  font-family: var(--font-mono);
  font-size: 13px;
  line-height: 1.6;
}
.prose pre code { background: transparent; color: inherit; padding: 0; }
.table-wrap { overflow-x: auto; margin: 14px 0; border: 1px solid var(--line-soft); border-radius: 10px; }
.prose table { width: 100%; border-collapse: collapse; font-size: 14px; }
.prose th, .prose td {
  padding: 10px 12px;
  border-bottom: 1px solid var(--line-soft);
  text-align: left;
  vertical-align: top;
}
.prose tr:last-child td { border-bottom: none; }
.prose th {
  background: #f8fafc;
  font-weight: 600;
  color: var(--ink-main);
}
.decision-tree {
  background: #f8fbff;
  border: 1px solid rgba(37, 99, 235, 0.2);
  border-radius: 12px;
  padding: 14px 16px;
  margin: 14px 0;
}
mark.hl {
  background: #fef08a;
  color: var(--ink-main);
  padding: 0 2px;
  border-radius: 3px;
}

/* Handbook Layout */
.handbook-toolbar {
  display: flex;
  gap: 10px;
  margin-bottom: 14px;
}
.search-box {
  flex: 1;
  display: flex;
  gap: 8px;
  background: #ffffff;
  border: 1px solid var(--line-strong);
  border-radius: 11px;
  padding: 4px 8px;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
}
.search-box:focus-within {
  border-color: var(--brand);
  box-shadow: 0 0 0 3px var(--brand-ring);
}
.search-box input {
  flex: 1;
  border: none;
  outline: none;
  background: transparent;
  font-family: var(--font-sans);
  font-size: 14px;
  color: var(--ink-main);
  padding: 6px 6px;
  min-width: 0;
}
.search-meta {
  font-size: 13px;
  color: var(--ink-muted);
  margin-bottom: 12px;
}
.handbook-grid {
  display: grid;
  grid-template-columns: 248px minmax(0, 1fr);
  gap: 18px;
  align-items: start;
}
.toc-sidebar {
  position: sticky;
  top: 76px;
  background: var(--bg-card);
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-lg);
  padding: 14px;
  max-height: calc(100vh - 96px);
  overflow-y: auto;
  box-shadow: var(--shadow-card);
}
.toc-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 700;
  font-size: 13.5px;
  color: var(--ink-main);
  padding: 2px 6px 10px;
  border-bottom: 1px solid var(--line-soft);
  margin-bottom: 8px;
}
.toc-list { display: flex; flex-direction: column; gap: 2px; }
.toc-link {
  display: block;
  text-decoration: none;
  color: var(--ink-body);
  font-size: 13px;
  padding: 6px 8px;
  border-radius: 7px;
  line-height: 1.4;
  transition: background-color var(--dur-fast) var(--ease-out-quick), color var(--dur-fast) var(--ease-out-quick);
}
.toc-link.lvl-3 { padding-left: 18px; font-size: 12.5px; color: var(--ink-muted); }
@media (hover: hover) {
  .toc-link:hover { background: var(--brand-soft); color: var(--brand); }
}

/* Exam Top Control Bar */
.exam-top-card {
  background: var(--bg-card);
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-lg);
  padding: 16px 18px;
  margin-bottom: 16px;
  box-shadow: var(--shadow-card);
}
.paper-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 14px;
}
.paper-tab {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  border: 1px solid var(--line-soft);
  background: #f8fafc;
  color: var(--ink-body);
  font-family: var(--font-sans);
  font-size: 13px;
  font-weight: 600;
  padding: 7px 12px;
  border-radius: 10px;
  cursor: pointer;
  transition: transform var(--dur-base) var(--ease-spring-snappy),
              background-color var(--dur-fast) var(--ease-out-quick),
              border-color var(--dur-fast) var(--ease-out-quick),
              color var(--dur-fast) var(--ease-out-quick);
}
.paper-tab.active {
  background: var(--brand);
  border-color: var(--brand);
  color: #ffffff;
  box-shadow: 0 2px 8px rgba(37, 99, 235, 0.24);
}
@media (hover: hover) {
  .paper-tab:not(.active):hover {
    border-color: rgba(37, 99, 235, 0.45);
    background: var(--brand-soft);
    color: var(--brand);
  }
}
.pt-badge {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: 11px;
  font-weight: 600;
  padding: 1px 6px;
  border-radius: 999px;
  background: #e2e8f0;
  color: var(--ink-body);
}
.paper-tab.active .pt-badge {
  background: rgba(255, 255, 255, 0.22);
  color: #ffffff;
}
.pt-badge.pass { background: var(--ok-bg); color: var(--ok-ink); }
.pt-badge.fail { background: var(--err-bg); color: var(--err-ink); }
.pt-badge.doing { background: var(--brand-soft); color: var(--brand); }
.paper-tab.active .pt-badge.pass { background: #10b981; color: #ffffff; }
.paper-tab.active .pt-badge.fail { background: #f43f5e; color: #ffffff; }
.paper-tab.active .pt-badge.doing { background: rgba(255, 255, 255, 0.26); color: #ffffff; }

.exam-controls-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}
.mode-switch {
  display: inline-flex;
  gap: 3px;
  background: var(--bg-subtle);
  padding: 3px;
  border-radius: 10px;
}
.mode-chip {
  border: none;
  background: transparent;
  color: var(--ink-muted);
  font-family: var(--font-sans);
  font-size: 13px;
  font-weight: 600;
  padding: 6px 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: background-color var(--dur-fast) var(--ease-out-quick),
              color var(--dur-fast) var(--ease-out-quick),
              box-shadow var(--dur-fast) var(--ease-out-quick);
}
.mode-chip.active {
  background: #ffffff;
  color: var(--ink-main);
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.08);
}
.exam-right-tools {
  display: flex;
  align-items: center;
  gap: 8px;
}
.timer-pill {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: 13.5px;
  font-weight: 700;
  padding: 6px 12px;
  border-radius: 9px;
  background: #f8fafc;
  color: var(--ink-main);
  border: 1px solid var(--line-strong);
}
.timer-pill.urgent {
  background: var(--err-bg);
  color: var(--err-ink);
  border-color: var(--err-line);
}
.paper-sub-note {
  margin-top: 10px;
  font-size: 12.5px;
  color: var(--ink-muted);
}

/* Score Banner */
.score-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 16px 20px;
  border-radius: var(--radius-md);
  margin-bottom: 16px;
  border: 1px solid transparent;
}
.score-banner.pass { background: var(--ok-bg); border-color: var(--ok-line); color: var(--ok-ink); }
.score-banner.fail { background: var(--err-bg); border-color: var(--err-line); color: var(--err-ink); }
.score-heading { font-family: var(--font-display); font-weight: 700; font-size: 16px; }
.score-sub { font-size: 13px; opacity: 0.9; margin-top: 3px; }
.score-value {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: 26px;
  font-weight: 700;
  letter-spacing: -0.02em;
  white-space: nowrap;
}

/* Exam Grid & Question Card */
.exam-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 288px;
  gap: 18px;
  align-items: start;
}
.question-card {
  position: relative;
  overflow: hidden;
  background: var(--bg-card);
  border: 1px solid var(--line-soft);
  border-top: 3px solid var(--brand);
  border-radius: var(--radius-lg);
  padding: 24px 26px;
  box-shadow: var(--shadow-card);
}
.question-card[data-qtype="multi"] {
  border-top-color: var(--multi-accent);
}
.q-progress-track {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
  background: var(--bg-subtle);
}
.q-progress-fill {
  width: 100%;
  height: 100%;
  background: var(--brand);
  transform-origin: left center;
  transform: scaleX(0);
  transition: transform var(--dur-moderate) var(--ease-spring-snappy);
}
.question-card[data-qtype="multi"] .q-progress-fill {
  background: var(--multi-accent);
}

.q-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
  margin-bottom: 14px;
}
.badge {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: 12px;
  font-weight: 600;
  padding: 3px 9px;
  border-radius: 6px;
  background: var(--bg-subtle);
  color: var(--ink-body);
}
.badge-idx { background: var(--ink-main); color: #ffffff; }
.badge-single { background: var(--brand-soft); color: var(--brand); }
.badge-multi { background: var(--multi-soft); color: var(--multi-accent); }
.badge-warm { background: var(--warn-bg); color: var(--warn-ink); }

.q-stem {
  margin: 0 0 20px;
  font-family: var(--font-display);
  font-size: 17px;
  font-weight: 600;
  line-height: 1.72;
  color: var(--ink-main);
  letter-spacing: -0.005em;
}

/* Options */
.opt-stack { display: flex; flex-direction: column; gap: 10px; }
.opt-btn {
  width: 100%;
  text-align: left;
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 13px 15px;
  border-radius: 12px;
  border: 1px solid var(--line-soft);
  background: #ffffff;
  color: var(--ink-main);
  font-family: var(--font-sans);
  font-size: 15px;
  line-height: 1.6;
  cursor: pointer;
  transition: transform var(--dur-base) var(--ease-spring-snappy),
              background-color var(--dur-fast) var(--ease-out-quick),
              border-color var(--dur-fast) var(--ease-out-quick),
              box-shadow var(--dur-fast) var(--ease-out-quick);
}
.opt-key {
  flex-shrink: 0;
  width: 26px;
  height: 26px;
  border-radius: 8px;
  background: var(--bg-subtle);
  color: var(--ink-body);
  font-family: var(--font-mono);
  font-size: 12.5px;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-top: 1px;
  transition: background-color var(--dur-fast) var(--ease-out-quick), color var(--dur-fast) var(--ease-out-quick);
}
@media (hover: hover) {
  .opt-btn:hover {
    border-color: rgba(37, 99, 235, 0.5);
    background: #fafcff;
    box-shadow: 0 2px 8px rgba(37, 99, 235, 0.06);
  }
}
.opt-btn.selected {
  background: var(--brand-soft);
  border-color: var(--brand);
  box-shadow: 0 0 0 1px var(--brand);
}
.opt-btn.selected .opt-key {
  background: var(--brand);
  color: #ffffff;
}
.opt-btn.correct {
  background: var(--ok-bg);
  border-color: var(--ok-line);
}
.opt-btn.correct .opt-key {
  background: var(--ok-ink);
  color: #ffffff;
}
.opt-btn.wrong {
  background: var(--err-bg);
  border-color: var(--err-line);
}
.opt-btn.wrong .opt-key {
  background: var(--err-ink);
  color: #ffffff;
}

/* Explanation Panel */
.exp-panel {
  margin-top: 18px;
  padding: 15px 18px;
  border-radius: 12px;
  background: #f8fafc;
  border: 1px solid var(--line-soft);
  border-left: 3px solid var(--brand);
}
@keyframes q-rise {
  from { opacity: 0; transform: translateY(6px); }
  to { opacity: 1; transform: none; }
}
.exp-panel:not([hidden]) {
  animation: q-rise 200ms var(--ease-enter) both;
}
.exp-answer-line {
  font-family: var(--font-mono);
  font-size: 13.5px;
  font-weight: 700;
  color: var(--ink-main);
  margin-bottom: 6px;
}
.exp-body {
  margin: 0;
  font-size: 14.5px;
  line-height: 1.75;
  color: var(--ink-body);
}

.desktop-q-actions {
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid var(--line-soft);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}
.btn-group { display: flex; flex-wrap: wrap; gap: 8px; }

.kbd-hint {
  display: none;
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px dashed var(--line-soft);
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--ink-muted);
}
.kbd-hint kbd {
  display: inline-block;
  padding: 1px 6px;
  border-radius: 5px;
  background: #f8fafc;
  border: 1px solid var(--line-strong);
  color: var(--ink-main);
  font-family: var(--font-mono);
  font-size: 11px;
  box-shadow: 0 1px 0 var(--line-strong);
}
@media (hover: hover) and (min-width: 900px) {
  .kbd-hint { display: block; }
}

/* Sheet Sidebar */
.sheet-sidebar {
  position: sticky;
  top: 76px;
  background: var(--bg-card);
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-lg);
  padding: 16px;
  box-shadow: var(--shadow-card);
}
.sheet-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 700;
  font-size: 14.5px;
  margin-bottom: 12px;
}
.sheet-stats {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 7px;
  margin-bottom: 12px;
}
.stat-box {
  background: #f8fafc;
  border: 1px solid var(--line-soft);
  border-radius: 10px;
  padding: 8px 6px;
  text-align: center;
}
.stat-num {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: 15px;
  font-weight: 700;
  color: var(--ink-main);
}
.stat-lbl { font-size: 11px; color: var(--ink-muted); margin-top: 2px; }
.sheet-filter-row { display: flex; gap: 6px; margin-bottom: 10px; }
.sheet-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  font-size: 11.5px;
  color: var(--ink-muted);
  margin-bottom: 10px;
}
.dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 4px;
}
.dot-ans { background: var(--brand); }
.dot-ok { background: var(--ok-ink); }
.dot-err { background: var(--err-ink); }
.dot-flag { background: var(--warn-ink); }

.sheet-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 6px;
  max-height: 370px;
  overflow-y: auto;
  padding-right: 2px;
}
.s-btn {
  border: 1px solid var(--line-soft);
  background: #ffffff;
  color: var(--ink-body);
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: 12.5px;
  font-weight: 600;
  height: 34px;
  border-radius: 8px;
  cursor: pointer;
  transition: transform var(--dur-base) var(--ease-spring-snappy),
              background-color var(--dur-fast) var(--ease-out-quick),
              border-color var(--dur-fast) var(--ease-out-quick);
}
.s-btn.current {
  border-color: var(--ink-main);
  box-shadow: 0 0 0 2px rgba(15, 23, 42, 0.14);
  font-weight: 700;
}
.s-btn.answered { background: var(--brand-soft); border-color: rgba(37, 99, 235, 0.4); color: var(--brand); }
.s-btn.right { background: var(--ok-bg); border-color: var(--ok-line); color: var(--ok-ink); }
.s-btn.bad { background: var(--err-bg); border-color: var(--err-line); color: var(--err-ink); }
.s-btn.flagged { box-shadow: inset 0 -3px 0 var(--warn-ink); }
.s-btn.hidden-q { opacity: 0.2; }

/* Full Review Mode */
.review-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 14px;
}
.toggle-label {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 600;
  color: var(--ink-main);
  cursor: pointer;
}
.key-card { margin-bottom: 16px; padding: 18px 20px; }
.review-list { display: flex; flex-direction: column; gap: 14px; }
.rev-item {
  background: var(--bg-card);
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-md);
  padding: 18px 20px;
  box-shadow: var(--shadow-card);
}
.rev-stem { font-weight: 600; font-size: 15.5px; margin: 8px 0 10px; color: var(--ink-main); line-height: 1.65; }
.rev-opts { list-style: none; padding: 0; margin: 0 0 10px; display: flex; flex-direction: column; gap: 6px; }
.rev-opts li { padding: 7px 11px; border-radius: 8px; background: #f8fafc; font-size: 14px; color: var(--ink-body); }
.rev-opts li.is-ans { background: var(--ok-bg); color: var(--ok-ink); font-weight: 600; }
.rev-exp { font-size: 13.5px; color: var(--ink-body); background: #f8fafc; padding: 10px 12px; border-radius: 8px; border-left: 3px solid var(--brand); line-height: 1.7; }

/* Downloads */
.download-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
  margin-top: 16px;
}
.download-card {
  background: #f8fafc;
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-md);
  padding: 18px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 12px;
}
.download-card h3 { margin: 0 0 4px; font-size: 16px; color: var(--ink-main); }
.download-card p { margin: 0; font-size: 13.5px; color: var(--ink-muted); line-height: 1.6; }
.dl-meta { font-family: var(--font-mono); font-size: 12px; color: var(--ink-muted); }

/* Mobile & Responsive */
.mobile-only { display: none; }
.mobile-tabbar, .mobile-exam-bar { display: none; }
.drawer-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.36);
  backdrop-filter: blur(2px);
  z-index: 40;
}

@media (max-width: 899px) {
  .desktop-nav { display: none; }
  .mobile-only { display: inline-flex; }
  .app-main { padding: 14px 12px 110px; }
  .hero-strip { padding: 20px 18px; }
  .hero-metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .doc-card { padding: 18px 16px; }
  .handbook-grid, .exam-layout, .download-grid { grid-template-columns: minmax(0, 1fr); }
  .desktop-q-actions { display: none; }
  .question-card { padding: 18px 16px; }

  .toc-sidebar, .sheet-sidebar {
    position: fixed;
    left: 0;
    right: 0;
    bottom: 0;
    top: auto;
    z-index: 50;
    max-height: 74vh;
    border-radius: 18px 18px 0 0;
    box-shadow: var(--shadow-float);
    transform: translateY(105%);
    transition: transform var(--dur-moderate) var(--ease-enter);
    padding-bottom: calc(16px + env(safe-area-inset-bottom, 0px));
  }
  .toc-sidebar.open, .sheet-sidebar.open { transform: translateY(0); }

  .mobile-tabbar {
    position: sticky;
    top: 58px;
    z-index: 29;
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 5px;
    padding: 7px 10px;
    background: rgba(255, 255, 255, 0.94);
    backdrop-filter: blur(12px);
    border-bottom: 1px solid var(--line-soft);
  }
  .tab-item {
    border: 1px solid transparent;
    border-radius: 9px;
    background: var(--bg-subtle);
    padding: 7px 4px;
    font-family: var(--font-sans);
    font-size: 12.5px;
    font-weight: 600;
    color: var(--ink-muted);
    cursor: pointer;
  }
  .tab-item.active {
    background: var(--brand);
    color: #ffffff;
  }

  .mobile-exam-bar {
    position: fixed;
    left: 10px;
    right: 10px;
    bottom: calc(64px + env(safe-area-inset-bottom, 0px));
    z-index: 35;
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 6px;
    padding: 8px;
    border-radius: 14px;
    background: rgba(255, 255, 255, 0.96);
    backdrop-filter: blur(12px);
    border: 1px solid var(--line-soft);
    box-shadow: var(--shadow-float);
  }
  .mobile-exam-bar[hidden] { display: none; }
  .m-bar-btn {
    border: 1px solid var(--line-soft);
    background: #f8fafc;
    color: var(--ink-main);
    font-family: var(--font-sans);
    font-size: 12px;
    font-weight: 600;
    padding: 9px 4px;
    border-radius: 9px;
    text-align: center;
    white-space: nowrap;
  }
  .m-bar-primary {
    background: var(--brand);
    border-color: var(--brand);
    color: #ffffff;
  }
}

@media (hover: none) {
  .opt-btn:hover,
  .paper-tab:not(.active):hover,
  .btn-outline:hover {
    box-shadow: none;
  }
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-property: opacity, background-color, border-color, color !important;
    transition-duration: 120ms !important;
  }
}
"""
(DIST_DIR / "styles.css").write_text(STYLES_CSS.strip() + "\n", encoding="utf-8")

# Write app.js
APP_JS = r"""
(() => {
  const LS_KEY = "aliyun_aca_llm_v242_webapp_v3";
  let DATA = null;
  let timerHandle = null;

  let state = {
    tab: "guide",
    paperIdx: 0,
    qIdx: 0,
    examMode: "exam", // exam | study | review
    onlyWrong: false,
    papersState: {},
    wrongBook: {}
  };

  function loadState() {
    try {
      const raw = localStorage.getItem(LS_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed && typeof parsed === "object") {
          state = Object.assign(state, parsed);
        }
      }
    } catch (e) {}
  }

  function saveState() {
    try {
      localStorage.setItem(LS_KEY, JSON.stringify(state));
    } catch (e) {}
  }

  function ensurePapersState() {
    DATA.papers.forEach((p) => {
      if (!state.papersState[p.key]) {
        state.papersState[p.key] = {
          answers: {},
          flags: {},
          submitted: false,
          remainingSec: 3600,
          revealed: {}
        };
      }
    });
  }

  function curPaper() { return DATA.papers[state.paperIdx]; }
  function curPState() { return state.papersState[curPaper().key]; }
  function curQ() { return curPaper().questions[state.qIdx]; }

  function isCorrect(q, userAns) {
    if (!userAns) return false;
    return userAns.split("").sort().join("") === q.answer.split("").sort().join("");
  }

  function closeDrawers() {
    document.getElementById("hbTocSidebar").classList.remove("open");
    document.getElementById("sheetSidebar").classList.remove("open");
    document.getElementById("drawerBackdrop").hidden = true;
  }

  function openDrawer(id) {
    closeDrawers();
    document.getElementById(id).classList.add("open");
    document.getElementById("drawerBackdrop").hidden = false;
  }

  function switchTab(tab) {
    const applySwitch = () => {
      state.tab = tab;
      closeDrawers();
      document.querySelectorAll(".view-pane").forEach((el) => {
        el.classList.toggle("active", el.id === `view-${tab}`);
      });
      document.querySelectorAll("[data-tab]").forEach((btn) => {
        btn.classList.toggle("active", btn.dataset.tab === tab);
      });
      updateMobileExamBarVisibility();
      saveState();
      window.scrollTo({ top: 0, behavior: "instant" });
    };
    if (document.startViewTransition && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      document.startViewTransition(applySwitch);
    } else {
      applySwitch();
    }
  }

  function renderHeroMetrics() {
    if (!DATA || !DATA.papers) return;
    let totalQ = 0, totalDone = 0, passedPapers = 0;
    DATA.papers.forEach((p) => {
      totalQ += p.questions.length;
      const ps = state.papersState[p.key];
      if (!ps) return;
      const done = p.questions.filter((q) => (ps.answers[q.id] || "").length > 0).length;
      totalDone += done;
      if (ps.submitted) {
        const right = p.questions.filter((q) => isCorrect(q, ps.answers[q.id])).length;
        const passScore = Math.ceil(p.questions.length * 2 * 0.8);
        if (right * 2 >= passScore) passedPapers += 1;
      }
    });
    const wrongTotal = Object.keys(state.wrongBook).length;
    const elT = document.getElementById("hmTotal");
    const elD = document.getElementById("hmDone");
    const elW = document.getElementById("hmWrong");
    const elP = document.getElementById("hmPassed");
    if (elT) elT.textContent = String(totalQ);
    if (elD) elD.textContent = String(totalDone);
    if (elW) elW.textContent = String(wrongTotal);
    if (elP) elP.textContent = `${passedPapers}/${DATA.papers.length}`;
  }

  function updateMobileExamBarVisibility() {
    const bar = document.getElementById("mobileExamBar");
    const show = state.tab === "exam" && state.examMode !== "review";
    bar.hidden = !show;
  }

  /* Handbook search & TOC */
  function renderHandbook() {
    const art = document.getElementById("handbookArticle");
    art.innerHTML = DATA.handbook.html;

    const tocList = document.getElementById("hbTocList");
    tocList.innerHTML = "";
    DATA.handbook.toc.forEach((item) => {
      const a = document.createElement("a");
      a.className = `toc-link lvl-${item.level}`;
      a.href = `#${item.id}`;
      a.textContent = item.title;
      a.addEventListener("click", (ev) => {
        ev.preventDefault();
        closeDrawers();
        const target = document.getElementById(item.id);
        if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
      });
      tocList.appendChild(a);
    });
  }

  function runHandbookSearch(keyword) {
    const art = document.getElementById("handbookArticle");
    const meta = document.getElementById("hbSearchMeta");
    const clearBtn = document.getElementById("hbSearchClear");
    const kw = keyword.trim();
    clearBtn.hidden = !kw;
    art.innerHTML = DATA.handbook.html;
    if (!kw) {
      meta.hidden = true;
      return;
    }
    const escaped = kw.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const regex = new RegExp(escaped, "gi");
    let hits = 0;

    const walker = document.createTreeWalker(art, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);

    nodes.forEach((node) => {
      if (!node.nodeValue || !regex.test(node.nodeValue)) return;
      regex.lastIndex = 0;
      const frag = document.createDocumentFragment();
      let lastIdx = 0;
      let m;
      while ((m = regex.exec(node.nodeValue)) !== null) {
        if (m.index > lastIdx) {
          frag.appendChild(document.createTextNode(node.nodeValue.slice(lastIdx, m.index)));
        }
        const mark = document.createElement("mark");
        mark.className = "hl";
        mark.textContent = m[0];
        frag.appendChild(mark);
        hits += 1;
        lastIdx = m.index + m[0].length;
      }
      if (lastIdx < node.nodeValue.length) {
        frag.appendChild(document.createTextNode(node.nodeValue.slice(lastIdx)));
      }
      node.parentNode.replaceChild(frag, node);
    });

    meta.hidden = false;
    meta.textContent = hits > 0 ? `找到 ${hits} 处匹配「${kw}」，已自动定位首处` : `未找到「${kw}」，试试“谄媚 / RAG / LoRA / MCP / Skill / RIDE”`;
    const firstMark = art.querySelector("mark.hl");
    if (firstMark) firstMark.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  /* Exam Logic */
  function startTimer() {
    if (timerHandle) clearInterval(timerHandle);
    timerHandle = setInterval(() => {
      if (state.tab !== "exam" || state.examMode !== "exam") return;
      const ps = curPState();
      if (ps.submitted) return;
      if (ps.remainingSec > 0) {
        ps.remainingSec -= 1;
        renderTimer();
        if (ps.remainingSec % 5 === 0) saveState();
      } else {
        submitCurrentPaper(true);
      }
    }, 1000);
  }

  function renderTimer() {
    const el = document.getElementById("timerDisplay");
    if (state.examMode === "study") {
      el.textContent = "背题不限时";
      el.classList.remove("urgent");
      return;
    }
    if (state.examMode === "review") {
      el.textContent = "全卷浏览";
      el.classList.remove("urgent");
      return;
    }
    const sec = curPState().remainingSec;
    const mm = String(Math.floor(sec / 60)).padStart(2, "0");
    const ss = String(sec % 60).padStart(2, "0");
    el.textContent = `${mm}:${ss}`;
    el.classList.toggle("urgent", sec <= 300);
  }

  function submitCurrentPaper(autoTimeout) {
    const ps = curPState();
    ps.submitted = true;
    curPaper().questions.forEach((q) => {
      if (!isCorrect(q, ps.answers[q.id])) state.wrongBook[q.id] = true;
      else delete state.wrongBook[q.id];
    });
    saveState();
    renderExam();
    if (autoTimeout) alert("60 分钟考试时间到，已自动交卷批改！");
  }

  function renderPaperTabs() {
    const box = document.getElementById("paperTabs");
    box.innerHTML = "";
    const shortNames = [
      "卷一 · 官网20原题+精选",
      "卷二 · 217题库模考B",
      "卷三 · 217题库模考C",
      "卷四 · 217题库模考D",
      "卷五 · 剩余35题全覆盖",
    ];
    DATA.papers.forEach((p, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "paper-tab" + (idx === state.paperIdx ? " active" : "");
      const ps = state.papersState[p.key] || { answers: {}, submitted: false };
      const done = p.questions.filter((q) => (ps.answers[q.id] || "").length > 0).length;
      let badgeHtml = "";
      if (ps.submitted) {
        const right = p.questions.filter((q) => isCorrect(q, ps.answers[q.id])).length;
        const score = right * 2;
        const passScore = Math.ceil(p.questions.length * 2 * 0.8);
        const cls = score >= passScore ? "pass" : "fail";
        badgeHtml = `<span class="pt-badge ${cls}">${score >= passScore ? "✓ " : ""}${score}分</span>`;
      } else if (done > 0) {
        badgeHtml = `<span class="pt-badge doing">${done}/${p.questions.length}</span>`;
      } else {
        badgeHtml = `<span class="pt-badge">${p.questions.length}题</span>`;
      }
      btn.innerHTML = `<span>${shortNames[idx] || p.title}</span>${badgeHtml}`;
      btn.addEventListener("click", () => {
        state.paperIdx = idx;
        state.qIdx = 0;
        saveState();
        renderExam();
      });
      box.appendChild(btn);
    });
  }

  function renderFullReview() {
    const p = curPaper();
    const showAns = document.getElementById("reviewShowAnsToggle").checked;
    const keyCard = document.getElementById("reviewKeyCard");
    if (showAns) {
      let rows = "";
      for (let r = 0; r < p.questions.length; r += 5) {
        let cells = "";
        for (let c = r; c < r + 5; c++) {
          if (c < p.questions.length) {
            cells += `<td><strong>${c + 1}</strong></td><td><code>${p.questions[c].answer}</code></td>`;
          } else {
            cells += `<td></td><td></td>`;
          }
        }
        rows += `<tr>${cells}</tr>`;
      }
      keyCard.hidden = false;
      keyCard.innerHTML = `<h3 style="margin-top:0">${p.title} · 速查答案卡</h3><div class="table-wrap"><table><tbody>${rows}</tbody></table></div>`;
    } else {
      keyCard.hidden = true;
    }

    const list = document.getElementById("reviewQuestionsList");
    list.innerHTML = p.questions.map((q) => {
      const kind = q.type === "single" ? "单选" : "多选";
      const opts = Object.entries(q.options).map(([k, v]) => `<li><strong>${k}.</strong> ${v}</li>`).join("");
      const ansBlock = showAns
        ? `<div class="review-ans"><strong>【标准答案】${q.answer}</strong> ｜ ${q.source} ｜ ${q.module}<br />${q.explanation}</div>`
        : "";
      return `
        <div class="review-item">
          <div class="q-tags">
            <span class="badge">第 ${q.num} 题</span>
            <span class="badge ${q.type === "single" ? "badge-single" : "badge-multi"}">${kind} · 2分</span>
            <span class="badge">${q.module}</span>
          </div>
          <div style="font-weight:600;font-size:15.5px">${q.stem}</div>
          <ul class="review-opts">${opts}</ul>
          ${ansBlock}
        </div>
      `;
    }).join("");
  }

  function renderExam() {
    renderPaperTabs();
    renderTimer();

    const p = curPaper();
    const ps = curPState();
    const q = curQ();

    document.getElementById("paperSubtitle").textContent = `${p.title}：${p.subtitle}`;
    document.querySelectorAll("[data-exam-mode]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.examMode === state.examMode);
    });

    const wrongTotal = Object.keys(state.wrongBook).length;
    document.getElementById("headerWrongStat").textContent = `错题本 ${wrongTotal}`;

    const singleView = document.getElementById("singleExamView");
    const reviewView = document.getElementById("fullReviewView");
    const submitBtn = document.getElementById("submitExamBtn");
    const resetBtn = document.getElementById("resetExamBtn");

    if (state.examMode === "review") {
      singleView.hidden = true;
      reviewView.hidden = false;
      submitBtn.hidden = true;
      resetBtn.hidden = true;
      document.getElementById("scoreBanner").hidden = true;
      updateMobileExamBarVisibility();
      renderFullReview();
      return;
    }

    singleView.hidden = false;
    reviewView.hidden = true;
    submitBtn.hidden = false;
    resetBtn.hidden = false;
    updateMobileExamBarVisibility();

    // Score banner
    const banner = document.getElementById("scoreBanner");
    if (ps.submitted) {
      let rSingle = 0, rMulti = 0;
      p.questions.forEach((item) => {
        if (isCorrect(item, ps.answers[item.id])) {
          if (item.type === "single") rSingle += 1;
          else rMulti += 1;
        }
      });
      const totalSingle = p.questions.filter((x) => x.type === "single").length;
      const totalMulti = p.questions.filter((x) => x.type === "multi").length;
      const maxScore = p.questions.length * 2;
      const passScore = Math.ceil(maxScore * 0.8);
      const score = (rSingle + rMulti) * 2;
      const passed = score >= passScore;
      banner.hidden = false;
      banner.className = "score-banner " + (passed ? "pass" : "fail");
      document.getElementById("scoreHeading").textContent = passed
        ? `恭喜突破 ${passScore} 分及格线！`
        : `暂未达 ${passScore} 分，点击“只看错题”立刻消灭薄弱点！`;
      document.getElementById("scoreSub").textContent = `单选对 ${rSingle}/${totalSingle}（${rSingle * 2}分） · 多选对 ${rMulti}/${totalMulti}（${rMulti * 2}分）`;
      document.getElementById("scoreValue").textContent = `${score}/${maxScore} 分`;
    } else {
      banner.hidden = true;
    }

    // Current question
    const qCard = document.getElementById("questionCard");
    if (qCard) {
      qCard.dataset.qtype = q.type;
    }
    const progFill = document.getElementById("examProgressFill");
    if (progFill) {
      const ratio = p.questions.length ? ((state.qIdx + 1) / p.questions.length) : 0;
      progFill.style.transform = `scaleX(${ratio.toFixed(4)})`;
    }
    renderHeroMetrics();
    document.getElementById("qIdxTag").textContent = `第 ${q.num} / ${p.questions.length} 题`;
    const typeTag = document.getElementById("qTypeTag");
    typeTag.textContent = q.type === "single" ? "单选题 · 2分" : "多选题 · 2分（漏/多选0分）";
    typeTag.className = "badge " + (q.type === "single" ? "badge-single" : "badge-multi");
    document.getElementById("qModTag").textContent = q.module;
    document.getElementById("qSrcTag").textContent = q.source;
    document.getElementById("qStem").textContent = q.stem;

    const uAns = ps.answers[q.id] || "";
    const showExp = ps.submitted || (state.examMode === "study" && uAns.length > 0) || !!ps.revealed[q.id];

    const optContainer = document.getElementById("optContainer");
    optContainer.innerHTML = "";
    Object.entries(q.options).forEach(([k, v]) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "opt-btn";
      const selected = uAns.includes(k);
      if (showExp) {
        if (q.answer.includes(k)) btn.classList.add("correct");
        else if (selected) btn.classList.add("wrong");
      } else if (selected) {
        btn.classList.add("selected");
      }
      btn.innerHTML = `<span class="opt-key">${k}</span><span>${v}</span>`;
      btn.addEventListener("click", () => {
        if (ps.submitted) return;
        if (q.type === "single") {
          ps.answers[q.id] = k;
        } else {
          let arr = (ps.answers[q.id] || "").split("").filter(Boolean);
          if (arr.includes(k)) arr = arr.filter((x) => x !== k);
          else arr.push(k);
          ps.answers[q.id] = arr.sort().join("");
        }
        if (state.examMode === "study") {
          if (!isCorrect(q, ps.answers[q.id])) state.wrongBook[q.id] = true;
          else delete state.wrongBook[q.id];
        }
        saveState();
        renderExam();
      });
      optContainer.appendChild(btn);
    });

    const expPanel = document.getElementById("expPanel");
    if (showExp) {
      expPanel.hidden = false;
      const ok = isCorrect(q, uAns);
      const statusTxt = uAns ? (ok ? "✅ 回答正确" : `❌ 你的选择：${uAns}`) : "⚪ 未作答";
      document.getElementById("expAnswerLine").textContent = `标准答案：${q.answer} ｜ ${statusTxt}`;
      document.getElementById("expBody").textContent = q.explanation;
    } else {
      expPanel.hidden = true;
    }

    const isFlagged = !!ps.flags[q.id];
    document.getElementById("flagQBtn").className = isFlagged ? "btn-outline btn-active" : "btn-outline";
    document.getElementById("flagQBtn").textContent = isFlagged ? "已标存疑" : "标记存疑";
    document.getElementById("mFlagBtn").className = isFlagged ? "m-bar-btn btn-active" : "m-bar-btn";
    document.getElementById("mProgressTxt").textContent = `${q.num}/${p.questions.length}`;

    // Sheet stats & grid
    const answeredCount = p.questions.filter((item) => (ps.answers[item.id] || "").length > 0).length;
    const flaggedCount = p.questions.filter((item) => !!ps.flags[item.id]).length;
    document.getElementById("stAns").textContent = `${answeredCount}/${p.questions.length}`;
    document.getElementById("stFlag").textContent = `${flaggedCount}`;
    document.getElementById("stWrong").textContent = `${wrongTotal}`;

    const onlyBtn = document.getElementById("onlyWrongBtn");
    onlyBtn.className = state.onlyWrong ? "btn-outline btn-sm btn-active" : "btn-outline btn-sm";
    onlyBtn.textContent = state.onlyWrong ? "显示全部" : "只看错题";

    const grid = document.getElementById("sheetGrid");
    grid.innerHTML = "";
    p.questions.forEach((item, idx) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "s-btn";
      b.textContent = item.num;
      if (idx === state.qIdx) b.classList.add("current");
      const ans = ps.answers[item.id] || "";
      const evaluated = ps.submitted || (state.examMode === "study" && ans.length > 0);
      if (evaluated) b.classList.add(isCorrect(item, ans) ? "right" : "bad");
      else if (ans.length > 0) b.classList.add("answered");
      if (ps.flags[item.id]) b.classList.add("flagged");
      if (state.onlyWrong && !state.wrongBook[item.id]) b.classList.add("dimmed");
      b.addEventListener("click", () => {
        state.qIdx = idx;
        closeDrawers();
        saveState();
        renderExam();
      });
      grid.appendChild(b);
    });
  }

  function moveQuestion(delta) {
    const next = state.qIdx + delta;
    if (next >= 0 && next < curPaper().questions.length) {
      state.qIdx = next;
      saveState();
      renderExam();
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }

  function toggleFlag() {
    const ps = curPState();
    const q = curQ();
    if (ps.flags[q.id]) delete ps.flags[q.id];
    else ps.flags[q.id] = true;
    saveState();
    renderExam();
  }

  function renderDownloads() {
    const box = document.getElementById("downloadsList");
    box.innerHTML = DATA.downloads.map((d) => `
      <div class="dl-card">
        <div>
          <span class="badge badge-warm">${d.badge} · ${d.size}</span>
          <h4>${d.title}</h4>
          <p>${d.desc}</p>
        </div>
        <a class="dl-link" href="${d.url}" download="${d.filename}">立即下载 / 打开</a>
      </div>
    `).join("");
  }

  function bindEvents() {
    document.querySelectorAll("[data-tab]").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });
    document.querySelectorAll("[data-jump-tab]").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.jumpTab));
    });

    document.getElementById("hbTocToggle").addEventListener("click", () => openDrawer("hbTocSidebar"));
    document.getElementById("hbTocClose").addEventListener("click", closeDrawers);
    document.getElementById("mSheetBtn").addEventListener("click", () => openDrawer("sheetSidebar"));
    document.getElementById("sheetCloseBtn").addEventListener("click", closeDrawers);
    document.getElementById("drawerBackdrop").addEventListener("click", closeDrawers);

    const searchInput = document.getElementById("hbSearchInput");
    let searchTimer = null;
    searchInput.addEventListener("input", () => {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => runHandbookSearch(searchInput.value), 180);
    });
    document.getElementById("hbSearchClear").addEventListener("click", () => {
      searchInput.value = "";
      runHandbookSearch("");
    });

    document.querySelectorAll("[data-exam-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.examMode = btn.dataset.examMode;
        saveState();
        renderExam();
      });
    });

    document.getElementById("reviewShowAnsToggle").addEventListener("change", renderFullReview);
    document.getElementById("prevQBtn").addEventListener("click", () => moveQuestion(-1));
    document.getElementById("nextQBtn").addEventListener("click", () => moveQuestion(1));
    document.getElementById("mPrevBtn").addEventListener("click", () => moveQuestion(-1));
    document.getElementById("mNextBtn").addEventListener("click", () => moveQuestion(1));
    document.getElementById("flagQBtn").addEventListener("click", toggleFlag);
    document.getElementById("mFlagBtn").addEventListener("click", toggleFlag);

    document.getElementById("revealQBtn").addEventListener("click", () => {
      const ps = curPState();
      const q = curQ();
      ps.revealed[q.id] = !ps.revealed[q.id];
      saveState();
      renderExam();
    });

    document.getElementById("submitExamBtn").addEventListener("click", () => {
      const ps = curPState();
      if (ps.submitted) return;
      const totalQ = curPaper().questions.length;
      const done = curPaper().questions.filter((q) => (ps.answers[q.id] || "").length > 0).length;
      if (done < totalQ && !confirm(`当前已答 ${done}/${totalQ} 题，确定现在交卷批改吗？`)) return;
      submitCurrentPaper(false);
    });

    document.getElementById("resetExamBtn").addEventListener("click", () => {
      if (!confirm("确定清空本套试卷的作答并重新开始 60 分钟计时？")) return;
      state.papersState[curPaper().key] = {
        answers: {},
        flags: {},
        submitted: false,
        remainingSec: 3600,
        revealed: {}
      };
      state.qIdx = 0;
      saveState();
      renderExam();
    });

    document.getElementById("onlyWrongBtn").addEventListener("click", () => {
      state.onlyWrong = !state.onlyWrong;
      if (state.onlyWrong) {
        const idx = curPaper().questions.findIndex((q) => !!state.wrongBook[q.id]);
        if (idx >= 0) state.qIdx = idx;
      }
      saveState();
      renderExam();
    });

    document.getElementById("clearWrongBtn").addEventListener("click", () => {
      if (!confirm("确定清空累计错题本记录吗？")) return;
      state.wrongBook = {};
      state.onlyWrong = false;
      saveState();
      renderExam();
    });

    // Desktop keyboard shortcuts in Exam tab
    document.addEventListener("keydown", (ev) => {
      if (state.tab !== "exam" || state.examMode === "review") return;
      const tag = (ev.target && ev.target.tagName || "").toLowerCase();
      if (tag === "input" || tag === "textarea" || tag === "select") return;
      if (ev.metaKey || ev.ctrlKey || ev.altKey) return;
      if (ev.key === "ArrowLeft") {
        ev.preventDefault();
        goQuestion(-1);
      } else if (ev.key === "ArrowRight") {
        ev.preventDefault();
        goQuestion(1);
      } else if (ev.key === " ") {
        ev.preventDefault();
        const ps = curPState();
        const q = curQ();
        ps.revealed[q.id] = !ps.revealed[q.id];
        saveState();
        renderExam();
      } else if (/^[a-dA-D]$/.test(ev.key)) {
        const k = ev.key.toUpperCase();
        const q = curQ();
        const ps = curPState();
        if (ps.submitted || !q.options[k]) return;
        if (q.type === "single") {
          ps.answers[q.id] = k;
        } else {
          let arr = (ps.answers[q.id] || "").split("").filter(Boolean);
          arr = arr.includes(k) ? arr.filter((x) => x !== k) : [...arr, k];
          ps.answers[q.id] = arr.sort().join("");
        }
        if (state.examMode === "study") {
          if (!isCorrect(q, ps.answers[q.id])) state.wrongBook[q.id] = true;
          else delete state.wrongBook[q.id];
        }
        saveState();
        renderExam();
      }
    });
  }

  async function init() {
    loadState();
    const resp = await fetch("./data/content.json");
    DATA = await resp.json();
    ensurePapersState();
    document.getElementById("guideArticle").innerHTML = DATA.guide.html;
    renderHandbook();
    renderDownloads();
    bindEvents();
    renderExam();
    switchTab(state.tab || "guide");
    startTimer();
  }

  init().catch((err) => {
    document.body.innerHTML = `<div style="padding:24px;font-family:sans-serif">加载学习资料失败：${err.message}</div>`;
  });
})();
"""
(DIST_DIR / "app.js").write_text(APP_JS.strip() + "\n", encoding="utf-8")

print("Built static web app successfully:")
for f in sorted(DIST_DIR.rglob("*")):
    if f.is_file():
        print(f" - {f.relative_to(DIST_DIR)} ({f.stat().st_size} bytes)")
