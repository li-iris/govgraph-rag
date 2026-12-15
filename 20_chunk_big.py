"""第 20 步：大语料切块。切法和前面完全一样（复用 13、15 的函数），只是换成 real_docs_big.jsonl。
输出 4 套：big_fixed / big_fixed_ctx / big_structured / big_structured_ctx"""
import json
from pathlib import Path
def load(path, stop):
    src = Path(path).read_text(encoding="utf-8").split(stop)[0].replace('"real_docs.jsonl"', '"real_docs_big.jsonl"')
    ns = {}; exec(src, ns); return ns
c13 = load("13_chunk_real.py", "\nfor name, fn in")
c15 = load("15_chunk_ctx.py", "\nfor name, fn in")
docs, fixed, structured, title = c13["docs"], c13["fixed"], c13["structured"], c15["title"]
for name, fn, ctx in [("big_fixed", fixed, False), ("big_fixed_ctx", fixed, True),
                      ("big_structured", structured, False), ("big_structured_ctx", structured, True)]:
    chunks = []
    for d in docs:
        t = title(d["text"]) if ctx else d["doc"]
        for i, (h, body) in enumerate(fn(d["text"])):
            chunks.append({"id": f"{d['doc']}#{i}", "doc": d["doc"], "text": f"{t} | {h or ''}\n{body}"})
    Path(f"real_chunks_{name}.jsonl").write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in chunks), encoding="utf-8")
    print(f"{name:20} {len(chunks):5} chunks")
