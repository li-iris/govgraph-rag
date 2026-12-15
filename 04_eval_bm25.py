"""第 4 步：评测检索。Recall@5 = 正确的块出现在前 5 名的题目比例；MRR = 正确块排名倒数的平均（排第 1 得 1，第 2 得 0.5…）。"""
import json
from bm25 import BM25

chunks = [json.loads(l) for l in open("chunks.jsonl", encoding="utf-8")]
qa = [json.loads(l) for l in open("qa.jsonl", encoding="utf-8")]
ids = [c["id"] for c in chunks]
bm = BM25([c["text"] for c in chunks])

def evaluate(retrieve, label):
    res = {"plain": [], "paraphrase": []}
    misses = []
    for x in qa:
        top = [ids[i] for i in retrieve(x["q"])]
        rank = top.index(x["gold"]) + 1 if x["gold"] in top else 0
        res[x["type"]].append(rank)
        if not rank: misses.append((x["q"], x["gold"], top[:3]))
    allr = res["plain"] + res["paraphrase"]
    r5 = lambda rs: sum(1 for r in rs if r) / len(rs)
    mrr = sum(1 / r for r in allr if r) / len(allr)
    print(f"{label}: Recall@5 {r5(allr):.0%} (plain {r5(res['plain']):.0%}, paraphrase {r5(res['paraphrase']):.0%}), MRR {mrr:.2f}")
    return misses

if __name__ == "__main__":
    miss = evaluate(lambda q: bm.top(q, 5), "BM25")
    print("\nsome misses:")
    for m in miss[:5]: print(" -", m)
