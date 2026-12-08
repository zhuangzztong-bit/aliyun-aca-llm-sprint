# 阿里云 ACA 大模型工程师认证研习站 — Apple Store 风格重制施工契约 (SPEC.md)

## 1. 设计定位与铁律
1. **风格基调（克制精致 Apple Store 风）**：
   - 纯净瓷白与浅灰层级：主画布 `#FBFBFD`，次级表面 `#F5F5F7`，纯白卡片 `#FFFFFF`，分割线 `rgba(0, 0, 0, 0.08)`。
   - 文字层级：深石墨 `#1D1D1F`（主标与正文）、中性灰 `#6E6E73`（副标与说明）、浅灰 `#86868B`（辅助元信息）。
   - 交互色板：Apple Store 经典蓝 `#0071E3`（悬停 `#0077ED`、选中浅底 `#F0F7FF`），语义色翡翠绿 `#248A3D` / `#34C759`、警示红 `#D70015` / `#FF3B30`、存疑琥珀 `#B25000` / `#FF9500`。
   - **严格禁止**：气泡开场、烟花粒子、暗黑霓虹发光、重度渐变、`transition: all`。
2. **动效人格（Apple 弹簧物理与丝滑切页）**：
   - 缓动曲线：`--ease-apple: cubic-bezier(0.22, 1, 0.36, 1)`、`--ease-spring: cubic-bezier(0.32, 0.72, 0, 1)`、`--ease-exit: cubic-bezier(0.4, 0, 1, 1)`。
   - 分段滑块（Segmented Control）：顶部 4 Tab 导航与模考区 3 模式切换均具备真实几何定位的弹性滑块，点击与窗口缩放时平滑滑动。
   - 丝滑切页：视图切换优先调用 `document.startViewTransition()`，并辅以轻盈的 `10px` 纵向位移与淡入过渡（入场 280ms、退场 180ms）。
   - 高频动画仅操作 `transform` 与 `opacity`，完整保留 `@media (prefers-reduced-motion: reduce)` 与 `@media (hover: hover) and (pointer: fine)`。
3. **数据与功能 100% 兼容**：
   - 完整沿用 `./data/content.json` 与 `./downloads/*`，完整兼容原站 `localStorage` 键名与数据结构，用户既有刷题进度、错题本、存疑标记无缝继承。
   - 保留原站全部 DOM ID 与交互逻辑（4 大视图、5 套模考卷、3 种刷题模式、考纲模块筛选、答题卡矩阵、快捷键 `A-D` / `← →` / `Space` / `F` / `⌘K`、11 课时宝典搜索高亮跳转、离线资料下载）。

## 2. 空间布局与核心组件契约
1. **顶部悬浮磨砂导航栏 (`.site-header`)**：
   - `backdrop-filter: saturate(180%) blur(20px)` + `rgba(251, 251, 253, 0.82)`。
   - 左侧品牌标识（Apple 极简圆角徽标 + 标题 + 版本微标）。
   - 中央 Apple Segmented Control 胶囊导航（`#desktopNav` 内含滑动胶囊 `#navThumb` + 4 个 `.nav-pill`）。
   - 右侧 Spotlight 风格检索按钮 `#openCmdBtn`（`⌘K`）与错题本状态胶囊 `#headerWrongBtn`。
2. **TAB 01 冲刺总览 (`#view-guide`)**：
   - 顶部 Apple 产品发布式 Hero 区：居中克制大标题 + 精炼副标 + 双轨 CTA 按钮（主蓝实心 + 次级描边）+ 一行 Spotlight 速查入口。
   - 4 格 Apple Bento 实时指标卡（`#heroMetrics`）：大号 `tabular-nums` 数字 + 底部极细进度条，错题卡可点击直达错题专练。
   - 6 大考纲模块掌握度面板（`#syllabusRows`）：Apple 选配列表风格，每行展示权重徽标、掌握度进度条、直达讲义与专项刷题胶囊。
   - 下方双栏阅读区：左侧悬浮毛玻璃目录（`#guideTocList`），右侧宽裕留白卡片正文（`#guideArticle`）。
3. **TAB 02 通关宝典 (`#view-handbook`)**：
   - 顶部吸顶 Apple 搜索工具栏（圆角搜索框 `#hbSearchInput` + 命中计数与上下跳转 `#hbSearchNav` + 清除按钮）。
   - 左侧 11 课时章节目录（`#hbTocSidebar`），右侧护眼长文卡片（`#handbookArticle`，最大舒适阅读宽、清晰标题层级与代码块/表格样式）及底部章节翻页栏。
4. **TAB 03 全真模考 (`#view-exam`)**：
   - 顶部控制卡（`.exam-top-card`）：横向卷别选择胶囊（`#paperTabs`）+ 带弹簧滑块的 3 模式切换（`.mode-switch` + `#modeThumb`）+ 模块下拉筛选 + 计时器胶囊 `#timerDisplay` + 交卷/重做按钮 + 原地非阻断确认条 `#inlineConfirmBar`（无 `window.confirm` 弹窗）。
   - 主区双栏：
     - 左侧单题工作台（`#questionCard`）：顶部细进度条、题号/题型/模块标签、清晰题干、Apple 选配卡风格选项列表（`#optContainer`，选中态 `2px` Apple 蓝描边 + 浅蓝底色）、丝滑展开解析区（`#expPanel`）、底部操作栏与快捷键提示。
     - 右侧磨砂答题卡矩阵（`#sheetSidebar`）：3 项紧凑统计 + 错题过滤 + 清晰色点图例 + 5 列题号按钮网格。
   - 全卷精析视图（`#fullReviewView`）：开关控制标准答案与精析显示，附答案速查卡与整卷卡片列表。
5. **TAB 04 资料归档 (`#view-downloads`)**：
   - Apple 风格下载卡片网格（`#downloadsList`）+ 简洁细线 11 课时权重对照表（`#syllabusWeightTableBody`）。
6. **Spotlight 全局检索弹窗 (`#cmdDialog`)**：
   - 原生 `<dialog>` 配磨砂玻璃表面与柔和遮罩，顶部大号输入框、热门考点快捷胶囊、分类高亮结果列表，支持键盘与鼠标直达讲义或原题。

## 3. 目录产出
- 预览根目录：`D:\antigravity\ACA大模型工程师认证备考\web-site-apple-preview\`
  - `SPEC.md`
  - `index.html`
  - `styles.css`
  - `app.js`
  - `data/content.json`（从原目录拷贝）
  - `downloads/*`（从原目录拷贝）
