"""真实文档切块：两种策略对比。
A 固定长度：每 120 词一块，重叠 30 词（重叠是为了别把一句话切断后两边都不完整）。
B 结构化：先按编号标题/空行分段（如 "5. Meetings"、"5.1"），段太长再按句子拆，段太短就和下一段合并。
每块都带上「文档名 | 所在章节标题」，和合成版一样做上下文增强。"""
import json, re, sys
from pathlib import Path

docs = [json.loads(l) for l in open("real_docs.jsonl", encoding="utf-8")]
HEAD = re.compile(r"^\s*((\d+(\.\d+)*\.?)|([A-Z]\.)|(Schedule|Part|Section)\b)\s+\S")

def fixed(text, size=120, overlap=30):
    w = text.split(); out = []
    for i in range(0, len(w), size - overlap):
        out.append(" ".join(w[i:i + size]))
        if i + size >= len(w): break
    return [(None, c) for c in out]

def structured(text, max_w=180, min_w=40):
    paras, cur, head = [], [], None
    for line in text.splitlines():
        if HEAD.match(line) and cur:
            paras.append((head, " ".join(cur))); cur = []
        if HEAD.match(line): head = line.strip()[:80]
        if line.strip(): cur.append(line.strip())
        elif cur:
            paras.append((head, " ".join(cur))); cur = []
    if cur: paras.append((head, " ".join(cur)))
    out, buf_h, buf = [], None, ""
    for h, p in paras:
        if len(p.split()) > max_w:
            sents = re.split(r"(?<=[.;:])\s+", p); piece = ""
            for s in sents:
                if len((piece + " " + s).split()) > max_w and piece:
                    out.append((h, piece.strip())); piece = ""
                piece += " " + s
            if piece.strip(): out.append((h, piece.strip()))
        elif len((buf + " " + p).split()) < min_w:
            buf_h = buf_h or h; buf += " " + p
        else:
            out.append((buf_h or h, (buf + " " + p).strip())); buf, buf_h = "", None
    if buf.strip(): out.append((buf_h, buf.strip()))
    return out

for name, fn in {"fixed": fixed, "structured": structured}.items():
    chunks = []
    for d in docs:
        for i, (h, t) in enumerate(fn(d["text"])):
            chunks.append({"id": f"{d['doc']}#{i}", "doc": d["doc"], "text": f"{d['doc']} | {h or ''}\n{t}"})
    Path(f"real_chunks_{name}.jsonl").write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in chunks), encoding="utf-8")
    L = [len(c["text"].split()) for c in chunks]
    print(f"{name:10} {len(chunks):4} chunks, words min {min(L)} avg {sum(L)//len(L)} max {max(L)}")
