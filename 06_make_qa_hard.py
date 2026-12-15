"""第 6 步：更难的评测集 v2。
v1 的题都带委员会全名，向量检索轻松 100%，说明题太简单、测不出差别（评测集饱和）。
v2 专门出「不给委员会名」的题：按人名找、按编号找、按秘书找——这类精确实体正是 BM25 的强项、向量的弱项。"""
import json, random, re
from pathlib import Path

random.seed(7)
chunks = [json.loads(l) for l in open("chunks.jsonl", encoding="utf-8")]
by = {}
for c in chunks: by.setdefault(c["doc"], []).append(c)
qa = []
for d, cs in sorted(by.items()):
    if not d.startswith("G"): continue
    sec = {c["section"]: c for c in cs}
    chair = sec.get("Chair and secretariat")
    if chair:
        m = re.search(r"chaired by ([A-Z][a-z]+ [A-Z][a-z]+)", chair["text"])
        if m: qa.append({"q": f"Which group is chaired by {m.group(1)}?", "gold": chair["id"], "type": "person"})
        m = re.search(r"provided by ([A-Z][a-z]+ [A-Z][a-z]+)", chair["text"])
        if m: qa.append({"q": f"{m.group(1)} provides secretariat support to which group?", "gold": chair["id"], "type": "person"})
    q = sec.get("Quorum and meetings")
    if q: qa.append({"q": f"What is the quorum for group {d}?", "gold": q["id"], "type": "id"})
    r = sec.get("Reporting and delegated authority")
    if r: qa.append({"q": f"What is the delegated authority level of {d}?", "gold": r["id"], "type": "id"})
random.shuffle(qa)
Path("qa_hard.jsonl").write_text("\n".join(json.dumps(x) for x in qa), encoding="utf-8")
print(len(qa), "hard questions:", {t: sum(x['type'] == t for x in qa) for t in ("person", "id")})
