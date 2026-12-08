import json
import pathlib
import html

BASE_DIR = pathlib.Path(r"D:\antigravity\ACA大模型工程师认证备考")
RAW_DIR = BASE_DIR / "raw_scraped"

PAPERS = [
    {
        "key": "paper1",
        "json_file": RAW_DIR / "paper1_questions.json",
        "title": "真题重构卷一：官网 20 原题 + 217 题库精选",
        "subtitle": "完整收录官网 20 道真实模拟原题 + 30 道 217 题库高频精选（50 题全真规格）",
        "q_file": BASE_DIR / "02_精华冲刺卷一_官网母题通关卷_试题版.md",
        "a_file": BASE_DIR / "02_精华冲刺卷一_答案与大白话精析.md",
    },
    {
        "key": "paper2",
        "json_file": RAW_DIR / "paper2_questions.json",
        "title": "真题重构卷二：217 题库全真模考 B",
        "subtitle": "100% 选自 217 题库，均衡覆盖六大考纲模块（50 题全真规格）",
        "q_file": BASE_DIR / "03_精华冲刺卷二_场景选型拔高卷_试题版.md",
        "a_file": BASE_DIR / "03_精华冲刺卷二_答案与大白话精析.md",
    },
    {
        "key": "paper3",
        "json_file": RAW_DIR / "paper3_questions.json",
        "title": "真题重构卷三：217 题库全真模考 C",
        "subtitle": "100% 选自 217 题库，强化 RAG/Agent/Skill/合规实战判断（50 题全真规格）",
        "q_file": BASE_DIR / "04_精华冲刺卷三_终极防坑押题卷_试题版.md",
        "a_file": BASE_DIR / "04_精华冲刺卷三_答案与大白话精析.md",
    },
    {
        "key": "paper4",
        "json_file": RAW_DIR / "paper4_questions.json",
        "title": "真题重构卷四：217 题库全真模考 D",
        "subtitle": "100% 选自 217 题库，高混淆场景与微调/安全边界全真演练（50 题全真规格）",
        "q_file": BASE_DIR / "07_真题重构卷四_217题库模考D_试题版.md",
        "a_file": BASE_DIR / "07_真题重构卷四_答案与大白话精析.md",
    },
    {
        "key": "paper5",
        "json_file": RAW_DIR / "paper5_questions.json",
        "title": "真题重构卷五：217 题库剩余 35 题全覆盖补漏卷",
        "subtitle": "完整收录 217 题库去重后的其余 35 道原题，确保 235 题一题不漏",
        "q_file": BASE_DIR / "08_真题重构卷五_剩余35题全覆盖_试题版.md",
        "a_file": BASE_DIR / "08_真题重构卷五_答案与大白话精析.md",
    },
]

all_bundle = []

