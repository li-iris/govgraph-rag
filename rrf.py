"""RRF（Reciprocal Rank Fusion，倒数排名融合）：
两路检索的分数量纲不同（BM25 可能是 12.3，余弦是 0.83），不能直接相加；
RRF 只看「排第几」：score(d) = Σ 1/(k + rank_i(d))，k 一般取 60。
在两路里都排得靠前的块，总分最高。"""
def rrf(rank_lists, k=60, top=5):
    score = {}
    for ranks in rank_lists:
        for r, doc in enumerate(ranks, start=1):
            score[doc] = score.get(doc, 0) + 1 / (k + r)
    return sorted(score, key=lambda d: -score[d])[:top]
