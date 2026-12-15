"""第 16 步：在 UNSW 真实文档上做端到端评测（检索层结论：固定长度切块 + 标题前缀）。
45 道文档题 + 10 道统计题，记录四个指标，并把每道题的细节存进 agent_real.jsonl 方便错误分析：
  路由准确率  该查文档的去查文档，该查数据库的去查数据库
  来源命中    给大模型的 5 块资料里，有没有包含标准答案原文
  答案正确    大模型的回答和标准答案说的是不是同一件事（小模型当裁判）
  忠实度      回答里的每个事实能不能在资料里找到（小模型当裁判）"""
import json, os, re, importlib
os.environ.setdefault("GG_CHUNKS", "real_chunks_fixed_ctx.jsonl")
os.environ.setdefault("GG_VECS", "real_vecs_fixed_ctx.npy")
agent = importlib.import_module("08_rag_agent")

norm = lambda s: re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", s.lower())).strip()
qa = [json.loads(l) for l in open("qa_real.jsonl", encoding="utf-8")]
sql_q = ["How many governance groups are there?", "Which person sits on the most groups?",
         "How many committees report to the Academic Board?", "What are the total meeting hours in 2026?",
         "List the groups that meet monthly.", "Which faculty has the most staff?", "How many groups are inactive?",
         "Who chairs more than one group?", "Which group has the highest estimated annual governance hours?",
         "How many groups have a chair recorded?"]

def correct(q, ref, ans):
    v = agent.chat([{"role": "system", "content": "Does the ANSWER give the same fact as the REFERENCE for this question? Extra correct detail is fine. Reply YES or NO."},
                    {"role": "user", "content": f"Question: {q}\nREFERENCE: {ref}\nANSWER: {ans}"}], model=agent.FAST)
    return v.upper().startswith("YES")

out = []
for n, x in enumerate(qa, 1):
    o = agent.ask(x["q"], []); o.update(gold=x["answer"], type=x["type"], expect="docs")
    if "sources" in o:
        ctx = [agent.chunks[[c["id"] for c in agent.chunks].index(i)]["text"] for i in o["sources"]]
        o["hit"] = any(norm(x["answer"]) in norm(t) for t in ctx)
        o["correct"] = correct(x["q"], x["answer"], o["answer"])
    out.append(o); print(f"{n}/{len(qa)} {o['route']:9} {'ok' if o.get('correct') else '--'}  {x['q'][:60]}", flush=True)
for q in sql_q:
    out.append({"q": q, "route": agent.route(q), "expect": "sql"})
open("agent_real.jsonl", "w", encoding="utf-8").write("\n".join(json.dumps(o, ensure_ascii=False) for o in out))

D = [o for o in out if o["expect"] == "docs"]; N = len(D)
r_ok = sum(o["route"].endswith(o["expect"]) for o in out)
print(f"\nrouting accuracy  {r_ok}/{len(out)}")
print(f"source hit        {sum(o.get('hit', False) for o in D)}/{N}")
print(f"answer correct    {sum(o.get('correct', False) for o in D)}/{N}")
print(f"faithful          {sum(o.get('faithful', False) for o in D)}/{N}")
print("\n== 路由错的 ==")
for o in out:
    if not o["route"].endswith(o["expect"]): print(f"- 应走 {o['expect']}，实际 {o['route']}：{o['q']}")
print("\n== 答错或不忠实的 ==")
for o in D:
    if "sources" in o and not (o["correct"] and o["faithful"]):
        print(f"- {o['q']}\n  标准：{o['gold']}\n  回答：{o['answer'][:200]}\n  命中={o['hit']} 正确={o['correct']} 忠实={o['faithful']}  裁判：{o['judge'][:150]}")
