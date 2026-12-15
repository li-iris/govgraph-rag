"""第 2 步：切块。按二级标题（##）切，一节一块；每块带上文档标题，避免「Quorum: 50%...」这种块丢了是哪个委员会。"""
import json, re
from pathlib import Path

chunks = []
for f in sorted(Path("docs").glob("*.md")):
    text = f.read_text(encoding="utf-8")
    title = text.splitlines()[0].lstrip("# ").strip()
    for i, part in enumerate(re.split(r"\n(?=## )", text)[1:]):
        head, _, body = part.partition("\n")
        cid = f"{f.stem}#{i}"
        chunks.append({"id": cid, "doc": f.stem, "section": head.lstrip("# ").strip(),
                       "text": f"{title} | {head.lstrip('# ').strip()}\n{body.strip()}"})
Path("chunks.jsonl").write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in chunks), encoding="utf-8")
lens = [len(c["text"].split()) for c in chunks]
print(f"{len(chunks)} chunks, words per chunk: min {min(lens)}, avg {sum(lens)//len(lens)}, max {max(lens)}")
