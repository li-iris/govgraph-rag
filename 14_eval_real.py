"""真实文档评测：判分不再看块 id（切法一变 id 就变），而是看前 5 块里有没有包含标准答案原文。
这样两种切块策略可以用同一套题公平比较。"""
import json, os, re, sys
from bm25 import BM25
from vec import VectorIndex
from rrf import rrf
from fastembed.rerank.cross_encoder import TextCrossEncoder

norm = lambda s: re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", s.lower())).strip()
QA = os.environ.get("QA", "qa_real.jsonl")
qa = [json.loads(l) for l in open(QA, encoding="utf-8")]
ce = TextCrossEncoder(model_name="Xenova/ms-marco-MiniLM-L-6-v2")

for strat in (sys.argv[1:] or ["fixed", "structured"]):
    chunks = [json.loads(l) for l in open(f"real_chunks_{strat}.jsonl", encoding="utf-8")]
    texts = [c["text"] for c in chunks]; nt = [norm(t) for t in texts]
    bm, vi = BM25(texts), VectorIndex(texts, cache=f"real_vecs_{strat}.npy")
    def rr(q):
        cand = rrf([bm.top(q, 20), vi.top(q, 20)], top=20)
        s = list(ce.rerank(q, [texts[i] for i in cand], batch_size=8))
        return [cand[j] for j in sorted(range(len(cand)), key=lambda j: -s[j])][:5]
    methods = {"BM25": lambda q: bm.top(q, 5), "Vector": lambda q: vi.top(q, 5),
               "Hybrid": lambda q: rrf([bm.top(q, 20), vi.top(q, 20)]), "Hybrid+Rerank": rr}
    print(f"\n== chunking: {strat} ({len(chunks)} chunks) ==")
    for name, f in methods.items():
        hits, miss, per = 0, [], []
        for x in qa:
            ans = norm(x["answer"])
            ok = any(ans in nt[i] and chunks[i]["doc"] in x.get("docs", [chunks[i]["doc"]]) for i in f(x["q"]))   # 大语料：答案原文 + 来自正确文档才算命中
            hits += ok; per.append(ok)
            if not ok and name == "Hybrid+Rerank": miss.append(x["q"])
        print(f"{name:14} Recall@5 {hits}/{len(qa)} = {hits/len(qa):.0%}")
        if name in ("Vector", "Hybrid+Rerank") and len({x["type"] for x in qa}) > 1:
            by = {}
            for x, h in zip(qa, per): by.setdefault(x["type"], []).append(h)
            print("      " + "  ".join(f"{t} {sum(v)}/{len(v)}" for t, v in sorted(by.items())))
    for m in miss[:5]: print("   miss:", m)
