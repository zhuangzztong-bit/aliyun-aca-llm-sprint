import json
import pathlib
import re

DIST = pathlib.Path(r"D:\antigravity\ACA大模型工程师认证备考\web-site\dist")
required = [
    "index.html",
    "styles.css",
    "app.js",
    "data/content.json",
    "downloads/ACA_Exam_Syllabus_V2.4.pdf",
    "downloads/aliyun-aca-v242-materials.zip",
]
for rel in required:
    p = DIST / rel
    assert p.exists() and p.stat().st_size > 100, f"Missing/empty: {p}"
    print(f"[OK] {rel} ({p.stat().st_size} B)")

css = (DIST / "styles.css").read_text(encoding="utf-8")
assert "transition: all" not in css.lower(), "Forbidden transition: all found"
assert "safe-area-inset-bottom" in css, "Missing iOS safe-area-inset-bottom"
assert "@media (max-width: 899px)" in css, "Missing mobile breakpoint"

html = (DIST / "index.html").read_text(encoding="utf-8")
js = (DIST / "app.js").read_text(encoding="utf-8")
html_ids = set(re.findall(r'\bid="([^"]+)"', html))
js_ids = set(re.findall(r'getElementById\("([^"]+)"\)', js))
missing_ids = sorted(js_ids - html_ids)
assert not missing_ids, f"Missing DOM IDs in index.html referenced by app.js: {missing_ids}"
print(f"[OK] DOM ID cross-check passed ({len(js_ids)} IDs matched)")

data = json.loads((DIST / "data/content.json").read_text(encoding="utf-8"))
assert len(data["papers"]) == 5
total_q = sum(len(p["questions"]) for p in data["papers"])
assert total_q == 235, f"Expected 235 questions, got {total_q}"
assert len(data["guide"]["html"]) > 3000
assert len(data["handbook"]["html"]) > 15000
assert "decision-tree" in data["handbook"]["html"]
assert len(data["handbook"]["toc"]) >= 10
print(f"[OK] content.json verified: {total_q} questions across {len(data['papers'])} papers, toc={len(data['handbook']['toc'])}, downloads={len(data['downloads'])} (self_check)")
