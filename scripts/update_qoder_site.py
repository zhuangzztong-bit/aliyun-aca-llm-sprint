import json
import os
import pathlib
import subprocess
import time
import uuid

TMP_DIR = pathlib.Path(r"D:\antigravity\tmp")
PROJECT_ROOT = r"D:\antigravity\ACA大模型工程师认证备考\web-site"
PROJECT_ID = "01a23248-4483-7d16-91c2-83d371aed64e"
QODER_EXE = r"D:\Apps\Qoder\Qoder.exe"
QODER_WORKER = r"D:\Apps\Qoder\resources\app.asar.unpacked\node_modules\@qoder-ai\qoder-agent-sdk\dist\_worker\qoder-worker-runtime.obf.mjs"


def run_sites(op: str, payload: dict) -> dict:
    in_file = TMP_DIR / f"qoder_upd_{op}.json"
    in_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    cmd = [QODER_EXE, QODER_WORKER, "sites", op, "--input-file", str(in_file)]
    env = os.environ.copy()
    env["ELECTRON_RUN_AS_NODE"] = "1"
    proc = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    out = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    print(f"\n>>> qodercli sites {op} (rc={proc.returncode})")
    for line in reversed(out.splitlines()):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            parsed = json.loads(line)
            print("RESULT:", json.dumps(parsed, ensure_ascii=False)[:1200])
            return parsed
    raise RuntimeError(f"Unparseable output from {op}: stdout={out[:600]} stderr={err[:600]}")


action_id = str(uuid.uuid4())
print("Updating existing Qoder project with new actionId:", action_id)

prep_payload = {
    "actionId": action_id,
    "projectRoot": PROJECT_ROOT,
    "webDirectory": "dist",
    "projectId": PROJECT_ID,
    "spa": True,
}

# 1. prepare_site with retry on transient unknown/pending
for attempt in range(1, 5):
    resp = run_sites("prepare_site", prep_payload)
    if resp.get("ok") and (resp.get("result") or {}).get("descriptorStatus") == "written":
        break
    time.sleep(4)
    st = (run_sites("get_publish_status", {"actionId": action_id}).get("result")) or {}
    if st.get("canPublish") or st.get("artifactReady"):
        break

# 2. Wait for artifactReady
for _ in range(20):
    st = (run_sites("get_publish_status", {"actionId": action_id}).get("result")) or {}
    if st.get("canPublish") or (st.get("artifactReady") and not st.get("blockers")):
        break
    wait_ms = st.get("retryAfterMs") or 3000
    time.sleep(min(max(wait_ms / 1000.0, 2.0), 6.0))

# 3. publish_site with retry
for attempt in range(1, 5):
    pub = run_sites("publish_site", {"actionId": action_id})
    if pub.get("ok"):
        break
    time.sleep(4)
    st = (run_sites("get_publish_status", {"actionId": action_id}).get("result")) or {}
    if st.get("readiness") == "publication_completed" or st.get("published"):
        break

# 4. Verify publication_completed
for _ in range(25):
    st = (run_sites("get_publish_status", {"actionId": action_id}).get("result")) or {}
    if st.get("readiness") == "publication_completed" or st.get("published") is True:
        break
    wait_ms = st.get("retryAfterMs") or 3000
    time.sleep(min(max(wait_ms / 1000.0, 2.0), 6.0))

site_info = st.get("site") or {}
print("\nUPDATE PUBLISHED! URL:", site_info.get("url"), "access_mode:", site_info.get("access_mode"))
