(() => {
  const LS_KEY = "aliyun_aca_llm_v242_webapp_v3";
  let DATA = null;
  let timerHandle = null;
  let pendingConfirmAction = null;
  let hbHits = [];
  let hbHitIdx = -1;
  let handbookSections = [];

  const SYLLABUS_MODULES = [
    {
      code: "MOD 01",
      name: "大模型概念",
      weight: 18,
      qRange: "约 7–9 题",
      lessons: "课时 1–2",
      hbId: "hb-h8",
      desc: "Token 概率预测机制、幻觉与谄媚偏差成因、上下文窗口与适用边界"
    },
    {
      code: "MOD 02",
      name: "提示词工程",
      weight: 20,
      qRange: "约 6–10 题",
      lessons: "课时 3",
      hbId: "hb-h13",
      desc: "结构化指令设计、Few-Shot 示例锚定、思维链与输出格式硬约束"
    },
    {
      code: "MOD 03",
      name: "增强大模型应用的能力",
      weight: 22,
      qRange: "约 8–11 题",
      lessons: "课时 4 · 7",
      hbId: "hb-h18",
      desc: "RAG 切片检索与重排全链路、召回率与忠实度评测、五步故障归因"
    },
    {
      code: "MOD 04",
      name: "大模型微调",
      weight: 12,
      qRange: "约 6–8 题",
      lessons: "课时 5",
      hbId: "hb-h23",
      desc: "RAG 与微调选型决策树、LoRA 参数高效微调、训练集清洗与灾难性遗忘"
    },
    {
      code: "MOD 05",
      name: "大模型 Agent",
      weight: 16,
      qRange: "约 8–9 题",
      lessons: "课时 6–9",
      hbId: "hb-h28",
      desc: "ReAct 推理行动循环、MCP 标准工具协议、Skill 模块编排与闭环自检"
    },
    {
      code: "MOD 06",
      name: "大模型安全合规",
      weight: 12,
      qRange: "约 6–9 题",
      lessons: "课时 10–11",
      hbId: "hb-h33",
      desc: "提示词注入防御、敏感数据脱敏、内容安全护栏与企业落地 RIDE 框架"
    }
  ];

  const MODULE_TO_HB = Object.fromEntries(SYLLABUS_MODULES.map((m) => [m.name, m.hbId]));

  let state = {
    tab: "guide",
    paperIdx: 0,
    qIdx: 0,
    examMode: "exam", // exam | study | review
    onlyWrong: false,
    moduleFilter: "ALL",
    papersState: {},
    wrongBook: {}
  };

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function loadState() {
    try {
      const raw = localStorage.getItem(LS_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed && typeof parsed === "object") {
          state = Object.assign(state, parsed);
          if (!state.moduleFilter) state.moduleFilter = "ALL";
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
    if (state.paperIdx < 0 || state.paperIdx >= DATA.papers.length) state.paperIdx = 0;
    if (state.qIdx < 0 || state.qIdx >= curPaper().questions.length) state.qIdx = 0;
  }

  function curPaper() { return DATA.papers[state.paperIdx]; }
  function curPState() { return state.papersState[curPaper().key]; }
  function curQ() { return curPaper().questions[state.qIdx]; }

  function isCorrect(q, userAns) {
    if (!userAns) return false;
    return userAns.split("").sort().join("") === q.answer.split("").sort().join("");
  }

  function matchesActiveFilter(q) {
    if (state.onlyWrong && !state.wrongBook[q.id]) return false;
    if (state.moduleFilter !== "ALL" && q.module !== state.moduleFilter) return false;
    return true;
  }

  /* Inline Morph Confirmation (Zero blocking window.confirm) */
  function openInlineConfirm(msg, actionFn) {
    pendingConfirmAction = actionFn;
    const bar = document.getElementById("inlineConfirmBar");
    const msgEl = document.getElementById("inlineConfirmMsg");
    msgEl.textContent = msg;
    bar.hidden = false;
  }

  function closeInlineConfirm() {
    pendingConfirmAction = null;
    const bar = document.getElementById("inlineConfirmBar");
    if (bar) bar.hidden = true;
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

  function switchTab(tab, opts = {}) {
    const applySwitch = () => {
      state.tab = tab;
      closeDrawers();
      closeInlineConfirm();
      document.querySelectorAll(".view-pane").forEach((el) => {
        el.classList.toggle("active", el.id === `view-${tab}`);
      });
      document.querySelectorAll("[data-tab]").forEach((btn) => {
        btn.classList.toggle("active", btn.dataset.tab === tab);
      });
      updateMobileExamBarVisibility();
      if (tab === "guide") {
        renderHeroAndSyllabus();
      } else if (tab === "exam") {
        renderExam();
      }
      saveState();
      if (!opts.preserveScroll) {
        window.scrollTo({ top: 0, behavior: "instant" });
      }
      updateReadingProgressAndSpy();
    };

    if (!opts.skipTransition && document.startViewTransition && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      document.startViewTransition(applySwitch);
    } else {
      applySwitch();
    }
  }

  function jumpToHandbookSection(hbId, keyword = "") {
    switchTab("handbook", { preserveScroll: true });
    if (keyword) {
      const input = document.getElementById("hbSearchInput");
      input.value = keyword;
      runHandbookSearch(keyword, false);
    }
    requestAnimationFrame(() => {
      if (typeof activateHandbookByElementId === "function") {
        activateHandbookByElementId(hbId);
      }
      const target = document.getElementById(hbId);
      if (target) {
        target.scrollIntoView({ behavior: "smooth", block: "start" });
      }
      updateReadingProgressAndSpy();
    });
  }

  function jumpToModulePractice(modName) {
    state.moduleFilter = modName;
    state.onlyWrong = false;
    if (state.examMode === "exam") {
      state.examMode = "study";
    }
    // Find first question matching module in current paper, or first paper that has one
    let foundIdx = curPaper().questions.findIndex((q) => q.module === modName);
    if (foundIdx < 0) {
      for (let pIdx = 0; pIdx < DATA.papers.length; pIdx++) {
        const qIdx = DATA.papers[pIdx].questions.findIndex((q) => q.module === modName);
        if (qIdx >= 0) {
          state.paperIdx = pIdx;
          foundIdx = qIdx;
          break;
        }
      }
    }
    if (foundIdx >= 0) state.qIdx = foundIdx;
    saveState();
    switchTab("exam");
  }

  function jumpToWrongPractice() {
    const wrongIds = Object.keys(state.wrongBook);
    if (wrongIds.length === 0) {
      switchTab("exam");
      return;
    }
    state.onlyWrong = true;
    state.moduleFilter = "ALL";
    if (state.examMode === "exam") state.examMode = "study";
    let foundIdx = curPaper().questions.findIndex((q) => !!state.wrongBook[q.id]);
    if (foundIdx < 0) {
      for (let pIdx = 0; pIdx < DATA.papers.length; pIdx++) {
        const qIdx = DATA.papers[pIdx].questions.findIndex((q) => !!state.wrongBook[q.id]);
        if (qIdx >= 0) {
          state.paperIdx = pIdx;
          foundIdx = qIdx;
          break;
        }
      }
    }
    if (foundIdx >= 0) state.qIdx = foundIdx;
    saveState();
    switchTab("exam");
  }

  /* Hero Bento Metrics & Base Off Mute 6-Module Curriculum Index */
  function renderHeroAndSyllabus() {
    if (!DATA || !DATA.papers) return;
    let totalQ = 0;
    let totalDone = 0;
    let passedPapers = 0;

    const modStats = {};
    SYLLABUS_MODULES.forEach((m) => {
      modStats[m.name] = { total: 0, done: 0, correct: 0 };
    });

    DATA.papers.forEach((p) => {
      totalQ += p.questions.length;
      const ps = state.papersState[p.key] || { answers: {}, submitted: false };
      let paperRight = 0;

      p.questions.forEach((q) => {
        const ans = ps.answers[q.id] || "";
        const hasAns = ans.length > 0;
        const right = hasAns && isCorrect(q, ans);
        if (hasAns) totalDone += 1;
        if (right) paperRight += 1;

        if (modStats[q.module]) {
          modStats[q.module].total += 1;
          if (hasAns) modStats[q.module].done += 1;
          if (right) modStats[q.module].correct += 1;
        }
      });

      if (ps.submitted) {
        const passScore = Math.ceil(p.questions.length * 2 * 0.8);
        if (paperRight * 2 >= passScore) passedPapers += 1;
      }
    });

    const wrongTotal = Object.keys(state.wrongBook).length;
    const pct = totalQ > 0 ? Math.round((totalDone / totalQ) * 100) : 0;

    document.getElementById("hmTotal").textContent = String(totalQ);
    document.getElementById("hmDone").textContent = String(totalDone);
    document.getElementById("hmDonePct").textContent = `总覆盖率 ${pct}%`;
    document.getElementById("hmWrong").textContent = String(wrongTotal);
    document.getElementById("hmWrongHint").textContent = wrongTotal > 0
      ? `${wrongTotal} 道待攻克 · 点击立刻专练 →`
      : "零错题积压 · 点击前往模考 →";
    document.getElementById("hmPassed").textContent = `${passedPapers}/${DATA.papers.length}`;

    const wrongBtn = document.getElementById("headerWrongBtn");
    document.getElementById("headerWrongCount").textContent = String(wrongTotal);
    wrongBtn.classList.toggle("has-wrong", wrongTotal > 0);

    const rowsEl = document.getElementById("syllabusRows");
    if (rowsEl) {
      rowsEl.innerHTML = SYLLABUS_MODULES.map((m) => {
        const st = modStats[m.name] || { total: 0, done: 0, correct: 0 };
        const ratio = st.total > 0 ? st.done / st.total : 0;
        const accTxt = st.done > 0 ? `正确率 ${Math.round((st.correct / st.done) * 100)}%` : "尚未作答";
        const strongCls = st.done > 0 && (st.correct / st.done) >= 0.8 ? " is-strong" : "";
        return `
          <div class="syl-row">
            <div class="syl-code">${m.code}</div>
            <div class="syl-main">
              <div class="syl-title-line">
                <span class="syl-title">${escapeHtml(m.name)}</span>
                <span class="syl-lessons">${escapeHtml(m.lessons)}</span>
              </div>
              <div class="syl-desc">${escapeHtml(m.desc)}</div>
            </div>
            <div class="syl-prog-col">
              <div class="syl-prog-meta">
                <span>已刷 ${st.done}/${st.total} 题</span>
                <span>${accTxt}</span>
              </div>
              <div class="syl-bar-track">
                <div class="syl-bar-fill${strongCls}" style="transform:scaleX(${ratio.toFixed(4)})"></div>
              </div>
            </div>
            <div class="syl-weight">
              ${m.weight}%
              <small>考纲占比</small>
            </div>
            <div class="syl-actions">
              <button type="button" class="btn-micro m-press" data-hb-jump="${m.hbId}">[ 读讲义 ]</button>
              <button type="button" class="btn-micro btn-micro-accent m-press" data-mod-drill="${escapeHtml(m.name)}">练真题 (${st.total}) <span class="m-arrow" aria-hidden="true">→</span></button>
            </div>
          </div>
        `;
      }).join("");

      rowsEl.querySelectorAll("[data-hb-jump]").forEach((btn) => {
        btn.addEventListener("click", () => jumpToHandbookSection(btn.dataset.hbJump));
      });
      rowsEl.querySelectorAll("[data-mod-drill]").forEach((btn) => {
        btn.addEventListener("click", () => jumpToModulePractice(btn.dataset.modDrill));
      });
    }
  }

  function updateMobileExamBarVisibility() {
    const bar = document.getElementById("mobileExamBar");
    const show = state.tab === "exam" && state.examMode !== "review";
    bar.hidden = !show;
  }

  /* Guide & Handbook TOC + ScrollSpy */
  function renderGuide() {
    document.getElementById("guideArticle").innerHTML = DATA.guide.html;
    const guideToc = document.getElementById("guideTocList");
    guideToc.innerHTML = "";
    (DATA.guide.toc || []).forEach((item) => {
      const a = document.createElement("a");
      a.className = `toc-link lvl-${item.level}`;
      a.href = `#${item.id}`;
      a.dataset.spyTarget = item.id;
      a.textContent = item.title;
      a.addEventListener("click", (ev) => {
        ev.preventDefault();
        const target = document.getElementById(item.id);
        if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
      });
      guideToc.appendChild(a);
    });
  }

  let hbChapters = [];
  let hbActiveChapterIdx = 0;

  function formatLayeredPointList(olEl) {
    olEl.classList.add("hb-point-grid");
    const items = Array.from(olEl.children).filter((el) => el.tagName === "LI");
    items.forEach((li, idx) => {
      const rawHtml = li.innerHTML.trim();
      li.className = "hb-point-card";

      // 提取开头主标题（<strong>...</strong>）与后续内容
      const leadMatch = rawHtml.match(/^<strong>([\s\S]*?)<\/strong>\s*([：:]\s*)?([\s\S]*)$/);
      let titleHtml = "";
      let restHtml = rawHtml;
      if (leadMatch) {
        titleHtml = leadMatch[1].replace(/[：:]\s*$/, "");
        restHtml = (leadMatch[3] || "").trim();
      }

      // 将挤在一行里的 "- <strong>..." 或 " - ①" 自动拆分为独立子要点
      const normalized = restHtml.replace(/^\s*-\s+/, "");
      const subParts = normalized
        .split(/\s+-\s+(?=<strong>|[①②③④⑤⑥⑦⑧⑨⑩]|(?:<code|第\d|核心|注意|常见|代表|本质|记住|切忌|比如))/)
        .map((s) => s.trim())
        .filter(Boolean);

      const numBadge = `<span class="hb-point-num">${String(idx + 1).padStart(2, "0")}</span>`;

      if (titleHtml && subParts.length >= 2) {
        const subLis = subParts.map((part) => `<li class="hb-sub-item">${part}</li>`).join("");
        li.innerHTML = `
          <div class="hb-point-head">${numBadge}<div class="hb-point-title">${titleHtml}</div></div>
          <ul class="hb-sub-list">${subLis}</ul>
        `;
      } else if (titleHtml) {
        li.innerHTML = `
          <div class="hb-point-head">${numBadge}<div class="hb-point-title">${titleHtml}</div></div>
          ${normalized ? `<div class="hb-point-body">${normalized}</div>` : ""}
        `;
      } else {
        li.innerHTML = `<div class="hb-point-head">${numBadge}<div class="hb-point-body">${rawHtml}</div></div>`;
      }
    });
  }

  function shortChapterLabel(fullTitle, idx) {
    if (idx === 0) return "全局框架与选型";
    const m = fullTitle.match(/模块[一二三四五六][：:]\s*([^（(—\-]+)/);
    if (m) return m[1].trim();
    return fullTitle.slice(0, 12);
  }

  function shortSubLabel(fullTitle) {
    const clean = fullTitle.replace(/^[^\u4e00-\u9fa5A-Za-z0-9]+/, "").trim();
    if (clean.includes("大白话")) return "大白话精讲";
    if (clean.includes("速查表") || clean.includes("对照表")) return "核心速查表";
    if (clean.includes("文字坑")) return "考场文字坑";
    if (clean.includes("口诀")) return "一句话口诀";
    return clean.length > 10 ? clean.slice(0, 10) + "…" : clean;
  }

  function buildStructuredHandbook(art, rawHtml) {
    const temp = document.createElement("div");
    temp.innerHTML = rawHtml;
    const nodes = Array.from(temp.childNodes);

    const chapters = [];
    let currentChap = null;
    let inPart2 = false;

    const pushChapter = (id, kicker, title, anchorEl) => {
      currentChap = { id, kicker, title, anchorEl, nodes: [] };
      chapters.push(currentChap);
    };

    nodes.forEach((node) => {
      if (node.nodeType === Node.TEXT_NODE && !node.textContent.trim()) return;
      const tag = node.nodeType === Node.ELEMENT_NODE ? node.tagName : "";

      if (tag === "H1" || tag === "HR") return;
      if (tag === "BLOCKQUOTE" && !currentChap) return;

      if (tag === "H2") {
        const text = node.textContent.trim();
        if (text.includes("第二部分")) {
          inPart2 = true;
          return;
        }
        pushChapter(node.id || "hb-overview", "PART 01 · 全局考纲鸟瞰", text, node);
        return;
      }

      if (tag === "H3" && inPart2) {
        const text = node.textContent.trim();
        const modIdx = chapters.length;
        pushChapter(node.id || `hb-mod-${modIdx}`, `MODULE 0${modIdx} · 核心精讲`, text, node);
        return;
      }

      if (!currentChap) {
        pushChapter("hb-overview", "PART 01 · 全局考纲鸟瞰", "全局考纲鸟瞰与核心技术选型框架", null);
      }
      currentChap.nodes.push(node);
    });

    hbChapters = chapters;
    art.innerHTML = "";

    const bar = document.createElement("div");
    bar.className = "hb-chapter-bar";
    bar.id = "hbChapterBar";
    bar.setAttribute("role", "tablist");
    bar.setAttribute("aria-label", "知识模块切换");

    chapters.forEach((chap, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "hb-chap-tab";
      btn.dataset.chapIdx = String(idx);
      btn.setAttribute("role", "tab");
      btn.innerHTML = `<span class="hb-chap-idx">${String(idx).padStart(2, "0")}</span><span>${escapeHtml(shortChapterLabel(chap.title, idx))}</span>`;
      btn.addEventListener("click", () => {
        activateHandbookChapter(idx, "ALL", true);
      });
      bar.appendChild(btn);
    });
    art.appendChild(bar);

    chapters.forEach((chap, idx) => {
      const panel = document.createElement("div");
      panel.className = "hb-chapter-panel";
      panel.dataset.chapIdx = String(idx);

      const hero = document.createElement("div");
      hero.className = "hb-chapter-hero";
      hero.id = chap.id;
      hero.innerHTML = `
        <div class="hb-chapter-kicker">${escapeHtml(chap.kicker)}</div>
        <h2 class="hb-chapter-title">${escapeHtml(chap.title)}</h2>
      `;

      const subSplitTag = idx === 0 ? "H3" : "H4";
      const groups = [];
      let curGroup = null;

      chap.nodes.forEach((n) => {
        if (n.nodeType === Node.ELEMENT_NODE && n.tagName === subSplitTag) {
          curGroup = {
            id: n.id || `hb-sub-${idx}-${groups.length}`,
            title: n.textContent.trim(),
            headingEl: n,
            children: []
          };
          groups.push(curGroup);
        } else {
          if (!curGroup) {
            curGroup = { id: `hb-sub-${idx}-intro`, title: "核心导读", headingEl: null, children: [] };
            groups.push(curGroup);
          }
          curGroup.children.push(n);
        }
      });

      if (groups.length > 1) {
        const subTabs = document.createElement("div");
        subTabs.className = "hb-subtabs";
        const allBtn = document.createElement("button");
        allBtn.type = "button";
        allBtn.className = "hb-subtab active";
        allBtn.dataset.subTarget = "ALL";
        allBtn.textContent = "全部展开";
        allBtn.addEventListener("click", () => setChapterSubTab(panel, "ALL"));
        subTabs.appendChild(allBtn);

        groups.forEach((g) => {
          const sb = document.createElement("button");
          sb.type = "button";
          sb.className = "hb-subtab";
          sb.dataset.subTarget = g.id;
          sb.textContent = shortSubLabel(g.title);
          sb.addEventListener("click", () => setChapterSubTab(panel, g.id));
          subTabs.appendChild(sb);
        });
        hero.appendChild(subTabs);
      }

      panel.appendChild(hero);

      groups.forEach((g) => {
        const card = document.createElement("section");
        card.className = "hb-section-card";
        card.dataset.subId = g.id;
        if (g.title.includes("文字坑")) card.classList.add("tone-warn");
        else if (g.title.includes("口诀")) card.classList.add("tone-formula");

        if (g.headingEl) {
          const head = document.createElement("div");
          head.className = "hb-section-card-head";
          head.appendChild(g.headingEl);
          card.appendChild(head);
        }

        g.children.forEach((child) => {
          if (child.nodeType === Node.ELEMENT_NODE && child.tagName === "OL") {
            formatLayeredPointList(child);
          }
          card.appendChild(child);
        });

        panel.appendChild(card);
      });

      art.appendChild(panel);
    });

    activateHandbookChapter(Math.min(hbActiveChapterIdx, Math.max(0, chapters.length - 1)), "ALL", false);
  }

  function setChapterSubTab(panel, subId) {
    panel.querySelectorAll(".hb-subtab").forEach((b) => {
      b.classList.toggle("active", b.dataset.subTarget === subId);
    });
    panel.querySelectorAll(".hb-section-card").forEach((c) => {
      c.classList.toggle("is-hidden-sub", subId !== "ALL" && c.dataset.subId !== subId);
    });
  }

  function activateHandbookChapter(idx, subId = "ALL", scrollTop = false) {
    if (!hbChapters.length) return;
    const safeIdx = Math.max(0, Math.min(hbChapters.length - 1, idx));
    hbActiveChapterIdx = safeIdx;

    document.querySelectorAll("#hbChapterBar .hb-chap-tab").forEach((btn) => {
      const active = Number(btn.dataset.chapIdx) === safeIdx;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-selected", String(active));
    });

    document.querySelectorAll("#handbookArticle .hb-chapter-panel").forEach((panel) => {
      const active = Number(panel.dataset.chapIdx) === safeIdx;
      panel.classList.toggle("active", active);
      if (active) {
        setChapterSubTab(panel, subId);
      }
    });

    const activeChap = hbChapters[safeIdx];
    const lbl = document.getElementById("hbCurrentChapterLabel");
    const prevBtn = document.getElementById("hbPrevChapterBtn");
    const nextBtn = document.getElementById("hbNextChapterBtn");
    if (lbl && activeChap) {
      lbl.textContent = `[ ${String(safeIdx + 1).padStart(2, "0")} / ${String(hbChapters.length).padStart(2, "0")} ] ${shortChapterLabel(activeChap.title, safeIdx)}`;
    }
    if (prevBtn) {
      prevBtn.disabled = safeIdx <= 0;
      prevBtn.dataset.targetId = safeIdx > 0 ? hbChapters[safeIdx - 1].id : "";
    }
    if (nextBtn) {
      nextBtn.disabled = safeIdx >= hbChapters.length - 1;
      nextBtn.dataset.targetId = safeIdx < hbChapters.length - 1 ? hbChapters[safeIdx + 1].id : "";
    }

    document.querySelectorAll("#hbTocList .toc-link").forEach((link) => {
      link.classList.toggle("active", link.dataset.spyTarget === activeChap.id);
    });

    if (scrollTop) {
      const art = document.getElementById("handbookArticle");
      if (art) art.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  function activateHandbookByElementId(targetId) {
    if (!targetId) return;
    const el = document.getElementById(targetId);
    if (!el) return;
    const panel = el.closest(".hb-chapter-panel");
    if (panel) {
      activateHandbookChapter(Number(panel.dataset.chapIdx), "ALL", false);
    }
  }

  function renderHandbook() {
    const art = document.getElementById("handbookArticle");
    buildStructuredHandbook(art, DATA.handbook.html);

    const tocList = document.getElementById("hbTocList");
    tocList.innerHTML = "";
    handbookSections = (DATA.handbook.toc || []).filter((item) => !item.title.includes("第二部分"));

    handbookSections.forEach((item) => {
      const a = document.createElement("a");
      a.className = `toc-link lvl-${item.level}`;
      a.href = `#${item.id}`;
      a.dataset.spyTarget = item.id;
      a.textContent = item.title;
      a.addEventListener("click", (ev) => {
        ev.preventDefault();
        closeDrawers();
        activateHandbookByElementId(item.id);
        const target = document.getElementById(item.id);
        if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
      });
      tocList.appendChild(a);
    });

    if (hbChapters[hbActiveChapterIdx]) {
      document.querySelectorAll("#hbTocList .toc-link").forEach((link) => {
        link.classList.toggle("active", link.dataset.spyTarget === hbChapters[hbActiveChapterIdx].id);
      });
    }
  }

  function updateReadingProgressAndSpy() {
    const bar = document.getElementById("readingProgressBar");
    if (state.tab === "exam") {
      bar.style.transform = "scaleX(0)";
      return;
    }
    const docEl = document.documentElement;
    const maxScroll = Math.max(1, docEl.scrollHeight - window.innerHeight);
    const ratio = Math.min(1, Math.max(0, window.scrollY / maxScroll));
    bar.style.transform = `scaleX(${ratio.toFixed(4)})`;

    if (state.tab === "handbook") {
      return;
    }

    const activeTocItems = state.tab === "guide" ? (DATA.guide.toc || []) : [];
    if (!activeTocItems.length) return;
    let currentId = activeTocItems[0].id;
    const offsetLine = 160;

    activeTocItems.forEach((item) => {
      const el = document.getElementById(item.id);
      if (el && el.getBoundingClientRect().top <= offsetLine) {
        currentId = item.id;
      }
    });

    document.querySelectorAll("#guideTocList .toc-link").forEach((link) => {
      link.classList.toggle("active", link.dataset.spyTarget === currentId);
    });
  }

  /* Handbook Keyword Highlight + Multi-Hit Stepper */
  function focusHandbookHit(idx) {
    if (!hbHits.length) return;
    hbHitIdx = ((idx % hbHits.length) + hbHits.length) % hbHits.length;
    hbHits.forEach((m, i) => m.classList.toggle("hl-active", i === hbHitIdx));
    document.getElementById("hbHitCounter").textContent = `${hbHitIdx + 1}/${hbHits.length}`;
    const hitEl = hbHits[hbHitIdx];
    const panel = hitEl.closest(".hb-chapter-panel");
    if (panel) {
      activateHandbookChapter(Number(panel.dataset.chapIdx), "ALL", false);
    }
    hitEl.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  function runHandbookSearch(keyword, scrollFirst = true) {
    const art = document.getElementById("handbookArticle");
    const meta = document.getElementById("hbSearchMeta");
    const clearBtn = document.getElementById("hbSearchClear");
    const hitNav = document.getElementById("hbSearchNav");
    const kw = keyword.trim();

    clearBtn.hidden = !kw;
    buildStructuredHandbook(art, DATA.handbook.html);
    hbHits = [];
    hbHitIdx = -1;

    if (!kw) {
      meta.hidden = true;
      hitNav.hidden = true;
      return;
    }

    const escaped = kw.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const regex = new RegExp(escaped, "gi");

    const panels = art.querySelectorAll(".hb-chapter-panel");
    const chapHitCounts = new Map();

    panels.forEach((panel) => {
      const cIdx = Number(panel.dataset.chapIdx);
      let cCount = 0;
      const walker = document.createTreeWalker(panel, NodeFilter.SHOW_TEXT);
      const nodes = [];
      while (walker.nextNode()) {
        if (!walker.currentNode.parentElement?.closest(".hb-subtabs")) {
          nodes.push(walker.currentNode);
        }
      }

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
          hbHits.push(mark);
          cCount += 1;
          lastIdx = m.index + m[0].length;
        }
        if (lastIdx < node.nodeValue.length) {
          frag.appendChild(document.createTextNode(node.nodeValue.slice(lastIdx)));
        }
        node.parentNode.replaceChild(frag, node);
      });

      if (cCount > 0) chapHitCounts.set(cIdx, cCount);
    });

    document.querySelectorAll("#hbChapterBar .hb-chap-tab").forEach((btn) => {
      const cIdx = Number(btn.dataset.chapIdx);
      const cnt = chapHitCounts.get(cIdx) || 0;
      if (cnt > 0) {
        const dot = document.createElement("span");
        dot.className = "hb-hit-dot";
        dot.textContent = String(cnt);
        btn.appendChild(dot);
      }
    });

    meta.hidden = false;
    if (hbHits.length > 0) {
      hitNav.hidden = false;
      meta.textContent = `匹配到 ${hbHits.length} 处「${kw}」，可点击 ↑ / ↓ 或按 Enter 跨模块逐处跳转`;
      if (scrollFirst) {
        focusHandbookHit(0);
      } else {
        hbHitIdx = 0;
        hbHits[0].classList.add("hl-active");
        const firstPanel = hbHits[0].closest(".hb-chapter-panel");
        if (firstPanel) activateHandbookChapter(Number(firstPanel.dataset.chapIdx), "ALL", false);
        document.getElementById("hbHitCounter").textContent = `1/${hbHits.length}`;
      }
    } else {
      hitNav.hidden = true;
      meta.textContent = `讲义中未找到「${kw}」，可按 ⌘K 同步检索 235 道真题库`;
    }
  }

  /* Exam Timer & Submission */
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
        submitCurrentPaper();
      }
    }, 1000);
  }

  function renderTimer() {
    const el = document.getElementById("timerDisplay");
    if (state.examMode === "study") {
      el.textContent = "STUDY · 不限时";
      el.classList.remove("urgent");
      return;
    }
    if (state.examMode === "review") {
      el.textContent = "REVIEW · 全卷";
      el.classList.remove("urgent");
      return;
    }
    const sec = curPState().remainingSec;
    const mm = String(Math.floor(sec / 60)).padStart(2, "0");
    const ss = String(sec % 60).padStart(2, "0");
    el.textContent = `${mm}:${ss}`;
    el.classList.toggle("urgent", sec <= 300);
  }

  function submitCurrentPaper() {
    closeInlineConfirm();
    const ps = curPState();
    ps.submitted = true;
    curPaper().questions.forEach((q) => {
      if (!isCorrect(q, ps.answers[q.id])) state.wrongBook[q.id] = true;
      else delete state.wrongBook[q.id];
    });
    saveState();
    renderExam();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function renderPaperTabs() {
    const box = document.getElementById("paperTabs");
    box.innerHTML = "";
    const shortNames = [
      "官网20原题+精选",
      "217题库模考 B",
      "217题库模考 C",
      "217题库模考 D",
      "剩余35题补漏卷"
    ];
    DATA.papers.forEach((p, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.role = "tab";
      btn.ariaSelected = String(idx === state.paperIdx);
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

      btn.innerHTML = `
        <span class="pt-label">
          <span class="pt-vol">VOL.0${idx + 1}</span>
          <span class="pt-name">${shortNames[idx] || escapeHtml(p.title)}</span>
        </span>
        ${badgeHtml}
      `;
      btn.addEventListener("click", () => {
        closeInlineConfirm();
        state.paperIdx = idx;
        const firstMatch = DATA.papers[idx].questions.findIndex((q) => matchesActiveFilter(q));
        state.qIdx = firstMatch >= 0 ? firstMatch : 0;
        saveState();
        renderExam();
      });
      box.appendChild(btn);
    });
  }

  function renderFullReview() {
    const p = curPaper();
    const ps = curPState();
    const showAns = document.getElementById("reviewShowAnsToggle").checked;
    const onlyWrongBtn = document.getElementById("reviewOnlyWrongBtn");
    onlyWrongBtn.className = state.onlyWrong ? "btn-outline btn-sm m-press btn-active" : "btn-outline btn-sm m-press";
    onlyWrongBtn.textContent = state.onlyWrong ? "显示本卷全部题目" : "仅看错题本题目";

    const keyCard = document.getElementById("reviewKeyCard");
    if (showAns && !state.onlyWrong && state.moduleFilter === "ALL") {
      const cells = p.questions.map((item, idx) =>
        `<div class="key-cell"><span class="key-num">${String(idx + 1).padStart(2, "0")}</span><span class="key-ans">${escapeHtml(item.answer)}</span></div>`
      ).join("");
      keyCard.hidden = false;
      keyCard.innerHTML = `<div class="mono-bracket" style="margin-bottom:6px">[ QUICK ANSWER KEY ]</div><h3 style="margin:0 0 12px;font-family:var(--font-display)">${escapeHtml(p.title)} · 速查答案矩阵</h3><div class="key-matrix-grid">${cells}</div>`;
    } else {
      keyCard.hidden = true;
    }

    const filtered = p.questions.filter((q) => matchesActiveFilter(q));
    const list = document.getElementById("reviewQuestionsList");
    if (filtered.length === 0) {
      list.innerHTML = `<div class="review-empty">当前筛选条件下本卷暂无匹配题目，可切换上方套卷或点击「恢复全卷」。</div>`;
      return;
    }

    list.innerHTML = filtered.map((q) => {
      const kind = q.type === "single" ? "单选 · 2分" : "多选 · 2分";
      const uAns = ps.answers[q.id] || "";
      const opts = Object.entries(q.options).map(([k, v]) => {
        let liCls = "";
        if (showAns) {
          if (q.answer.includes(k)) liCls = "is-ans";
          else if (uAns.includes(k)) liCls = "is-user-wrong";
        }
        return `<li class="${liCls}"><strong>${escapeHtml(k)}.</strong> <span>${escapeHtml(v)}</span></li>`;
      }).join("");

      const userStatus = uAns
        ? (isCorrect(q, uAns) ? ` ｜ 你的作答：${uAns} ✓` : ` ｜ 你的作答：${uAns} ✗`)
        : "";

      const ansBlock = showAns
        ? `<div class="review-ans"><strong>【标准答案：${escapeHtml(q.answer)}】</strong>${escapeHtml(userStatus)} ｜ ${escapeHtml(q.source)}<br />${escapeHtml(q.explanation)}</div>`
        : "";

      return `
        <div class="review-item">
          <div class="q-tags">
            <span class="badge badge-idx">Q.${String(q.num).padStart(2, "0")}</span>
            <span class="badge ${q.type === "single" ? "badge-single" : "badge-multi"}">${kind}</span>
            <span class="badge">${escapeHtml(q.module)}</span>
            <span class="badge badge-warm">${escapeHtml(q.source)}</span>
          </div>
          <div class="review-stem">${escapeHtml(q.stem)}</div>
          <ul class="review-opts">${opts}</ul>
          ${ansBlock}
        </div>
      `;
    }).join("");
  }

  function renderFilterBanner(p) {
    const banner = document.getElementById("activeFilterBanner");
    const txt = document.getElementById("activeFilterText");
    const sel = document.getElementById("moduleFilterSelect");
    sel.value = state.moduleFilter || "ALL";

    const parts = [];
    if (state.moduleFilter !== "ALL") parts.push(`模块「${state.moduleFilter}」`);
    if (state.onlyWrong) parts.push("仅错题本");

    if (parts.length > 0) {
      const matchCount = p.questions.filter((q) => matchesActiveFilter(q)).length;
      banner.hidden = false;
      txt.textContent = `筛选生效：${parts.join(" + ")}（本卷匹配 ${matchCount} 题）`;
    } else {
      banner.hidden = true;
    }
  }

  function renderExam() {
    renderPaperTabs();
    renderTimer();
    renderHeroAndSyllabus();

    const p = curPaper();
    const ps = curPState();
    if (state.qIdx >= p.questions.length) state.qIdx = 0;
    const q = curQ();

    document.getElementById("paperSubtitle").textContent = `${p.title} — ${p.subtitle}`;
    document.querySelectorAll("[data-exam-mode]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.examMode === state.examMode);
    });
    renderFilterBanner(p);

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
    submitBtn.hidden = ps.submitted;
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
        ? `已突破 ${passScore} 分认证及格线`
        : `距 ${passScore} 分达标线尚有差距，建议点击右侧「只看错题」靶向复盘`;
      document.getElementById("scoreSub").textContent = `单选正确 ${rSingle}/${totalSingle} (${rSingle * 2}分) · 多选正确 ${rMulti}/${totalMulti} (${rMulti * 2}分)`;
      document.getElementById("scoreValue").textContent = `${score} / ${maxScore} 分`;
    } else {
      banner.hidden = true;
    }

    // Current question card
    const qCard = document.getElementById("questionCard");
    qCard.dataset.qtype = q.type;
    const progFill = document.getElementById("examProgressFill");
    const ratio = p.questions.length ? ((state.qIdx + 1) / p.questions.length) : 0;
    progFill.style.transform = `scaleX(${ratio.toFixed(4)})`;

    document.getElementById("qIdxTag").textContent = `Q.${String(q.num).padStart(2, "0")} / ${p.questions.length}`;
    const typeTag = document.getElementById("qTypeTag");
    typeTag.textContent = q.type === "single" ? "单选题 · 2 PTS" : "多选题 · 2 PTS（漏选/错选 0 分）";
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
      btn.innerHTML = `<span class="opt-key">${escapeHtml(k)}</span><span>${escapeHtml(v)}</span>`;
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
      const statusTxt = uAns ? (ok ? "✓ 回答正确" : `✗ 你的作答：${uAns}`) : "— 未作答";
      document.getElementById("expAnswerLine").textContent = `[ 标准答案：${q.answer} ]  ${statusTxt}`;
      document.getElementById("expBody").textContent = q.explanation;
    } else {
      expPanel.hidden = true;
    }

    const isFlagged = !!ps.flags[q.id];
    const isRevealed = !!ps.revealed[q.id];
    document.getElementById("flagQBtn").className = isFlagged ? "btn-outline m-press btn-active" : "btn-outline m-press";
    document.getElementById("flagQBtn").textContent = isFlagged ? "已标存疑" : "标记存疑";
    document.getElementById("mFlagBtn").className = isFlagged ? "m-bar-btn btn-active" : "m-bar-btn";
    document.getElementById("mRevealBtn").className = isRevealed ? "m-bar-btn btn-active" : "m-bar-btn";
    document.getElementById("mProgressTxt").textContent = `${q.num}/${p.questions.length}`;

    // Sheet stats & matrix
    const wrongTotal = Object.keys(state.wrongBook).length;
    const answeredCount = p.questions.filter((item) => (ps.answers[item.id] || "").length > 0).length;
    const flaggedCount = p.questions.filter((item) => !!ps.flags[item.id]).length;
    document.getElementById("stAns").textContent = `${answeredCount}/${p.questions.length}`;
    document.getElementById("stFlag").textContent = String(flaggedCount);
    document.getElementById("stWrong").textContent = String(wrongTotal);

    const onlyBtn = document.getElementById("onlyWrongBtn");
    onlyBtn.className = state.onlyWrong ? "btn-outline btn-sm m-press btn-active" : "btn-outline btn-sm m-press";
    onlyBtn.textContent = state.onlyWrong ? "显示全部" : "只看错题";

    const grid = document.getElementById("sheetGrid");
    grid.innerHTML = "";
    p.questions.forEach((item, idx) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "s-btn";
      b.textContent = String(item.num).padStart(2, "0");
      if (idx === state.qIdx) b.classList.add("current");
      const ans = ps.answers[item.id] || "";
      const evaluated = ps.submitted || (state.examMode === "study" && ans.length > 0);
      if (evaluated) b.classList.add(isCorrect(item, ans) ? "right" : "bad");
      else if (ans.length > 0) b.classList.add("answered");
      if (ps.flags[item.id]) b.classList.add("flagged");
      if (!matchesActiveFilter(item)) b.classList.add("dimmed");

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
    const questions = curPaper().questions;
    const hasFilter = state.onlyWrong || state.moduleFilter !== "ALL";
    let idx = state.qIdx + delta;

    if (hasFilter) {
      while (idx >= 0 && idx < questions.length && !matchesActiveFilter(questions[idx])) {
        idx += delta > 0 ? 1 : -1;
      }
    }

    if (idx >= 0 && idx < questions.length) {
      state.qIdx = idx;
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

  function toggleReveal() {
    const ps = curPState();
    const q = curQ();
    ps.revealed[q.id] = !ps.revealed[q.id];
    saveState();
    renderExam();
  }

  /* Tab 04: Tactile Downloads & Official Syllabus Weight Table */
  function renderDownloads() {
    const box = document.getElementById("downloadsList");
    box.innerHTML = DATA.downloads.map((d, i) => `
      <div class="dl-card">
        <div>
          <div class="dl-spec">[ ARCHIVE 0${i + 1} · ${escapeHtml(d.badge)} · ${escapeHtml(d.size)} ]</div>
          <h4>${escapeHtml(d.title)}</h4>
          <p>${escapeHtml(d.desc)}</p>
        </div>
        <div class="dl-footer">
          <span class="dl-filename" title="${escapeHtml(d.filename)}">${escapeHtml(d.filename)}</span>
          <a class="dl-link m-press" href="${escapeHtml(d.url)}" download="${escapeHtml(d.filename)}">获取文件 ↓</a>
        </div>
      </div>
    `).join("");

    const tbody = document.getElementById("syllabusWeightTableBody");
    if (tbody) {
      tbody.innerHTML = SYLLABUS_MODULES.map((m) => `
        <tr>
          <td><span class="syl-code">${m.code}</span></td>
          <td><strong>${escapeHtml(m.name)}</strong></td>
          <td>
            <span class="weight-bar-inline">
              <span>${m.weight}%</span>
              <i style="width:${m.weight * 3}px"></i>
            </span>
          </td>
          <td>${escapeHtml(m.qRange)}</td>
          <td><span class="syl-lessons">${escapeHtml(m.lessons)}</span></td>
          <td>
            <div class="syl-actions">
              <button type="button" class="btn-micro m-press" data-dl-hb="${m.hbId}">[ 讲义 ]</button>
              <button type="button" class="btn-micro btn-micro-accent m-press" data-dl-mod="${escapeHtml(m.name)}">练题 →</button>
            </div>
          </td>
        </tr>
      `).join("");

      tbody.querySelectorAll("[data-dl-hb]").forEach((btn) => {
        btn.addEventListener("click", () => jumpToHandbookSection(btn.dataset.dlHb));
      });
      tbody.querySelectorAll("[data-dl-mod]").forEach((btn) => {
        btn.addEventListener("click", () => jumpToModulePractice(btn.dataset.dlMod));
      });
    }
  }

  /* Global ⌘K Command Palette */
  function openCommandPalette() {
    const dlg = document.getElementById("cmdDialog");
    if (!dlg.open) dlg.showModal();
    const input = document.getElementById("cmdInput");
    input.focus();
    input.select();
    renderCommandResults(input.value);
  }

  function closeCommandPalette() {
    const dlg = document.getElementById("cmdDialog");
    if (dlg.open) dlg.close();
  }

  function renderCommandResults(rawQuery) {
    const box = document.getElementById("cmdResults");
    const q = rawQuery.trim().toLowerCase();

    if (!q) {
      const chapHtml = SYLLABUS_MODULES.map((m) => `
        <button type="button" class="cmd-item" data-cmd-type="hb" data-hb-id="${m.hbId}" data-kw="">
          <div class="cmd-item-top">
            <span class="cmd-item-title">${m.code} · ${escapeHtml(m.name)}</span>
            <span class="cmd-item-tag">${m.weight}% · ${escapeHtml(m.lessons)}</span>
          </div>
          <div class="cmd-item-sub">${escapeHtml(m.desc)}</div>
        </button>
      `).join("");
      box.innerHTML = `<div class="cmd-group-title">考纲核心章节速跳</div>${chapHtml}`;
      bindCmdResultClicks(box);
      return;
    }

    const matchedToc = (DATA.handbook.toc || []).filter((t) =>
      t.title.toLowerCase().includes(q)
    ).slice(0, 6);

    const matchedQuestions = [];
    DATA.papers.forEach((p, pIdx) => {
      p.questions.forEach((item, qIdx) => {
        if (matchedQuestions.length >= 14) return;
        const hay = `${item.stem} ${item.module} ${item.explanation} ${Object.values(item.options).join(" ")}`.toLowerCase();
        if (hay.includes(q)) {
          matchedQuestions.push({ pIdx, qIdx, item });
        }
      });
    });

    let html = "";
    html += `<div class="cmd-group-title">通关宝典讲义检索</div>`;
    if (matchedToc.length > 0) {
      html += matchedToc.map((t) => `
        <button type="button" class="cmd-item" data-cmd-type="hb" data-hb-id="${t.id}" data-kw="${escapeHtml(rawQuery.trim())}">
          <div class="cmd-item-top">
            <span class="cmd-item-title">${escapeHtml(t.title)}</span>
            <span class="cmd-item-tag">跳转讲义 ↵</span>
          </div>
        </button>
      `).join("");
    } else {
      html += `
        <button type="button" class="cmd-item" data-cmd-type="hb-search" data-kw="${escapeHtml(rawQuery.trim())}">
          <div class="cmd-item-top">
            <span class="cmd-item-title">在 11 课时全文中检索「${escapeHtml(rawQuery.trim())}」</span>
            <span class="cmd-item-tag">全文高亮 ↵</span>
          </div>
        </button>
      `;
    }

    html += `<div class="cmd-group-title">235 道真题库匹配 (${matchedQuestions.length}${matchedQuestions.length >= 14 ? "+" : ""})</div>`;
    if (matchedQuestions.length > 0) {
      html += matchedQuestions.map(({ pIdx, qIdx, item }) => `
        <button type="button" class="cmd-item" data-cmd-type="q" data-pidx="${pIdx}" data-qidx="${qIdx}">
          <div class="cmd-item-top">
            <span class="cmd-item-title">${escapeHtml(item.stem.slice(0, 56))}${item.stem.length > 56 ? "..." : ""}</span>
            <span class="cmd-item-tag">VOL.0${pIdx + 1} · Q${String(item.num).padStart(2, "0")}</span>
          </div>
          <div class="cmd-item-sub">[${escapeHtml(item.module)}] 标准答案：${escapeHtml(item.answer)} — ${escapeHtml(item.explanation.slice(0, 68))}...</div>
        </button>
      `).join("");
    } else {
      html += `<div style="padding:10px 8px;font-size:12.5px;color:var(--ink-muted)">未找到匹配的真题题干或解析。</div>`;
    }

    box.innerHTML = html;
    bindCmdResultClicks(box);
  }

  function bindCmdResultClicks(box) {
    box.querySelectorAll(".cmd-item").forEach((btn) => {
      btn.addEventListener("click", () => {
        const kind = btn.dataset.cmdType;
        closeCommandPalette();
        if (kind === "hb") {
          jumpToHandbookSection(btn.dataset.hbId, btn.dataset.kw || "");
        } else if (kind === "hb-search") {
          switchTab("handbook");
          const input = document.getElementById("hbSearchInput");
          input.value = btn.dataset.kw || "";
          runHandbookSearch(input.value, true);
        } else if (kind === "q") {
          state.paperIdx = Number(btn.dataset.pidx) || 0;
          state.qIdx = Number(btn.dataset.qidx) || 0;
          state.onlyWrong = false;
          state.moduleFilter = "ALL";
          if (state.examMode === "review") state.examMode = "study";
          saveState();
          switchTab("exam");
        }
      });
    });
  }

  function bindEvents() {
    document.getElementById("brandHomeBtn").addEventListener("click", () => switchTab("guide"));
    document.getElementById("brandHomeBtn").addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        switchTab("guide");
      }
    });

    document.querySelectorAll("[data-tab]").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });
    document.querySelectorAll("[data-jump-tab]").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.jumpTab));
    });

    document.getElementById("headerWrongBtn").addEventListener("click", jumpToWrongPractice);
    document.getElementById("hmWrongCell").addEventListener("click", jumpToWrongPractice);
    document.getElementById("hmWrongCell").addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        jumpToWrongPractice();
      }
    });

    // Drawers
    document.getElementById("hbTocToggle").addEventListener("click", () => openDrawer("hbTocSidebar"));
    document.getElementById("hbTocClose").addEventListener("click", closeDrawers);
    document.getElementById("mSheetBtn").addEventListener("click", () => openDrawer("sheetSidebar"));
    document.getElementById("sheetCloseBtn").addEventListener("click", closeDrawers);
    document.getElementById("drawerBackdrop").addEventListener("click", closeDrawers);

    // Handbook Search & Chapter Stepper
    const searchInput = document.getElementById("hbSearchInput");
    let searchTimer = null;
    searchInput.addEventListener("input", () => {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => runHandbookSearch(searchInput.value, true), 160);
    });
    searchInput.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" && hbHits.length > 0) {
        ev.preventDefault();
        focusHandbookHit(ev.shiftKey ? hbHitIdx - 1 : hbHitIdx + 1);
      }
    });
    document.getElementById("hbPrevHit").addEventListener("click", () => focusHandbookHit(hbHitIdx - 1));
    document.getElementById("hbNextHit").addEventListener("click", () => focusHandbookHit(hbHitIdx + 1));
    document.getElementById("hbSearchClear").addEventListener("click", () => {
      searchInput.value = "";
      runHandbookSearch("", false);
    });

    document.getElementById("hbPrevChapterBtn").addEventListener("click", () => {
      if (hbActiveChapterIdx > 0) activateHandbookChapter(hbActiveChapterIdx - 1, "ALL", true);
    });
    document.getElementById("hbNextChapterBtn").addEventListener("click", () => {
      if (hbActiveChapterIdx < hbChapters.length - 1) activateHandbookChapter(hbActiveChapterIdx + 1, "ALL", true);
    });

    // Exam Mode, Filter & Actions
    document.querySelectorAll("[data-exam-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        closeInlineConfirm();
        state.examMode = btn.dataset.examMode;
        saveState();
        renderExam();
      });
    });

    document.getElementById("moduleFilterSelect").addEventListener("change", (ev) => {
      state.moduleFilter = ev.target.value;
      if (state.moduleFilter !== "ALL") {
        const idx = curPaper().questions.findIndex((q) => matchesActiveFilter(q));
        if (idx >= 0) state.qIdx = idx;
      }
      saveState();
      renderExam();
    });

    document.getElementById("clearFilterBtn").addEventListener("click", () => {
      state.moduleFilter = "ALL";
      state.onlyWrong = false;
      saveState();
      renderExam();
    });

    document.getElementById("jumpHandbookFromQ").addEventListener("click", () => {
      const q = curQ();
      const hbId = MODULE_TO_HB[q.module] || "hb-h2";
      jumpToHandbookSection(hbId);
    });

    document.getElementById("reviewShowAnsToggle").addEventListener("change", renderFullReview);
    document.getElementById("reviewOnlyWrongBtn").addEventListener("click", () => {
      state.onlyWrong = !state.onlyWrong;
      saveState();
      renderExam();
    });

    document.getElementById("prevQBtn").addEventListener("click", () => moveQuestion(-1));
    document.getElementById("nextQBtn").addEventListener("click", () => moveQuestion(1));
    document.getElementById("mPrevBtn").addEventListener("click", () => moveQuestion(-1));
    document.getElementById("mNextBtn").addEventListener("click", () => moveQuestion(1));
    document.getElementById("flagQBtn").addEventListener("click", toggleFlag);
    document.getElementById("mFlagBtn").addEventListener("click", toggleFlag);
    document.getElementById("revealQBtn").addEventListener("click", toggleReveal);
    document.getElementById("mRevealBtn").addEventListener("click", toggleReveal);

    // Inline Morph Confirm Handlers
    document.getElementById("inlineConfirmYes").addEventListener("click", () => {
      const fn = pendingConfirmAction;
      closeInlineConfirm();
      if (typeof fn === "function") fn();
    });
    document.getElementById("inlineConfirmNo").addEventListener("click", closeInlineConfirm);

    document.getElementById("submitExamBtn").addEventListener("click", () => {
      const ps = curPState();
      if (ps.submitted) return;
      const totalQ = curPaper().questions.length;
      const done = curPaper().questions.filter((q) => (ps.answers[q.id] || "").length > 0).length;
      if (done < totalQ) {
        openInlineConfirm(`已答 ${done}/${totalQ} 题，确认现在交卷？`, () => submitCurrentPaper());
      } else {
        submitCurrentPaper();
      }
    });

    document.getElementById("resetExamBtn").addEventListener("click", () => {
      openInlineConfirm("确认清空本卷作答并重置 60 分钟？", () => {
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
    });

    document.getElementById("onlyWrongBtn").addEventListener("click", () => {
      state.onlyWrong = !state.onlyWrong;
      if (state.onlyWrong) {
        const idx = curPaper().questions.findIndex((q) => matchesActiveFilter(q));
        if (idx >= 0) state.qIdx = idx;
      }
      saveState();
      renderExam();
    });

    document.getElementById("clearWrongBtn").addEventListener("click", () => {
      if (Object.keys(state.wrongBook).length === 0) return;
      openInlineConfirm("确认清空全部累计错题本记录？", () => {
        state.wrongBook = {};
        state.onlyWrong = false;
        saveState();
        renderExam();
      });
    });

    // Global ⌘K Command Palette Events
    document.getElementById("openCmdBtn").addEventListener("click", openCommandPalette);
    document.getElementById("heroCmdBtn").addEventListener("click", openCommandPalette);
    document.getElementById("cmdCloseBtn").addEventListener("click", closeCommandPalette);
    const cmdDialog = document.getElementById("cmdDialog");
    cmdDialog.addEventListener("click", (ev) => {
      if (ev.target === cmdDialog) closeCommandPalette();
    });
    const cmdInput = document.getElementById("cmdInput");
    cmdInput.addEventListener("input", () => renderCommandResults(cmdInput.value));
    document.querySelectorAll("[data-cmd-kw]").forEach((chip) => {
      chip.addEventListener("click", () => {
        cmdInput.value = chip.dataset.cmdKw;
        renderCommandResults(cmdInput.value);
        cmdInput.focus();
      });
    });

    // Scroll Progress & Spy (passive listener)
    window.addEventListener("scroll", updateReadingProgressAndSpy, { passive: true });

    // Global Keyboard Shortcuts
    document.addEventListener("keydown", (ev) => {
      if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === "k") {
        ev.preventDefault();
        if (cmdDialog.open) closeCommandPalette();
        else openCommandPalette();
        return;
      }
      if (cmdDialog.open) return;

      const tag = ((ev.target && ev.target.tagName) || "").toLowerCase();
      if (tag === "input" || tag === "textarea" || tag === "select") return;
      if (ev.metaKey || ev.ctrlKey || ev.altKey) return;

      if (ev.key === "/" && state.tab === "handbook") {
        ev.preventDefault();
        document.getElementById("hbSearchInput").focus();
        return;
      }

      if (state.tab !== "exam" || state.examMode === "review") return;

      if (ev.key === "ArrowLeft") {
        ev.preventDefault();
        moveQuestion(-1);
      } else if (ev.key === "ArrowRight") {
        ev.preventDefault();
        moveQuestion(1);
      } else if (ev.key === " ") {
        ev.preventDefault();
        if (document.activeElement && typeof document.activeElement.blur === "function") {
          document.activeElement.blur();
        }
        toggleReveal();
      } else if (ev.key.toLowerCase() === "f") {
        ev.preventDefault();
        toggleFlag();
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
    renderGuide();
    renderHandbook();
    renderDownloads();
    bindEvents();
    renderExam();
    switchTab(state.tab || "guide", { skipTransition: true });
    startTimer();
  }

  init().catch((err) => {
    document.body.innerHTML = `<div style="padding:24px;font-family:sans-serif">加载学习资料失败：${escapeHtml(err.message)}</div>`;
  });
})();


/* ==========================================================================
   Apple Store 交互增强层：分段弹簧滑块、磨砂顶栏深化、切题轻盈过渡
   ========================================================================== */
(() => {
  const syncSegmentedThumb = (containerId, thumbId, itemSelector) => {
    const container = document.getElementById(containerId);
    const thumb = document.getElementById(thumbId);
    if (!container || !thumb) return;

    const update = () => {
      const active = container.querySelector(`${itemSelector}.active`);
      if (!active || container.offsetWidth === 0) return;
      const cRect = container.getBoundingClientRect();
      const aRect = active.getBoundingClientRect();
      const offsetX = aRect.left - cRect.left;
      thumb.style.width = `${aRect.width}px`;
      thumb.style.transform = `translate3d(${offsetX}px, 0, 0)`;
      thumb.classList.add('is-ready');
    };

    const observer = new MutationObserver(() => {
      requestAnimationFrame(update);
    });
    observer.observe(container, { attributes: true, subtree: true, attributeFilter: ['class'] });

    window.addEventListener('resize', () => requestAnimationFrame(update), { passive: true });
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(() => requestAnimationFrame(update));
    }
    requestAnimationFrame(update);
    setTimeout(update, 180);
  };

  // 1. 顶部主导航 & 模考模式分段弹簧滑块
  syncSegmentedThumb('desktopNav', 'navThumb', '.nav-pill');
  syncSegmentedThumb('modeSwitch', 'modeThumb', '.mode-chip');

  // 2. 顶部磨砂导航栏滚动深化
  const header = document.getElementById('siteHeader');
  if (header) {
    const onScroll = () => {
      header.classList.toggle('is-scrolled', window.scrollY > 8);
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  // 3. 切题轻盈微过渡（监听题干变化）
  const qStem = document.getElementById('qStem');
  const qCard = document.getElementById('questionCard');
  if (qStem && qCard) {
    let lastStem = '';
    const stemObs = new MutationObserver(() => {
      const next = qStem.textContent || '';
      if (next && next !== lastStem) {
        lastStem = next;
        qCard.classList.remove('is-switching');
        void qCard.offsetWidth;
        qCard.classList.add('is-switching');
      }
    });
    stemObs.observe(qStem, { childList: true, characterData: true, subtree: true });
  }

  // 4. 切换到模考页时重新同步模式滑块（隐藏态切可见态）
  const examView = document.getElementById('view-exam');
  if (examView) {
    const viewObs = new MutationObserver(() => {
      if (examView.classList.contains('active')) {
        window.dispatchEvent(new Event('resize'));
      }
    });
    viewObs.observe(examView, { attributes: true, attributeFilter: ['class'] });
  }

  // 5. 跟随鼠标的 WebGL 流水烟雾与彩墨物理模拟（Navier-Stokes 涡旋流体 + 自动休眠 + 2D 降级）
  const trailCanvas = document.getElementById('cursorTrailCanvas');
  const finePointer = window.matchMedia('(hover: hover) and (pointer: fine)');
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  if (trailCanvas && finePointer.matches && !reducedMotion.matches) {
    const initWebGLFluidInk = (canvas) => {
      const glOpts = { alpha: true, depth: false, stencil: false, antialias: false, preserveDrawingBuffer: false, premultipliedAlpha: true };
      let gl = canvas.getContext('webgl2', glOpts);
      const isWebGL2 = !!gl;
      if (!gl) gl = canvas.getContext('webgl', glOpts) || canvas.getContext('experimental-webgl', glOpts);
      if (!gl) return false;

      let halfFloatTexType;
      let supportLinearFiltering;
      if (isWebGL2) {
        gl.getExtension('EXT_color_buffer_float');
        supportLinearFiltering = !!gl.getExtension('OES_texture_float_linear');
        halfFloatTexType = gl.HALF_FLOAT;
      } else {
        const hf = gl.getExtension('OES_texture_half_float');
        supportLinearFiltering = !!gl.getExtension('OES_texture_half_float_linear');
        if (!hf) return false;
        halfFloatTexType = hf.HALF_FLOAT_OES;
      }

      const getFormat = (internalFormat, format) => {
        const tex = gl.createTexture();
        gl.bindTexture(gl.TEXTURE_2D, tex);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        gl.texImage2D(gl.TEXTURE_2D, 0, internalFormat, 4, 4, 0, format, halfFloatTexType, null);
        const fbo = gl.createFramebuffer();
        gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
        gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
        const status = gl.checkFramebufferStatus(gl.FRAMEBUFFER);
        gl.deleteFramebuffer(fbo);
        gl.deleteTexture(tex);
        return status === gl.FRAMEBUFFER_COMPLETE ? { internalFormat, format } : null;
      };

      const formatRGBA = isWebGL2
        ? (getFormat(gl.RGBA16F, gl.RGBA) || getFormat(gl.RGBA, gl.RGBA))
        : getFormat(gl.RGBA, gl.RGBA);
      const formatRG = isWebGL2
        ? (getFormat(gl.RG16F, gl.RG) || formatRGBA)
        : formatRGBA;
      const formatR = isWebGL2
        ? (getFormat(gl.R16F, gl.RED) || formatRGBA)
        : formatRGBA;
      if (!formatRGBA || !formatRG || !formatR) return false;

      const compileShader = (type, source) => {
        const sh = gl.createShader(type);
        gl.shaderSource(sh, source);
        gl.compileShader(sh);
        if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
          gl.deleteShader(sh);
          return null;
        }
        return sh;
      };

      const createProgram = (vsSrc, fsSrc) => {
        const vs = compileShader(gl.VERTEX_SHADER, vsSrc);
        const fs = compileShader(gl.FRAGMENT_SHADER, fsSrc);
        if (!vs || !fs) return null;
        const prog = gl.createProgram();
        gl.attachShader(prog, vs);
        gl.attachShader(prog, fs);
        gl.linkProgram(prog);
        if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return null;
        const uniforms = {};
        const count = gl.getProgramParameter(prog, gl.ACTIVE_UNIFORMS);
        for (let i = 0; i < count; i++) {
          const info = gl.getActiveUniform(prog, i);
          uniforms[info.name] = gl.getUniformLocation(prog, info.name);
        }
        return { program: prog, uniforms };
      };

      const baseVS = `
        precision highp float;
        attribute vec2 aPosition;
        varying vec2 vUv;
        varying vec2 vL;
        varying vec2 vR;
        varying vec2 vT;
        varying vec2 vB;
        uniform vec2 texelSize;
        void main () {
          vUv = aPosition * 0.5 + 0.5;
          vL = vUv - vec2(texelSize.x, 0.0);
          vR = vUv + vec2(texelSize.x, 0.0);
          vT = vUv + vec2(0.0, texelSize.y);
          vB = vUv - vec2(0.0, texelSize.y);
          gl_Position = vec4(aPosition, 0.0, 1.0);
        }
      `;

      const splatFS = `
        precision highp float;
        varying vec2 vUv;
        uniform sampler2D uTarget;
        uniform float aspectRatio;
        uniform vec3 color;
        uniform vec2 point;
        uniform float radius;
        void main () {
          vec2 p = vUv - point.xy;
          p.x *= aspectRatio;
          vec3 splat = exp(-dot(p, p) / radius) * color;
          vec3 base = texture2D(uTarget, vUv).xyz;
          gl_FragColor = vec4(base + splat, 1.0);
        }
      `;

      const advectionFS = `
        precision highp float;
        varying vec2 vUv;
        uniform sampler2D uVelocity;
        uniform sampler2D uSource;
        uniform vec2 texelSize;
        uniform float dt;
        uniform float dissipation;
        void main () {
          vec2 coord = vUv - dt * texture2D(uVelocity, vUv).xy * texelSize;
          vec4 res = texture2D(uSource, coord);
          float decay = 1.0 + dissipation * dt;
          gl_FragColor = res / decay;
        }
      `;

      const divergenceFS = `
        precision mediump float;
        varying vec2 vUv;
        varying vec2 vL;
        varying vec2 vR;
        varying vec2 vT;
        varying vec2 vB;
        uniform sampler2D uVelocity;
        void main () {
          float L = texture2D(uVelocity, vL).x;
          float R = texture2D(uVelocity, vR).x;
          float T = texture2D(uVelocity, vT).y;
          float B = texture2D(uVelocity, vB).y;
          vec2 C = texture2D(uVelocity, vUv).xy;
          if (vL.x < 0.0) L = -C.x;
          if (vR.x > 1.0) R = -C.x;
          if (vT.y > 1.0) T = -C.y;
          if (vB.y < 0.0) B = -C.y;
          float div = 0.5 * (R - L + T - B);
          gl_FragColor = vec4(div, 0.0, 0.0, 1.0);
        }
      `;

      const curlFS = `
        precision mediump float;
        varying vec2 vUv;
        varying vec2 vL;
        varying vec2 vR;
        varying vec2 vT;
        varying vec2 vB;
        uniform sampler2D uVelocity;
        void main () {
          float L = texture2D(uVelocity, vL).y;
          float R = texture2D(uVelocity, vR).y;
          float T = texture2D(uVelocity, vT).x;
          float B = texture2D(uVelocity, vB).x;
          float vorticity = R - L - T + B;
          gl_FragColor = vec4(0.5 * vorticity, 0.0, 0.0, 1.0);
        }
      `;

      const vorticityFS = `
        precision highp float;
        varying vec2 vUv;
        varying vec2 vL;
        varying vec2 vR;
        varying vec2 vT;
        varying vec2 vB;
        uniform sampler2D uVelocity;
        uniform sampler2D uCurl;
        uniform float curl;
        uniform float dt;
        void main () {
          float L = texture2D(uCurl, vL).x;
          float R = texture2D(uCurl, vR).x;
          float T = texture2D(uCurl, vT).x;
          float B = texture2D(uCurl, vB).x;
          float C = texture2D(uCurl, vUv).x;
          vec2 force = 0.5 * vec2(abs(T) - abs(B), abs(L) - abs(R));
          force /= length(force) + 0.0001;
          force *= curl * C;
          force.y *= -1.0;
          vec2 vel = texture2D(uVelocity, vUv).xy + force * dt;
          gl_FragColor = vec4(clamp(vel, -1000.0, 1000.0), 0.0, 1.0);
        }
      `;

      const pressureFS = `
        precision mediump float;
        varying vec2 vUv;
        varying vec2 vL;
        varying vec2 vR;
        varying vec2 vT;
        varying vec2 vB;
        uniform sampler2D uPressure;
        uniform sampler2D uDivergence;
        void main () {
          float L = texture2D(uPressure, vL).x;
          float R = texture2D(uPressure, vR).x;
          float T = texture2D(uPressure, vT).x;
          float B = texture2D(uPressure, vB).x;
          float div = texture2D(uDivergence, vUv).x;
          float p = (L + R + B + T - div) * 0.25;
          gl_FragColor = vec4(p, 0.0, 0.0, 1.0);
        }
      `;

      const gradSubFS = `
        precision mediump float;
        varying vec2 vUv;
        varying vec2 vL;
        varying vec2 vR;
        varying vec2 vT;
        varying vec2 vB;
        uniform sampler2D uPressure;
        uniform sampler2D uVelocity;
        void main () {
          float L = texture2D(uPressure, vL).x;
          float R = texture2D(uPressure, vR).x;
          float T = texture2D(uPressure, vT).x;
          float B = texture2D(uPressure, vB).x;
          vec2 vel = texture2D(uVelocity, vUv).xy - vec2(R - L, T - B);
          gl_FragColor = vec4(vel, 0.0, 1.0);
        }
      `;

      // 白底水墨与淡彩烟雾着色器：高浓度偏青墨/晴空蓝，边缘呈轻烟雾晕染
      const displayFS = `
        precision highp float;
        varying vec2 vUv;
        uniform sampler2D uTexture;
        void main () {
          vec3 dye = texture2D(uTexture, vUv).rgb;
          float density = max(dye.r, max(dye.g, dye.b));
          float alpha = clamp(density * 0.62, 0.0, 0.56);
          if (alpha < 0.004) discard;
          vec3 tint = dye / (density + 0.0001);
          // 将浅白背景上的彩墨色调压稳，呈现宣纸水墨 + 烟雾质感
          vec3 inkColor = mix(vec3(0.14, 0.24, 0.38), tint, 0.72);
          gl_FragColor = vec4(inkColor * alpha, alpha);
        }
      `;

      const splatProg = createProgram(baseVS, splatFS);
      const advProg = createProgram(baseVS, advectionFS);
      const divProg = createProgram(baseVS, divergenceFS);
      const curlProg = createProgram(baseVS, curlFS);
      const vortProg = createProgram(baseVS, vorticityFS);
      const pressProg = createProgram(baseVS, pressureFS);
      const gradProg = createProgram(baseVS, gradSubFS);
      const dispProg = createProgram(baseVS, displayFS);
      if (!splatProg || !advProg || !divProg || !curlProg || !vortProg || !pressProg || !gradProg || !dispProg) {
        return false;
      }

      const vbo = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, -1, 1, 1, 1, 1, -1]), gl.STATIC_DRAW);
      const ebo = gl.createBuffer();
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ebo);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array([0, 1, 2, 0, 2, 3]), gl.STATIC_DRAW);
      gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      gl.enableVertexAttribArray(0);

      const createFBO = (w, h, fmt, filter) => {
        gl.activeTexture(gl.TEXTURE0);
        const tex = gl.createTexture();
        gl.bindTexture(gl.TEXTURE_2D, tex);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        gl.texImage2D(gl.TEXTURE_2D, 0, fmt.internalFormat, w, h, 0, fmt.format, halfFloatTexType, null);
        const fbo = gl.createFramebuffer();
        gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
        gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
        gl.viewport(0, 0, w, h);
        gl.clear(gl.COLOR_BUFFER_BIT);
        return {
          texture: tex,
          fbo,
          width: w,
          height: h,
          texelSizeX: 1 / w,
          texelSizeY: 1 / h,
          attach(id) {
            gl.activeTexture(gl.TEXTURE0 + id);
            gl.bindTexture(gl.TEXTURE_2D, tex);
            return id;
          }
        };
      };

      const createDoubleFBO = (w, h, fmt, filter) => {
        let a = createFBO(w, h, fmt, filter);
        let b = createFBO(w, h, fmt, filter);
        return {
          width: w,
          height: h,
          texelSizeX: a.texelSizeX,
          texelSizeY: a.texelSizeY,
          get read() { return a; },
          get write() { return b; },
          swap() { const t = a; a = b; b = t; }
        };
      };

      const blit = (target) => {
        if (target) {
          gl.viewport(0, 0, target.width, target.height);
          gl.bindFramebuffer(gl.FRAMEBUFFER, target.fbo);
        } else {
          gl.viewport(0, 0, gl.drawingBufferWidth, gl.drawingBufferHeight);
          gl.bindFramebuffer(gl.FRAMEBUFFER, null);
        }
        gl.drawElements(gl.TRIANGLES, 6, gl.UNSIGNED_SHORT, 0);
      };

      const texFilter = supportLinearFiltering ? gl.LINEAR : gl.NEAREST;
      const SIM_RES = 128;
      const DYE_RES = 512;

      const getRes = (base) => {
        const aspect = window.innerWidth / Math.max(1, window.innerHeight);
        return aspect >= 1
          ? { w: Math.round(base * aspect), h: base }
          : { w: base, h: Math.round(base / aspect) };
      };

      let velocity, dye, divergence, curlFBO, pressure;
      const initBuffers = () => {
        const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
        canvas.width = Math.floor(window.innerWidth * dpr);
        canvas.height = Math.floor(window.innerHeight * dpr);
        const sim = getRes(SIM_RES);
        const dyeR = getRes(DYE_RES);
        velocity = createDoubleFBO(sim.w, sim.h, formatRG, texFilter);
        dye = createDoubleFBO(dyeR.w, dyeR.h, formatRGBA, texFilter);
        divergence = createFBO(sim.w, sim.h, formatR, gl.NEAREST);
        curlFBO = createFBO(sim.w, sim.h, formatR, gl.NEAREST);
        pressure = createDoubleFBO(sim.w, sim.h, formatR, gl.NEAREST);
      };
      initBuffers();

      window.addEventListener('resize', initBuffers, { passive: true });

      // 青墨、晴空蓝、烟青、淡紫墨色板，随时间平滑轮转
      const inkColors = [
        [0.08, 0.44, 0.88],
        [0.06, 0.64, 0.68],
        [0.36, 0.32, 0.78],
        [0.14, 0.30, 0.56]
      ];
      let colorPhase = 0;

      const sampleInk = (phase) => {
        const n = inkColors.length;
        const p = ((phase % n) + n) % n;
        const i = Math.floor(p);
        const f = p - i;
        const c0 = inkColors[i];
        const c1 = inkColors[(i + 1) % n];
        return [
          c0[0] + (c1[0] - c0[0]) * f,
          c0[1] + (c1[1] - c0[1]) * f,
          c0[2] + (c1[2] - c0[2]) * f
        ];
      };

      const splat = (x, y, dx, dy, color) => {
        const aspect = canvas.width / Math.max(1, canvas.height);
        gl.useProgram(splatProg.program);
        gl.uniform1i(splatProg.uniforms.uTarget, velocity.read.attach(0));
        gl.uniform1f(splatProg.uniforms.aspectRatio, aspect);
        gl.uniform2f(splatProg.uniforms.point, x, y);
        gl.uniform3f(splatProg.uniforms.color, dx, dy, 0.0);
        gl.uniform1f(splatProg.uniforms.radius, 0.0016);
        blit(velocity.write);
        velocity.swap();

        gl.uniform1i(splatProg.uniforms.uTarget, dye.read.attach(0));
        gl.uniform3f(splatProg.uniforms.color, color[0], color[1], color[2]);
        gl.uniform1f(splatProg.uniforms.radius, 0.0022);
        blit(dye.write);
        dye.swap();
      };

      let lastX = 0;
      let lastY = 0;
      let hasPrev = false;
      let lastMoveAt = 0;
      let lastFrameAt = performance.now();
      let rafId = null;

      const step = (now) => {
        const dt = Math.min(0.025, Math.max(0.004, (now - lastFrameAt) / 1000));
        lastFrameAt = now;

        gl.disable(gl.BLEND);

        // 1) Curl（旋度）
        gl.useProgram(curlProg.program);
        gl.uniform2f(curlProg.uniforms.texelSize, velocity.texelSizeX, velocity.texelSizeY);
        gl.uniform1i(curlProg.uniforms.uVelocity, velocity.read.attach(0));
        blit(curlFBO);

        // 2) Vorticity（涡旋卷曲烟雾感）
        gl.useProgram(vortProg.program);
        gl.uniform2f(vortProg.uniforms.texelSize, velocity.texelSizeX, velocity.texelSizeY);
        gl.uniform1i(vortProg.uniforms.uVelocity, velocity.read.attach(0));
        gl.uniform1i(vortProg.uniforms.uCurl, curlFBO.attach(1));
        gl.uniform1f(vortProg.uniforms.curl, 28.0);
        gl.uniform1f(vortProg.uniforms.dt, dt);
        blit(velocity.write);
        velocity.swap();

        // 3) Divergence
        gl.useProgram(divProg.program);
        gl.uniform2f(divProg.uniforms.texelSize, velocity.texelSizeX, velocity.texelSizeY);
        gl.uniform1i(divProg.uniforms.uVelocity, velocity.read.attach(0));
        blit(divergence);

        // 4) Pressure Jacobi 迭代
        gl.useProgram(pressProg.program);
        gl.uniform2f(pressProg.uniforms.texelSize, velocity.texelSizeX, velocity.texelSizeY);
        gl.uniform1i(pressProg.uniforms.uDivergence, divergence.attach(0));
        for (let i = 0; i < 14; i++) {
          gl.uniform1i(pressProg.uniforms.uPressure, pressure.read.attach(1));
          blit(pressure.write);
          pressure.swap();
        }

        // 5) Gradient Subtract（不可压缩流）
        gl.useProgram(gradProg.program);
        gl.uniform2f(gradProg.uniforms.texelSize, velocity.texelSizeX, velocity.texelSizeY);
        gl.uniform1i(gradProg.uniforms.uPressure, pressure.read.attach(0));
        gl.uniform1i(gradProg.uniforms.uVelocity, velocity.read.attach(1));
        blit(velocity.write);
        velocity.swap();

        // 6) Advect Velocity
        gl.useProgram(advProg.program);
        gl.uniform2f(advProg.uniforms.texelSize, velocity.texelSizeX, velocity.texelSizeY);
        gl.uniform1i(advProg.uniforms.uVelocity, velocity.read.attach(0));
        gl.uniform1i(advProg.uniforms.uSource, velocity.read.attach(0));
        gl.uniform1f(advProg.uniforms.dt, dt);
        gl.uniform1f(advProg.uniforms.dissipation, 1.25);
        blit(velocity.write);
        velocity.swap();

        // 7) Advect Dye（水墨烟雾流动与柔和淡化）
        gl.uniform2f(advProg.uniforms.texelSize, dye.texelSizeX, dye.texelSizeY);
        gl.uniform1i(advProg.uniforms.uVelocity, velocity.read.attach(0));
        gl.uniform1i(advProg.uniforms.uSource, dye.read.attach(1));
        gl.uniform1f(advProg.uniforms.dissipation, 1.55);
        blit(dye.write);
        dye.swap();

        // 8) Display 透明叠加到瓷白背景
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
        gl.viewport(0, 0, gl.drawingBufferWidth, gl.drawingBufferHeight);
        gl.bindFramebuffer(gl.FRAMEBUFFER, null);
        gl.clearColor(0, 0, 0, 0);
        gl.clear(gl.COLOR_BUFFER_BIT);
        gl.useProgram(dispProg.program);
        gl.uniform1i(dispProg.uniforms.uTexture, dye.read.attach(0));
        gl.drawElements(gl.TRIANGLES, 6, gl.UNSIGNED_SHORT, 0);

        if (now - lastMoveAt < 3400) {
          rafId = requestAnimationFrame(step);
        } else {
          gl.clearColor(0, 0, 0, 0);
          gl.clear(gl.COLOR_BUFFER_BIT);
          rafId = null;
        }
      };

      const wake = () => {
        lastMoveAt = performance.now();
        if (!rafId) {
          lastFrameAt = performance.now();
          rafId = requestAnimationFrame(step);
        }
      };

      window.addEventListener('pointermove', (e) => {
        if (e.pointerType && e.pointerType !== 'mouse' && e.pointerType !== 'pen') return;
        const nx = e.clientX / Math.max(1, window.innerWidth);
        const ny = 1 - e.clientY / Math.max(1, window.innerHeight);
        if (!hasPrev) {
          lastX = nx;
          lastY = ny;
          hasPrev = true;
          return;
        }
        const dx = (nx - lastX) * 5200;
        const dy = (ny - lastY) * 5200;
        lastX = nx;
        lastY = ny;
        if (Math.hypot(dx, dy) < 1.2) return;

        colorPhase += 0.018;
        const ink = sampleInk(colorPhase);
        splat(nx, ny, Math.max(-420, Math.min(420, dx)), Math.max(-420, Math.min(420, dy)), ink);
        wake();
      }, { passive: true });

      document.addEventListener('mouseleave', () => {
        hasPrev = false;
      });

      return true;
    };

    initWebGLFluidInk(trailCanvas);
  }
})();