for paper in PAPERS:
    questions = json.loads(paper["json_file"].read_text(encoding="utf-8"))
    singles = [q for q in questions if q["type"] == "single"]
    multis = [q for q in questions if q["type"] == "multi"]
    total_n = len(questions)
    single_n = len(singles)
    multi_n = len(multis)
    max_score = total_n * 2
    pass_score = int((max_score * 0.8 + 0.9999))
    assert total_n in (50, 35), f"{paper['key']} unexpected total {total_n}"

    # Build question markdown (NO answers!)
    q_lines = [
        f"# 阿里云 ACA 大模型工程师认证 · {paper['title']}（试题版）",
        "",
        f"> **{paper['subtitle']}**",
        f"> - **试卷规格**：共 {total_n} 题（单选 {single_n} 题 × 2 分 + 多选 {multi_n} 题 × 2 分 = 满分 {max_score} 分，**{pass_score} 分及格**）",
        "> - **建议限时**：**60 分钟**（建议先闭卷独立做完记录答案，再打开对应的《答案与大白话精析》核对批改；或直接双击 `05_离线全真计时模考系统.html` 在线计时作答）",
        "> - **多选规则**：多选题**少选、多选、错选均不得分**（与阿里云线上正式机考一致）。",
        "",
        "---",
        "",
        f"## 一、单项选择题（共 {single_n} 题，每题 2 分，共 {single_n * 2} 分）",
        "",
    ]

    for idx, q in enumerate(singles, 1):
        q_lines.append(f"**{idx}. [{q['module']}] {q['stem']}**")
        q_lines.append("")
        for opt_k, opt_v in q["options"].items():
            q_lines.append(f"- {opt_k}. {opt_v}")
        q_lines.append("")

    q_lines.extend([
        "---",
        "",
        f"## 二、多项选择题（共 {multi_n} 题，每题 2 分，共 {multi_n * 2} 分；少选、多选、错选均不得分）",
        "",
    ])

    for idx, q in enumerate(multis, single_n + 1):
        q_lines.append(f"**{idx}. [{q['module']}] {q['stem']}**")
        q_lines.append("")
        for opt_k, opt_v in q["options"].items():
            q_lines.append(f"- {opt_k}. {opt_v}")
        q_lines.append("")

    paper["q_file"].write_text("\n".join(q_lines), encoding="utf-8")

    # Build answer & explanation markdown
    a_lines = [
        f"# 阿里云 ACA 大模型工程师认证 · {paper['title']}（答案与大白话精析）",
        "",
        f"> **对卷说明**：题号 `1～{single_n}` 为单选题，`{single_n + 1}～{total_n}` 为多选题；每题均标注真实来源与大白话逐项拆解。",
        "",
        "## 速查答案卡（先核对得分，再重点看错题精析）",
        "",
        "| 题号 | 答案 | 题号 | 答案 | 题号 | 答案 | 题号 | 答案 | 题号 | 答案 |",
        "| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    ordered = singles + multis
    for row_start in range(0, total_n, 5):
        cells = []
        for c in range(row_start, min(row_start + 5, total_n)):
            cells.append(f"{c + 1} | `{ordered[c]['answer']}`")
        a_lines.append("| " + " | ".join(cells) + " |")

    a_lines.extend([
        "",
        "> **及格判定**：答对 **40 题及以上（80 分）** 达标；若刷到 **44 题及以上（88 分）** 基本稳过正式考场！",
        "",
        "---",
        "",
        "## 逐题标准答案与大白话精析",
        "",
    ])

    for idx, q in enumerate(ordered, 1):
        kind_label = "单选题" if q["type"] == "single" else "多选题"
        a_lines.append(f"### 第 {idx} 题（{kind_label} · 2 分）")
        a_lines.append(f"- **题干**：{q['stem']}")
        a_lines.append(f"- **【标准答案】**：**`{q['answer']}`**")
        a_lines.append(f"- **【题目来源】**：{q['source']}")
        a_lines.append(f"- **【所属模块】**：{q['module']}")
        a_lines.append(f"- **【大白话精析】**：{q['explanation']}")
        a_lines.append("")

    paper["a_file"].write_text("\n".join(a_lines), encoding="utf-8")

    all_bundle.append({
        "key": paper["key"],
        "title": paper["title"],
        "subtitle": paper["subtitle"],
        "questions": [
            {
                "num": idx,
                "id": q["id"],
                "type": q["type"],
                "module": q["module"],
                "source": q["source"],
                "stem": q["stem"],
                "options": q["options"],
                "answer": q["answer"],
                "explanation": q["explanation"],
            }
            for idx, q in enumerate(ordered, 1)
        ],
    })

# Save merged 150-question JSON
distilled_path = RAW_DIR / "distilled_150_questions.json"
distilled_path.write_text(json.dumps(all_bundle, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Saved distilled_150_questions.json: {len(all_bundle)} papers, {sum(len(p['questions']) for p in all_bundle)} questions")

# Render single-file offline mock exam HTML
embedded_json = json.dumps(all_bundle, ensure_ascii=False).replace("</", "<\\/")

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN" data-motion="gentle">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>阿里云 ACA 大模型工程师认证 · 离线全真计时模考系统（235题全覆盖）</title>
  <style>
    :root {
      --bg-page: #f6f7f9;
      --bg-card: #fffffe;
      --bg-subtle: #eef1f5;
      --bg-warm: #fef6e4;
      --ink-main: #16161a;
      --ink-muted: #525766;
      --line-soft: #dde2ea;
      --brand: #d95300;
      --brand-soft: #fff1e6;
      --brand-ink: #fffffe;
      --ok-bg: #e7f6ee;
      --ok-ink: #11643c;
      --err-bg: #fdecec;
      --err-ink: #a61d24;
      --warn-bg: #fff7df;
      --warn-ink: #8a5600;
      --ease-out: cubic-bezier(0.22, 1, 0.36, 1);
      --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
      --font-mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    }

    * { box-sizing: border-box; }
    html, body {
      margin: 0;
      padding: 0;
      background: var(--bg-page);
      color: var(--ink-main);
      font-family: var(--font-sans);
      line-height: 1.6;
      -webkit-font-smoothing: antialiased;
    }

    .topbar {
      position: sticky;
      top: 0;
      z-index: 20;
      background: var(--bg-card);
      border-bottom: 1px solid var(--line-soft);
      padding: 12px 20px;
    }
    .topbar-inner {
      max-width: 1200px;
      margin: 0 auto;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }
    .brand-title {
      font-size: 16px;
      font-weight: 700;
      color: var(--ink-main);
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .brand-badge {
      background: var(--brand-soft);
      color: var(--brand);
      border: 1px solid #ffd5ba;
      font-size: 12px;
      padding: 2px 8px;
      border-radius: 999px;
      font-weight: 600;
    }
    .controls {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }
    .timer-box {
      font-family: var(--font-mono);
      font-variant-numeric: tabular-nums;
      font-size: 15px;
      font-weight: 700;
      padding: 6px 12px;
      border-radius: 8px;
      background: var(--bg-subtle);
      color: var(--ink-main);
      border: 1px solid var(--line-soft);
    }
    .timer-box.urgent {
      background: var(--err-bg);
      color: var(--err-ink);
      border-color: #f6b8bc;
    }

    select, button {
      font-family: inherit;
      font-size: 14px;
      border-radius: 8px;
      border: 1px solid var(--line-soft);
      padding: 7px 12px;
      cursor: pointer;
      background: var(--bg-card);
      color: var(--ink-main);
      transition: background-color 180ms var(--ease-out), border-color 180ms var(--ease-out), transform 140ms var(--ease-out);
    }
    button:hover, select:hover { border-color: #b7c0ce; }
    button:active { transform: scale(0.98); }

    .btn-primary {
      background: var(--brand);
      color: var(--brand-ink);
      border-color: var(--brand);
      font-weight: 600;
    }
    .btn-primary:hover { background: #bf4900; border-color: #bf4900; }
    .btn-dark {
      background: var(--ink-main);
      color: var(--brand-ink);
      border-color: var(--ink-main);
      font-weight: 600;
    }
    .btn-dark:hover { background: #2c2d35; }
    .btn-active {
      background: var(--bg-warm);
      border-color: #f0be6a;
      color: var(--warn-ink);
      font-weight: 600;
    }

    .layout {
      max-width: 1200px;
      margin: 20px auto 48px;
      padding: 0 20px;
      display: grid;
      grid-template-columns: minmax(0, 1fr) 310px;
      gap: 20px;
      align-items: start;
    }
    @media (max-width: 920px) {
      .layout { grid-template-columns: 1fr; }
    }

    .card {
      background: var(--bg-card);
      border: 1px solid var(--line-soft);
      border-radius: 12px;
      padding: 20px 24px;
    }
    .paper-header {
      margin-bottom: 16px;
      border-bottom: 1px solid var(--line-soft);
      padding-bottom: 14px;
    }
    .paper-header h1 {
      margin: 0 0 6px;
      font-size: 20px;
      line-height: 1.35;
    }
    .paper-header p {
      margin: 0;
      color: var(--ink-muted);
      font-size: 14px;
    }

    .score-banner {
      display: none;
      margin-bottom: 16px;
      padding: 14px 18px;
      border-radius: 10px;
      border: 1px solid var(--line-soft);
      background: var(--bg-warm);
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 12px;
    }
    .score-banner.show { display: flex; }
    .score-banner.pass { background: var(--ok-bg); border-color: #a9dfc2; color: var(--ok-ink); }
    .score-banner.fail { background: var(--err-bg); border-color: #f5b8bc; color: var(--err-ink); }
    .score-num {
      font-family: var(--font-mono);
      font-variant-numeric: tabular-nums;
      font-size: 26px;
      font-weight: 800;
    }

    .q-meta {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
      margin-bottom: 12px;
    }
    .tag {
      font-size: 12px;
      padding: 2px 9px;
      border-radius: 6px;
      font-weight: 600;
      background: var(--bg-subtle);
      color: var(--ink-muted);
    }
    .tag-single { background: #e8f1ff; color: #164b9a; }
    .tag-multi { background: var(--brand-soft); color: var(--brand); }
    .tag-src { background: var(--bg-warm); color: var(--warn-ink); }

    .q-stem {
      font-size: 17px;
      font-weight: 600;
      margin: 0 0 18px;
      color: var(--ink-main);
    }
    .opt-list {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .opt-item {
      display: flex;
      align-items: flex-start;
      gap: 12px;
      padding: 12px 14px;
      border: 1px solid var(--line-soft);
      border-radius: 10px;
      background: var(--bg-card);
      cursor: pointer;
      text-align: left;
      transition: background-color 160ms var(--ease-out), border-color 160ms var(--ease-out);
    }
    .opt-item:hover { background: #fafbfd; border-color: #b7c0ce; }
    .opt-item.selected {
      background: var(--brand-soft);
      border-color: var(--brand);
    }
    .opt-item.correct {
      background: var(--ok-bg);
      border-color: #34a86e;
    }
    .opt-item.wrong {
      background: var(--err-bg);
      border-color: #e05259;
    }
    .opt-key {
      flex-shrink: 0;
      width: 26px;
      height: 26px;
      border-radius: 6px;
      background: var(--bg-subtle);
      color: var(--ink-main);
      font-family: var(--font-mono);
      font-weight: 700;
      font-size: 13px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      margin-top: 1px;
    }
    .opt-item.selected .opt-key { background: var(--brand); color: var(--brand-ink); }
    .opt-item.correct .opt-key { background: #18804d; color: #fffffe; }
    .opt-item.wrong .opt-key { background: #c52229; color: #fffffe; }

    .exp-box {
      margin-top: 18px;
      padding: 14px 16px;
      border-radius: 10px;
      background: #f8fafc;
      border: 1px solid var(--line-soft);
      display: none;
    }
    .exp-box.show { display: block; }
    .exp-ans {
      font-weight: 700;
      margin-bottom: 6px;
      font-size: 14px;
    }
    .exp-text {
      font-size: 14px;
      color: var(--ink-muted);
      margin: 0;
    }

    .nav-row {
      margin-top: 20px;
      padding-top: 16px;
      border-top: 1px solid var(--line-soft);
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
    }

    .sidebar-card {
      position: sticky;
      top: 74px;
    }
    .stat-row {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      margin-bottom: 14px;
      text-align: center;
    }
    .stat-cell {
      background: var(--bg-subtle);
      border-radius: 8px;
      padding: 8px 6px;
    }
    .stat-val {
      font-family: var(--font-mono);
      font-variant-numeric: tabular-nums;
      font-size: 16px;
      font-weight: 700;
    }
    .stat-lbl {
      font-size: 12px;
      color: var(--ink-muted);
    }
    .grid-card {
      display: grid;
      grid-template-columns: repeat(5, 1fr);
      gap: 6px;
      margin-bottom: 14px;
    }
    .q-btn {
      font-family: var(--font-mono);
      font-variant-numeric: tabular-nums;
      font-size: 13px;
      font-weight: 600;
      padding: 6px 0;
      text-align: center;
      border-radius: 6px;
      border: 1px solid var(--line-soft);
      background: var(--bg-card);
      color: var(--ink-main);
    }
    .q-btn.current { outline: 2px solid var(--ink-main); outline-offset: 1px; }
    .q-btn.answered { background: var(--brand-soft); border-color: #f6b385; color: var(--brand); }
    .q-btn.flagged { box-shadow: inset 0 -3px 0 #d98200; }
    .q-btn.right { background: var(--ok-bg); border-color: #6bc494; color: var(--ok-ink); }
    .q-btn.bad { background: var(--err-bg); border-color: #f08d92; color: var(--err-ink); }
    .q-btn.hidden-filter { opacity: 0.25; }

    .legend {
      font-size: 12px;
      color: var(--ink-muted);
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin-bottom: 12px;
    }

    @media (prefers-reduced-motion: reduce) {
      * { transition-duration: 0.01ms !important; }
    }
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <div class="brand-title">
        <span>阿里云 ACA 大模型工程师认证 · 离线全真模考系统</span>
        <span class="brand-badge">217题库+官网20原题 · 235题全覆盖</span>
      </div>
      <div class="controls">
        <select id="paperSelect" aria-label="选择试卷"></select>
        <button id="modeBtn" type="button" title="切换考试模式与背题学习模式">当前：计时考试模式</button>
        <div id="timerBox" class="timer-box">60:00</div>
        <button id="submitBtn" type="button" class="btn-primary">交卷批改</button>
        <button id="resetBtn" type="button">重做本卷</button>
      </div>
    </div>
  </header>

  <main class="layout">
    <section class="card">
      <div class="paper-header">
        <h1 id="paperTitle"></h1>
        <p id="paperSub"></p>
      </div>

      <div id="scoreBanner" class="score-banner">
        <div>
          <div id="scoreStatus" style="font-weight:700;font-size:15px;"></div>
          <div id="scoreDetail" style="font-size:13px;opacity:0.9;"></div>
        </div>
        <div class="score-num" id="scoreNum">0 分</div>
      </div>

      <div class="q-meta">
        <span id="qIndexTag" class="tag"></span>
        <span id="qTypeTag" class="tag"></span>
        <span id="qModuleTag" class="tag"></span>
        <span id="qSourceTag" class="tag tag-src"></span>
      </div>

      <h2 id="qStem" class="q-stem"></h2>
      <div id="optList" class="opt-list"></div>

      <div id="expBox" class="exp-box">
        <div id="expAns" class="exp-ans"></div>
        <p id="expText" class="exp-text"></p>
      </div>

      <div class="nav-row">
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <button id="prevBtn" type="button">← 上一题</button>
          <button id="nextBtn" type="button" class="btn-dark">下一题 →</button>
          <button id="flagBtn" type="button">标记存疑</button>
        </div>
        <button id="toggleSingleExpBtn" type="button">显示/隐藏本题解析</button>
      </div>
    </section>

    <aside class="card sidebar-card">
      <div class="stat-row">
        <div class="stat-cell">
          <div class="stat-val" id="statAnswered">0/50</div>
          <div class="stat-lbl">已答</div>
        </div>
        <div class="stat-cell">
          <div class="stat-val" id="statFlagged">0</div>
          <div class="stat-lbl">标记存疑</div>
        </div>
        <div class="stat-cell">
          <div class="stat-val" id="statWrongBook">0</div>
          <div class="stat-lbl">累计错题</div>
        </div>
      </div>

      <div style="display:flex;gap:8px;margin-bottom:12px;flex-wrap:wrap;">
        <button id="onlyWrongBtn" type="button" style="flex:1;">只看错题</button>
        <button id="clearWrongBtn" type="button" title="清空本地保存的错题记录">清错题本</button>
      </div>

      <div class="legend">
        <span>橙底=已答</span>
        <span>绿底=正确</span>
        <span>红底=错误</span>
        <span>底黄线=存疑</span>
      </div>

      <div id="qGrid" class="grid-card"></div>

      <div style="font-size:12px;color:var(--ink-muted);border-top:1px solid var(--line-soft);padding-top:10px;">
        计分规则严格同步阿里云官网：卷一～卷四为 50 题全真规格（单选 35 + 多选 15 = 100 分，80 分及格），卷五收录剩余 35 题实现 217 题库+官网 20 原题 100% 覆盖；多选少选/多选/错选均计 0 分。答题与错题进度自动保存在本机浏览器。
      </div>
    </aside>
  </main>

  <script>
    const PAPERS = __EMBEDDED_JSON__;
    const LS_KEY = "aliyun_aca_llm_v242_exam_state_v3";

    let state = {
      paperIdx: 0,
      qIdx: 0,
      studyMode: false,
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
      PAPERS.forEach((p) => {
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

    function saveState() {
      try {
        localStorage.setItem(LS_KEY, JSON.stringify(state));
      } catch (e) {}
    }

    function curPaper() { return PAPERS[state.paperIdx]; }
    function curPState() { return state.papersState[curPaper().key]; }
    function curQuestion() { return curPaper().questions[state.qIdx]; }

    function isCorrect(q, userAns) {
      if (!userAns) return false;
      const sortedUser = userAns.split("").sort().join("");
      const sortedStd = q.answer.split("").sort().join("");
      return sortedUser === sortedStd;
    }

    let timerHandle = null;
    function startTimer() {
      if (timerHandle) clearInterval(timerHandle);
      timerHandle = setInterval(() => {
        const ps = curPState();
        if (state.studyMode || ps.submitted) return;
        if (ps.remainingSec > 0) {
          ps.remainingSec -= 1;
          renderTimer();
          if (ps.remainingSec % 5 === 0) saveState();
        } else {
          submitPaper(true);
        }
      }, 1000);
    }

    function renderTimer() {
      const box = document.getElementById("timerBox");
      if (state.studyMode) {
        box.textContent = "背题不限时";
        box.classList.remove("urgent");
        return;
      }
      const sec = curPState().remainingSec;
      const mm = String(Math.floor(sec / 60)).padStart(2, "0");
      const ss = String(sec % 60).padStart(2, "0");
      box.textContent = `${mm}:${ss}`;
      if (sec <= 300) box.classList.add("urgent");
      else box.classList.remove("urgent");
    }

    function initSelect() {
      const sel = document.getElementById("paperSelect");
      sel.innerHTML = "";
      PAPERS.forEach((p, idx) => {
        const opt = document.createElement("option");
        opt.value = idx;
        opt.textContent = p.title;
        sel.appendChild(opt);
      });
      sel.value = state.paperIdx;
      sel.addEventListener("change", () => {
        state.paperIdx = Number(sel.value);
        state.qIdx = 0;
        saveState();
        renderAll();
      });
    }

    function submitPaper(autoByTimeout = false) {
      const ps = curPState();
      ps.submitted = true;
      const qs = curPaper().questions;
      qs.forEach((q) => {
        const u = ps.answers[q.id];
        if (!isCorrect(q, u)) {
          state.wrongBook[q.id] = true;
        } else {
          delete state.wrongBook[q.id];
        }
      });
      saveState();
      renderAll();
      if (autoByTimeout) {
        alert("60 分钟考试时间已到，系统已自动交卷批改！");
      }
    }

    function renderBanner() {
      const ps = curPState();
      const banner = document.getElementById("scoreBanner");
      if (!ps.submitted) {
        banner.className = "score-banner";
        return;
      }
      const qs = curPaper().questions;
      let rightSingle = 0, rightMulti = 0;
      qs.forEach((q) => {
        if (isCorrect(q, ps.answers[q.id])) {
          if (q.type === "single") rightSingle += 1;
          else rightMulti += 1;
        }
      });
      const totalSingle = qs.filter((q) => q.type === "single").length;
      const totalMulti = qs.filter((q) => q.type === "multi").length;
      const maxScore = qs.length * 2;
      const passScore = Math.ceil(maxScore * 0.8);
      const totalScore = (rightSingle + rightMulti) * 2;
      const passed = totalScore >= passScore;
      banner.className = "score-banner show " + (passed ? "pass" : "fail");
      document.getElementById("scoreStatus").textContent = passed
        ? `恭喜通过及格线（≥${passScore}分）！稳扎稳打冲高分！`
        : `暂未达 ${passScore} 分及格线，建议立即点击右侧“只看错题”逐题吃透！`;
      document.getElementById("scoreDetail").textContent =
        `单选对 ${rightSingle}/${totalSingle} 题（${rightSingle * 2}分） · 多选对 ${rightMulti}/${totalMulti} 题（${rightMulti * 2}分） · 合计答对 ${rightSingle + rightMulti}/${qs.length} 题`;
      document.getElementById("scoreNum").textContent = `${totalScore} / ${maxScore} 分`;
    }

    function renderQuestion() {
      const p = curPaper();
      const ps = curPState();
      const q = curQuestion();

      document.getElementById("paperTitle").textContent = p.title;
      document.getElementById("paperSub").textContent = p.subtitle;
      document.getElementById("qIndexTag").textContent = `第 ${q.num} / ${p.questions.length} 题`;

      const typeTag = document.getElementById("qTypeTag");
      if (q.type === "single") {
        typeTag.textContent = "单选题 · 2分";
        typeTag.className = "tag tag-single";
      } else {
        typeTag.textContent = "多选题 · 2分（漏选/多选0分）";
        typeTag.className = "tag tag-multi";
      }
      document.getElementById("qModuleTag").textContent = q.module;
      document.getElementById("qSourceTag").textContent = q.source;
      document.getElementById("qStem").textContent = q.stem;

      const userAns = ps.answers[q.id] || "";
      const showResult = ps.submitted || (state.studyMode && userAns.length > 0) || !!ps.revealed[q.id];

      const optList = document.getElementById("optList");
      optList.innerHTML = "";
      Object.entries(q.options).forEach(([k, v]) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "opt-item";
        const isSel = userAns.includes(k);
        if (showResult) {
          if (q.answer.includes(k)) {
            btn.classList.add("correct");
          } else if (isSel && !q.answer.includes(k)) {
            btn.classList.add("wrong");
          }
        } else if (isSel) {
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
          if (state.studyMode) {
            if (!isCorrect(q, ps.answers[q.id])) state.wrongBook[q.id] = true;
            else delete state.wrongBook[q.id];
          }
          saveState();
          renderAll();
        });
        optList.appendChild(btn);
      });

      const expBox = document.getElementById("expBox");
      if (showResult) {
        expBox.classList.add("show");
        const ok = isCorrect(q, userAns);
        const statusStr = userAns
          ? (ok ? "✅ 回答正确" : `❌ 你的选择：${userAns}`)
          : "⚪ 未作答";
        document.getElementById("expAns").textContent =
          `标准答案：${q.answer} ｜ ${statusStr}`;
        document.getElementById("expText").textContent = q.explanation;
      } else {
        expBox.classList.remove("show");
      }

      const flagBtn = document.getElementById("flagBtn");
      flagBtn.className = ps.flags[q.id] ? "btn-active" : "";
      flagBtn.textContent = ps.flags[q.id] ? "已标存疑（取消）" : "标记存疑";
    }

    function renderSidebar() {
      const p = curPaper();
      const ps = curPState();
      const qs = p.questions;
      const answeredCount = qs.filter((q) => (ps.answers[q.id] || "").length > 0).length;
      const flaggedCount = qs.filter((q) => !!ps.flags[q.id]).length;
      const wrongCount = Object.keys(state.wrongBook).length;

      document.getElementById("statAnswered").textContent = `${answeredCount}/${qs.length}`;
      document.getElementById("statFlagged").textContent = `${flaggedCount}`;
      document.getElementById("statWrongBook").textContent = `${wrongCount}`;

      const grid = document.getElementById("qGrid");
      grid.innerHTML = "";
      qs.forEach((q, idx) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "q-btn";
        btn.textContent = q.num;
        if (idx === state.qIdx) btn.classList.add("current");
        const u = ps.answers[q.id] || "";
        const evaluated = ps.submitted || (state.studyMode && u.length > 0);
        if (evaluated) {
          btn.classList.add(isCorrect(q, u) ? "right" : "bad");
        } else if (u.length > 0) {
          btn.classList.add("answered");
        }
        if (ps.flags[q.id]) btn.classList.add("flagged");
        if (state.onlyWrong && !state.wrongBook[q.id]) {
          btn.classList.add("hidden-filter");
        }
        btn.addEventListener("click", () => {
          state.qIdx = idx;
          saveState();
          renderAll();
        });
        grid.appendChild(btn);
      });

      const modeBtn = document.getElementById("modeBtn");
      modeBtn.textContent = state.studyMode ? "当前：背题学习模式" : "当前：计时考试模式";
      modeBtn.className = state.studyMode ? "btn-active" : "";

      const onlyWrongBtn = document.getElementById("onlyWrongBtn");
      onlyWrongBtn.className = state.onlyWrong ? "btn-active" : "";
      onlyWrongBtn.textContent = state.onlyWrong ? "显示全部题目" : "只看错题";
    }

    function renderAll() {
      renderTimer();
      renderBanner();
      renderQuestion();
      renderSidebar();
    }

    document.getElementById("prevBtn").addEventListener("click", () => {
      if (state.qIdx > 0) { state.qIdx -= 1; saveState(); renderAll(); }
    });
    document.getElementById("nextBtn").addEventListener("click", () => {
      if (state.qIdx < curPaper().questions.length - 1) { state.qIdx += 1; saveState(); renderAll(); }
    });
    document.getElementById("flagBtn").addEventListener("click", () => {
      const ps = curPState();
      const q = curQuestion();
      if (ps.flags[q.id]) delete ps.flags[q.id];
      else ps.flags[q.id] = true;
      saveState();
      renderAll();
    });
    document.getElementById("toggleSingleExpBtn").addEventListener("click", () => {
      const ps = curPState();
      const q = curQuestion();
      ps.revealed[q.id] = !ps.revealed[q.id];
      saveState();
      renderAll();
    });
    document.getElementById("modeBtn").addEventListener("click", () => {
      state.studyMode = !state.studyMode;
      saveState();
      renderAll();
    });
    document.getElementById("submitBtn").addEventListener("click", () => {
      const ps = curPState();
      if (ps.submitted) return;
      const totalQ = curPaper().questions.length;
      const answeredCount = curPaper().questions.filter((q) => (ps.answers[q.id] || "").length > 0).length;
      if (answeredCount < totalQ && !confirm(`当前已答 ${answeredCount}/${totalQ} 题，确认现在交卷批改吗？`)) {
        return;
      }
      submitPaper(false);
    });
    document.getElementById("resetBtn").addEventListener("click", () => {
      if (!confirm("确定清空本套试卷的当前作答并重新开始 60 分钟计时吗？")) return;
      state.papersState[curPaper().key] = {
        answers: {},
        flags: {},
        submitted: false,
        remainingSec: 3600,
        revealed: {}
      };
      state.qIdx = 0;
      saveState();
      renderAll();
    });
    document.getElementById("onlyWrongBtn").addEventListener("click", () => {
      state.onlyWrong = !state.onlyWrong;
      if (state.onlyWrong) {
        const idx = curPaper().questions.findIndex((q) => !!state.wrongBook[q.id]);
        if (idx >= 0) state.qIdx = idx;
      }
      saveState();
      renderAll();
    });
    document.getElementById("clearWrongBtn").addEventListener("click", () => {
      if (!confirm("确定清空累计错题本记录吗？")) return;
      state.wrongBook = {};
      state.onlyWrong = false;
      saveState();
      renderAll();
    });

    loadState();
    initSelect();
    renderAll();
    startTimer();
  </script>
</body>
</html>
"""

html_out = HTML_TEMPLATE.replace("__EMBEDDED_JSON__", embedded_json)
html_path = BASE_DIR / "05_离线全真计时模考系统.html"
html_path.write_text(html_out, encoding="utf-8")
print(f"Saved HTML mock exam app: {html_path} ({html_path.stat().st_size} bytes)")
