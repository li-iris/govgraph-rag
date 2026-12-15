"""第 5 步：BM25 vs 向量 vs 混合（RRF）对比。每路先各取前 20，再融合取前 5。"""
import json
from bm25 import BM25
from vec import VectorIndex
from rrf import rrf

chunks = [json.loads(l) for l in open("chunks.jsonl", encoding="utf-8")]
import sys
QA = sys.argv[1] if len(sys.argv) > 1 else "qa.jsonl"
qa = [json.loads(l) for l in open(QA, encoding="utf-8")]
ids = [c["id"] for c in chunks]
texts = [c["text"] for c in chunks]
bm, vi = BM25(texts), VectorIndex(texts)

methods = {
    "BM25":   lambda q: bm.top(q, 5),
    "Vector": lambda q: vi.top(q, 5),
    "Hybrid": lambda q: rrf([bm.top(q, 20), vi.top(q, 20)]),
}
rows = {}
for name, f in methods.items():
    types = sorted({x["type"] for x in qa}); hit = {t: [] for t in types}; rr = []
    for x in qa:
        top = [ids[i] for i in f(x["q"])]
        r = top.index(x["gold"]) + 1 if x["gold"] in top else 0
        hit[x["type"]].append(bool(r)); rr.append(1 / r if r else 0)
    allh = [h for t in types for h in hit[t]]
    pct = lambda h: f"{sum(h)/len(h):.0%}"
    rows[name] = [pct(allh)] + [pct(hit[t]) for t in types] + [f"{sum(rr)/len(rr):.2f}"]
print(f"{QA}\n{'method':8} {'Recall@5':>9} " + " ".join(f"{t[:6]:>6}" for t in types) + f" {'MRR':>5}")
for n, v in rows.items():
    print(f"{n:8} {v[0]:>9} " + " ".join(f"{x:>6}" for x in v[1:-1]) + f" {v[-1]:>5}")
