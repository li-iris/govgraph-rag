"""第 19 步：real_pdfs/ 里全部 PDF → real_docs_big.jsonl。扫描件（抽不出字）自动跳过并报告。"""
import json, re
from pathlib import Path
from pypdf import PdfReader
out, skipped = [], []
for p in sorted(Path("real_pdfs").glob("*.pdf")):
    try:
        text = "\n".join(pg.extract_text() or "" for pg in PdfReader(p).pages)
    except Exception as e:
        skipped.append(f"{p.stem} ({e.__class__.__name__})"); continue
    text = re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", text)).strip()
    if len(text.split()) < 80: skipped.append(f"{p.stem} (only {len(text.split())} words)"); continue
    out.append({"doc": p.stem, "text": text})
Path("real_docs_big.jsonl").write_text("\n".join(json.dumps(o, ensure_ascii=False) for o in out), encoding="utf-8")
W = [len(o["text"].split()) for o in out]
print(f"{len(out)} docs, {sum(W):,} words (min {min(W)}, median {sorted(W)[len(W)//2]}, max {max(W)})")
for s in skipped: print("skip", s)
