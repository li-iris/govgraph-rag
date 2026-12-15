"""手写 BM25（不用 rank_bm25 库，面试要能讲清每一项）。
score(q,d) = Σ_t IDF(t) * tf(t,d)*(k1+1) / (tf(t,d) + k1*(1-b+b*|d|/avgdl))
IDF(t) = ln( (N - df + 0.5)/(df + 0.5) + 1 )
k1 控制词频饱和（出现 10 次不比 3 次重要太多），b 控制长度归一化（长文档天然词多，要扣分）。"""
import math, re
from collections import Counter

STOP = set("a an the of to and or in on for is are was be by at as it its with from this that what who which how many much does do did".split())
def tok(s):
    return [w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP]

class BM25:
    def __init__(self, docs, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.toks = [tok(d) for d in docs]
        self.N = len(docs)
        self.avgdl = sum(map(len, self.toks)) / self.N
        self.tf = [Counter(t) for t in self.toks]
        df = Counter(w for t in self.toks for w in set(t))
        self.idf = {w: math.log((self.N - n + 0.5) / (n + 0.5) + 1) for w, n in df.items()}

    def scores(self, q):
        qs, out = tok(q), []
        for i, tf in enumerate(self.tf):
            dl, s = len(self.toks[i]), 0.0
            for w in qs:
                if w in tf:
                    f = tf[w]
                    s += self.idf[w] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * dl / self.avgdl))
            out.append(s)
        return out

    def top(self, q, k=5):
        sc = self.scores(q)
        return sorted(range(self.N), key=lambda i: -sc[i])[:k]
