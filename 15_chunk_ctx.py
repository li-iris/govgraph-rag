"""上下文块头（contextual chunk header）：
13 号脚本给每块加的前缀是文件名（如 finance-membership-tor），信息太少。
这里改成从文档开头自动提取的「完整标题」，如 "UNSW Finance and Strategy Committee Membership and Terms of Reference"，
让每一小块都知道自己属于哪份文件、哪个委员会。切块方式不变，只换前缀，这样对比才公平。"""
import json, re, importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("c13", "13_chunk_real.py")
src = Path("13_chunk_real.py").read_text(encoding="utf-8").split("for name, fn in")[0]   # 只复用切块函数，不重跑 13 的写文件部分
ns = {}; exec(src, ns)
docs, fixed, structured = ns["docs"], ns["fixed"], ns["structured"]

NOISE = re.compile(r"^(CRICOS|\d+$|Updated|Authorised|Approved|\(|as @|A\. |Name Role|Purpose$|Page)", re.I)
def title(text):
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    keep = []
    for l in lines[:8]:
        if NOISE.match(l):
            if keep: break
            continue
        keep.append(l)
        if len(" ".join(keep)) > 60: break
    return re.sub(r"\s+", " ", " ".join(keep))[:120]

for name, fn in {"fixed_ctx": fixed, "structured_ctx": structured}.items():
    chunks = []
    for d in docs:
        t = title(d["text"])
        for i, (h, body) in enumerate(fn(d["text"])):
            chunks.append({"id": f"{d['doc']}#{i}", "doc": d["doc"], "title": t,
                           "text": f"{t} | {h or ''}\n{body}"})
    Path(f"real_chunks_{name}.jsonl").write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in chunks), encoding="utf-8")
    print(f"{name:15} {len(chunks)} chunks")

for d in docs: print(f"  {d['doc'][:34]:34} -> {title(d['text'])}")
