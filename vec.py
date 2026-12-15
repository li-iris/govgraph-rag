"""向量检索：把每块文字变成 384 维向量（bge-small-en-v1.5，本地跑，免费），
问题也变成向量，用余弦相似度找「意思最接近」的块。"""
import json
from pathlib import Path
import numpy as np

MODEL = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "  # bge 官方建议：问题加前缀，文档不加

_model = None
def model():
    global _model
    if _model is None:
        from fastembed import TextEmbedding
        _model = TextEmbedding(MODEL)
    return _model

def embed(texts):
    v = np.array(list(model().embed(texts, batch_size=16)), dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)   # 归一化后，点积 = 余弦相似度

class VectorIndex:
    def __init__(self, texts, cache="chunk_vecs.npy"):
        p = Path(cache)
        if p.exists() and np.load(p).shape[0] == len(texts):
            self.m = np.load(p)
        else:
            self.m = embed(texts); np.save(p, self.m)
    def scores(self, q):
        return self.m @ embed([QUERY_PREFIX + q])[0]
    def top(self, q, k=5):
        return list(np.argsort(-self.scores(q))[:k])
