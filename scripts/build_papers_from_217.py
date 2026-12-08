import json
import pathlib
import random
import re
from collections import Counter, defaultdict

RAW_DIR = pathlib.Path(r"D:\antigravity\ACA大模型工程师认证备考\raw_scraped")

bank_217 = json.loads((RAW_DIR / "user_217_parsed.json").read_text(encoding="utf-8"))
old_p1 = json.loads((RAW_DIR / "paper1_questions.json").read_text(encoding="utf-8"))
official_20 = [q for q in old_p1 if "官网真实模拟原题" in q["source"]]
assert len(official_20) == 20, f"Expected 20 official mock questions, got {len(official_20)}"

def norm_stem(s: str) -> str:
    return re.sub(r"[\s\W_]+", "", s).lower()

# Deduplicate exact stems: keep official_20 first, then bank_217 in original order
seen = {}
pool_official = []
for q in official_20:
    k = norm_stem(q["stem"])
    seen[k] = q["id"]
    pool_official.append(q)

pool_bank = []
skipped_dups = []
for q in bank_217:
    k = norm_stem(q["stem"])
    if k in seen:
        skipped_dups.append((q["bank_num"], seen[k]))
        continue
    seen[k] = q["id"]
    pool_bank.append(q)

print(f"Official 20 kept: {len(pool_official)}")
print(f"Bank 217 unique kept: {len(pool_bank)} (skipped exact dups: {skipped_dups})")

all_unique = pool_official + pool_bank
singles_bank = [q for q in pool_bank if q["type"] == "single"]
multis_bank = [q for q in pool_bank if q["type"] == "multi"]
singles_off = [q for q in pool_official if q["type"] == "single"]
multis_off = [q for q in pool_official if q["type"] == "multi"]
print(f"Total unique: {len(all_unique)} | Singles: {len(singles_off)+len(singles_bank)} | Multis: {len(multis_off)+len(multis_bank)}")

# Helper to pick balanced questions across 6 modules from a pool
MODULES = [
    "大模型概念",
    "提示词工程",
    "增强大模型应用的能力",
    "大模型微调",
    "大模型 Agent",
    "大模型安全合规",
]

rng = random.Random(20261205)

def pick_balanced(pool: list, count: int, preferred_modules: dict[str, int] | None = None) -> tuple[list, list]:
    """Pop `count` items from `pool` (returns picked, remaining) trying to match preferred_modules."""
    by_mod = defaultdict(list)
    for q in pool:
        by_mod[q["module"]].append(q)
    for m in by_mod:
        rng.shuffle(by_mod[m])

    picked = []
    if preferred_modules:
        for m, need in preferred_modules.items():
            for _ in range(need):
                if by_mod[m] and len(picked) < count:
                    picked.append(by_mod[m].pop())

    # Round-robin fill remaining from largest module buckets first
    while len(picked) < count:
        avail_mods = [m for m in MODULES if by_mod[m]]
        if not avail_mods:
            break
        avail_mods.sort(key=lambda m: len(by_mod[m]), reverse=True)
        for m in avail_mods:
            if len(picked) >= count:
                break
            if by_mod[m]:
                picked.append(by_mod[m].pop())

    remaining = []
    for m in MODULES:
        remaining.extend(by_mod[m])
    return picked, remaining

# Paper 1: All 20 official mock questions (14S + 6M) + 21S + 9M from 217 bank = 50 (35S + 15M)
# Target rough module balance per 50-question paper: 7-10 per module
p1_s_pick, rem_s = pick_balanced(singles_bank, 35 - len(singles_off))
p1_m_pick, rem_m = pick_balanced(multis_bank, 15 - len(multis_off))
paper1 = singles_off + p1_s_pick + multis_off + p1_m_pick

# Paper 2: 35S + 15M from 217 bank
p2_s, rem_s = pick_balanced(rem_s, 35)
p2_m, rem_m = pick_balanced(rem_m, 15)
paper2 = p2_s + p2_m

# Paper 3: 35S + 15M from 217 bank
p3_s, rem_s = pick_balanced(rem_s, 35)
p3_m, rem_m = pick_balanced(rem_m, 15)
paper3 = p3_s + p3_m

# Paper 4: 35S + 15M from 217 bank
p4_s, rem_s = pick_balanced(rem_s, 35)
p4_m, rem_m = pick_balanced(rem_m, 15)
paper4 = p4_s + p4_m

# Paper 5: All remaining unique questions from 217 bank (100% coverage!)
paper5 = rem_s + rem_m

papers = [
    ("paper1", paper1),
    ("paper2", paper2),
    ("paper3", paper3),
    ("paper4", paper4),
    ("paper5", paper5),
]

total_written = 0
for idx, (pkey, qs) in enumerate(papers, 1):
    # Ensure singles first, then multis
    qs_ordered = [q for q in qs if q["type"] == "single"] + [q for q in qs if q["type"] == "multi"]
    out_qs = []
    for q_idx, q in enumerate(qs_ordered, 1):
        out_qs.append({
            "id": f"P{idx}-{q_idx:02d}",
            "type": q["type"],
            "module": q["module"],
            "source": q["source"],
            "stem": q["stem"],
            "options": q["options"],
            "answer": q["answer"],
            "explanation": q["explanation"],
        })
    (RAW_DIR / f"{pkey}_questions.json").write_text(
        json.dumps(out_qs, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    total_written += len(out_qs)
    s_cnt = sum(1 for q in out_qs if q["type"] == "single")
    m_cnt = sum(1 for q in out_qs if q["type"] == "multi")
    print(f"{pkey}: {len(out_qs)} 题 ({s_cnt}单 + {m_cnt}多) | 模块={dict(Counter(q['module'] for q in out_qs))}")

print(f"\nTotal written across 5 papers: {total_written} (expected {len(all_unique)})")
assert total_written == len(all_unique)
print("ALL 5 PAPERS BUILT CLEANLY!")
