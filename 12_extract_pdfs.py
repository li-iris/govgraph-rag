"""把 real_pdfs/ 里的 PDF 抽成纯文本 real_docs.jsonl（每份文档一行：文件名 + 全文）。
真实 PDF 的坑：页眉页脚重复、表格被打散、一句话被换行切断——这些都会影响后面的切块和检索。"""
import json, re
from pathlib import Path
from pypdf import PdfReader

out = []
for p in sorted(Path("real_pdfs").glob("*.pdf")):
    try:
        pages = [pg.extract_text() or "" for pg in PdfReader(p).pages]
    except Exception as e:
        print("skip", p.name, e); continue
    text = "\n".join(pages)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    out.append({"doc": p.stem, "pages": len(pages), "text": text})
    print(f"{p.stem:55} pages {len(pages):3}  words {len(text.split()):6}")
Path("real_docs.jsonl").write_text("\n".join(json.dumps(o, ensure_ascii=False) for o in out), encoding="utf-8")
print(len(out), "docs ->", "real_docs.jsonl")
