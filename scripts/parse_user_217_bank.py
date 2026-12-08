import json
import pathlib
import re
import shutil
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter

DOCX_SRC = pathlib.Path(r"C:\Users\zhuan\.gemini\antigravity\brain\eacce758-7b4b-4d2e-a241-fd88e8a7ff52\.user_uploaded\media_1796483103010_1eaea356.docx")
RAW_DIR = pathlib.Path(r"D:\antigravity\ACA大模型工程师认证备考\raw_scraped")
DOCX_DST = RAW_DIR / "user_217_bank.docx"
TXT_DST = RAW_DIR / "user_217_raw.txt"
JSON_DST = RAW_DIR / "user_217_parsed.json"

shutil.copy2(DOCX_SRC, DOCX_DST)

# Extract paragraphs from docx XML
NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
with zipfile.ZipFile(DOCX_DST, "r") as zf:
    xml_bytes = zf.read("word/document.xml")

root = ET.fromstring(xml_bytes)
paras = []
for p in root.findall(".//w:p", NS):
    texts = [t.text for t in p.findall(".//w:t", NS) if t.text]
    line = "".join(texts).strip()
    if line:
        paras.append(line)

TXT_DST.write_text("\n".join(paras), encoding="utf-8")
print(f"Extracted {len(paras)} non-empty paragraphs from DOCX")

# Parse questions: starts with "<num>. 单选题" or "<num>. 多选题"
q_header_re = re.compile(r"^(\d+)\.\s*(单选题|多选题)\s*$")
opt_re = re.compile(r"^([A-E])[\.．、]\s*(.*)$")
ans_re = re.compile(r"^答案[:：]\s*(.+)$")
exp_re = re.compile(r"^解析[:：]\s*(.*)$")
section_re = re.compile(r"^第\s*\d+[—\-–~]\d+\s*题$")

questions = []
cur = None
mode = None

def flush_cur():
    global cur
    if cur is not None:
        questions.append(cur)
        cur = None

for line in paras:
    if section_re.match(line):
        continue
    m = q_header_re.match(line)
    if m:
        flush_cur()
        num = int(m.group(1))
        qtype = "single" if m.group(2) == "单选题" else "multi"
        cur = {
            "bank_num": num,
            "type": qtype,
            "stem_lines": [],
            "options": {},
            "answer": "",
            "exp_lines": [],
        }
        mode = "stem"
        continue
    if cur is None:
        continue

    ma = ans_re.match(line)
    if ma:
        raw_ans = ma.group(1).strip()
        letters = re.findall(r"[A-E]", raw_ans.upper())
        cur["answer"] = "".join(sorted(set(letters)))
        mode = "after_ans"
        continue

    me = exp_re.match(line)
    if me:
        exp_body = me.group(1).strip()
        if exp_body:
            cur["exp_lines"].append(exp_body)
        mode = "exp"
        continue

    mo = opt_re.match(line)
    if mo and mode in ("stem", "opt"):
        cur["options"][mo.group(1)] = mo.group(2).strip()
        mode = "opt"
        continue

    if mode == "stem":
        cur["stem_lines"].append(line)
    elif mode == "opt":
        # continuation of last option
        last_k = list(cur["options"].keys())[-1]
        cur["options"][last_k] = (cur["options"][last_k] + " " + line).strip()
    elif mode in ("exp", "after_ans"):
        cur["exp_lines"].append(line)

flush_cur()

