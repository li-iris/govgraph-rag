"""第 7 步：重排（rerank）。
BM25 和向量都是「双塔」：问题、文档各自算分，互不看对方，快但粗。
重排用交叉编码器（cross-encoder）：把「问题 + 一张卡片」拼在一起送进模型，逐对判断相关度，准但慢。
所以做法是：混合检索先粗召回前 20，再让重排模型把这 20 张精排，取前 5。"""
import json
from bm25 import BM25
from vec import VectorIndex
from rrf import rrf

RERANKER = "Xenova/ms-marco-MiniLM-L-6-v2"
chunks = [json.loads(l) for l in open("chunks.jsonl", encoding="utf-8")]
ids = [c["id"] for c in chunks]
texts = [c["text"] for c in chunks]
bm, vi = BM25(texts), VectorIndex(texts)

from fastembed.rerank.cross_encoder import TextCrossEncoder
ce = TextCrossEncoder(model_name=RERANKER)

def hybrid20(q):
    return rrf([bm.top(q, 20), vi.top(q, 20)], top=20)

def rerank(q, cand, k=5):
    s = list(ce.rerank(q, [texts[i] for i in cand]))
    return [cand[j] for j in sorted(range(len(cand)), key=lambda j: -s[j])][:k]

methods = {
    "BM25":          lambda q: bm.top(q, 5),
    "Vector":        lambda q: vi.top(q, 5),
    "Hybrid":        lambda q: hybrid20(q)[:5],
    "Hybrid+Rerank": lambda q: rerank(q, hybrid20(q)),
}
sets = {"v1(name given)": "qa.jsonl", "v2(name/id lookup)": "qa_hard.jsonl"}
qas = {k: [json.loads(l) for l in open(f, encoding="utf-8")] for k, f in sets.items()}

print(f"{'method':14} " + " ".join(f"{k:>19}" for k in sets) + f" {'combined':>9} {'MRR':>5}")
for name, f in methods.items():
    cells, H, RR = [], [], []
    for k, qa in qas.items():
        h = 0
        for x in qa:
            top = [ids[i] for i in f(x["q"])]
            r = top.index(x["gold"]) + 1 if x["gold"] in top else 0
            h += bool(r); H.append(bool(r)); RR.append(1 / r if r else 0)
        cells.append(f"{h/len(qa):.0%}")
    print(f"{name:14} " + " ".join(f"{c:>19}" for c in cells) + f" {sum(H)/len(H):>9.0%} {sum(RR)/len(RR):>5.2f}")
