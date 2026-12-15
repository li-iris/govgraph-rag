"""第 3 步：评测集。每题 = 问题 + 正确答案所在的块（gold）。
一半用文档里的原词问（BM25 擅长），一半换说法问（考语义，向量擅长）——这样才看得出混合检索的价值。"""
import json, random
from pathlib import Path

random.seed(42)
chunks = [json.loads(l) for l in open("chunks.jsonl", encoding="utf-8")]
by = {}
for c in chunks: by.setdefault(c["doc"], []).append(c)
def name(doc): return by[doc][0]["text"].split("|")[0].replace("Terms of Reference:", "").split("(")[0].strip()

T = {  # section -> (原词问法, 换说法问法)
 "Chair and secretariat": ("Who chairs the {n}?", "Who leads the {n} and who supports it administratively?"),
 "Membership": ("Who are the members of the {n}?", "Which people sit on the {n}?"),
 "Quorum and meetings": ("What is the quorum of the {n}?", "How many people must attend before the {n} can make a decision?"),
 "Reporting and delegated authority": ("Who does the {n} report to?", "Which body sits above the {n} in the hierarchy?"),
 "Purpose": ("What is the purpose of the {n}?", "What is the {n} responsible for?"),
}
qa = []
tor_docs = sorted(d for d in by if d.startswith("G"))
for d in random.sample(tor_docs, 12):
    for c in by[d]:
        if c["section"] in T:
            plain, para = T[c["section"]]
            qa.append({"q": plain.format(n=name(d)), "gold": c["id"], "type": "plain"})
            qa.append({"q": para.format(n=name(d)), "gold": c["id"], "type": "paraphrase"})
for c in by.get("PATHWAYS", []):
    s = c["section"]
    qa.append({"q": f"What is the approval pathway for a {s.lower()}?", "gold": c["id"], "type": "plain"})
    qa.append({"q": f"If I want to set up a {s.lower()}, which committees need to sign off and in what order?", "gold": c["id"], "type": "paraphrase"})
for c in by.get("EDGE_CASES", []):
    g = c["section"].split(":", 1)[1].strip()
    qa.append({"q": f"Is there any known issue with the {g}?", "gold": c["id"], "type": "plain"})
Path("qa.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in qa), encoding="utf-8")
print(len(qa), "questions:", sum(x["type"] == "plain" for x in qa), "plain /", sum(x["type"] == "paraphrase" for x in qa), "paraphrase")