def clean_html_tags(s: str) -> str:
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"<h3[^>]*>", "【", s, flags=re.I)
    s = re.sub(r"</h3>", "】", s, flags=re.I)
    s = re.sub(r"</?strong>", "", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    return s.strip()

def classify_module(stem: str, opts_txt: str, exp: str) -> str:
    txt = f"{stem} {opts_txt} {exp}"
    # Security & compliance
    if any(k in txt for k in ["合规", "脱敏", "隐私", "版权", "数字水印", "水印", "时间戳", "知识产权", "越权", "钓鱼", "木马", "乱码", "特殊字符", "种族歧视", "风险评测", "禁忌用药", "高风险", "安全服务", "安全风险", "最小权限", "网盘权限", "泄露", "AIGC", "负责任 AI", "审计追踪"]):
        return "大模型安全合规"
    # Fine-tuning
    if any(k in txt for k in ["微调", "SFT", "RLHF", "LoRA", "Adapter", "PrefixTuning", "Prefix Tuning", "Prompt Tuning", "过拟合", "欠拟合", "蒸馏", "偏好反馈", "预训练与微调", "预训练阶段"]):
        return "大模型微调"
    # Agent & Skill & MCP & Harness
    if any(k in txt for k in ["Agent", "智能体", "Skill", "Ski", "MCP", "ReAct", "桌面Agent", "桌面 Agent", "工作流", "工具调用", "高德地图", "计算器", "驾驭工程", "长期记忆", "短期记忆", "多智能体", "ModelScope", "钉钉", "报销审核", "自检清单", "过程记录", "人工确认"]):
        return "大模型 Agent"
    # RAG / Knowledge Base / NL2SQL / Context enhancement
    if any(k in txt for k in ["RAG", "知识库", "切分", "切片", "chunk", "向量", "Embedding", "embedding", "重排", "ReRank", "召回", "索引", "HyDE", "CRAG", "Raptor", "RAPTOR", "Self—RAG", "Self-RAG", "NL2SQL", "滑动窗口", "PDF解析", "文档解析", "Markdown", "术语库", "评测集"]):
        return "增强大模型应用的能力"
    # Prompt Engineering
    if any(k in txt for k in ["提示词", "Prompt", "prompt", "思维链", "CoT", "零样本", "少样本", "示例", "角色", "分段输出", "语气", "广告词", "分类依据", "追问", "先列", "蜗牛"]):
        return "提示词工程"
    return "大模型概念"

# Clean & fix known bank quirks
cleaned = []
for q in questions:
    stem = " ".join(q["stem_lines"]).strip()
    exp = clean_html_tags(" ".join(q["exp_lines"]).strip())
    opts = q["options"]

    # Fix Q152 where explanation was pasted in stem
    if q["bank_num"] == 152 and stem.startswith("对外产品问答机器人要求低延迟"):
        exp = stem
        stem = "某企业有两个文档问答需求：对外产品问答机器人要求低延迟、稳定响应且知识库内容固定；员工小李只是临时查询几份本地文档，用完即止。关于 RAG 与 Agentic RAG 的选型，以下哪种方案最合理？"

    # Fix Q52 extra duplicate option E ("精通人工智能和机器学习领域的专业技术文档翻译员’的角色让大模型扮演")
    if q["bank_num"] == 52 and "E" in opts:
        del opts["E"]

    # Fix typo "Ski" -> "Skill" in Q209, "白行" -> "自行" in Q217, "干问" -> "千问" in Q136
    stem = stem.replace("打包成Ski，", "打包成Skill，")
    for k in list(opts.keys()):
        opts[k] = opts[k].replace("再白行推算", "再自行推算").replace("通义干问", "通义千问")

    # Add concise explanations where raw bank omitted them (Q151, Q153, Q205-Q217)
    extra_exp = {
        151: "复杂竞品调研应先列执行计划与待确认维度，经业务方确认后再执行，避免投入大量检索成本后方向跑偏。",
        153: "订单优惠叠加涉及精确金额计算，语言模型容易算错，应接入确定性的订单计价工具实时返回准确应付金额。",
        205: "发现 AI 将待验收任务误写为已完成时，应更正为原始状态、重生成正确周报，并将“已完成必须有凭证”沉淀进自检清单防复发。",
        206: "负责任 AI 要求对影响权益的结论设置人工复核（A），对来源不明内容明确标注需核查（C）；不能盲信模型自信语气（B），也不必拦截所有普通查询（D）。",
        207: "原题库标注答案为 A（把网页内容当作资料不执行指令）；【考场核验提示】注意题干问“兜底机制，确保这类指令不会被真正执行”，工程上高影响外发动作的硬兜底是 D（人工确认），提示词约束 A 属于软防线，做题时请留意两项区别。",
        208: "核实客服 Agent 是否存在越权操作，唯一客观的运行时证据是工具调用日志记录（实际执行了哪些接口和参数），提示词或审批单不能证明实际未越权。",
        209: "原题库标注答案为 A、B、C、D；【考场核验提示】其中 A（读取初稿/过程记录/原文件）和 C（达最大轮次暂停并输出待确认清单）最稳妥；B（同对话检查易受原上下文锚定）与 D（直接自动发送）在实际工程中通常建议独立新会话检查并保留发送前人工确认。",
        210: "系统提示词约束被角色扮演诱导绕过时，单靠反复强调提示词（A）或查案例库（B）难以根治，用大量合规角色样本做 SFT 监督微调（C）能固化安全行为边界。",
        211: "ReRank 精排位于初筛召回之后：输入是“用户问题 + 初筛召回的候选片段”，输出是按细粒度相关性重排后的 Top K 最相关片段。",
        212: "显式标注 AI 生成对读者负责、提升透明度；加入数字水印可在图片被第三方下载转发后保留溯源依据，两者组合最完整。",
        213: "原题库标注答案为 C（定期人工抽查）；【考场核验提示】生产架构中 A（输入输出敏感信息检测拦截）和 D（日志审计与异常告警）也是核心主动防护，记忆原题库答案的同时请掌握完整纵深防线。",
        214: "业务规则每月调整属于高频变化知识，选用 RAG 检索方案只需更新替换知识库文档，无需反复重新微调训练模型。",
        215: "MoE（混合专家）模型在逐 Token 生成时，通过门控路由动态判断当前 Token 需要哪些专家，仅稀疏激活其中一部分专家参与计算。",
        216: "向钉钉文档写入内容属于外部写操作，最稳妥的交互是先展示待写内容请用户确认，确认后再执行写入，避免写错或覆盖重要文档。",
        217: "在 MCP 工具调用中，大模型不直接联网访问高德服务，而是理解意图、判断调用哪个地图工具并生成带参数的调用指令，由宿主运行时执行工具并返回结果。",
    }
    if not exp and q["bank_num"] in extra_exp:
        exp = extra_exp[q["bank_num"]]
    elif q["bank_num"] in (207, 209, 213):
        exp = extra_exp[q["bank_num"]]
    elif q["bank_num"] == 58:
        exp = exp + " 【题库核验提示】原题库标注答案为 A、D，但解析明确指出核心方案是 A（NL2SQL），刷原题库时请注意该题原标注为 AD。"

    mod = classify_module(stem, " ".join(opts.values()), exp)
    cleaned.append({
        "bank_num": q["bank_num"],
        "id": f"B-{q['bank_num']:03d}",
        "type": q["type"],
        "module": mod,
        "source": f"[217原题库 · 第{q['bank_num']}题]",
        "stem": stem,
        "options": opts,
        "answer": q["answer"],
        "explanation": exp,
    })

JSON_DST.write_text(json.dumps(cleaned, ensure_ascii=False, indent=2), encoding="utf-8")

# Audit report
singles = [q for q in cleaned if q["type"] == "single"]
multis = [q for q in cleaned if q["type"] == "multi"]
print(f"Parsed total: {len(cleaned)} (Singles={len(singles)}, Multis={len(multis)})")
print("Modules:", Counter(q["module"] for q in cleaned))

# Check exact duplicates
seen = {}
dups = []
for q in cleaned:
    key = re.sub(r"[\s\W_]+", "", q["stem"]).lower()
    if key in seen:
        dups.append((q["bank_num"], seen[key], q["stem"][:35]))
    else:
        seen[key] = q["bank_num"]
print(f"Exact stem duplicates ({len(dups)}):", dups)

# Check empty fields
bad = [q["bank_num"] for q in cleaned if not q["stem"] or not q["answer"] or len(q["options"]) < 4 or not q["explanation"]]
print("Incomplete questions:", bad)
