"""只测路由（省额度：每题 1 次小模型调用）。评测题和路由提示词里的例题互不重叠。"""
import json, os, importlib
os.environ.setdefault("GG_CHUNKS", "real_chunks_fixed_ctx.jsonl")
os.environ.setdefault("GG_VECS", "real_vecs_fixed_ctx.npy")
agent = importlib.import_module("08_rag_agent")
qa = [json.loads(l)["q"] for l in open("qa_real.jsonl", encoding="utf-8")]
sql_q = ["How many governance groups are there?", "Which person sits on the most groups?",
         "How many committees report to the Academic Board?", "What are the total meeting hours in 2026?",
         "List the groups that meet monthly.", "Which faculty has the most staff?", "How many groups are inactive?",
         "Who chairs more than one group?", "Which group has the highest estimated annual governance hours?",
         "How many groups have a chair recorded?"]
leak = [q for q in qa + sql_q if q.lower() in agent.ROUTE_PROMPT.lower()]
print("评测题出现在提示词里的数量:", len(leak))
bad = [(q, e) for e, qs in (("docs", qa), ("sql", sql_q)) for q in qs if agent.route(q) != e]
print(f"routing accuracy {len(qa)+len(sql_q)-len(bad)}/{len(qa)+len(sql_q)}")
for q, e in bad: print(f"- 应走 {e}：{q}")
