"""第 10 步：错误分析。把 09 的每道题细节存下来，看路由错在哪、哪些回答被判「不忠实」、裁判给的理由是什么。"""
import json, random, importlib
agent = importlib.import_module("08_rag_agent")
random.seed(1)
qa = [json.loads(l) for l in open("qa.jsonl", encoding="utf-8")]
docs_q = random.sample(qa, 30)
sql_q = ["How many governance groups are there?", "Which person sits on the most groups?",
         "How many committees report to the Academic Board?", "What are the total meeting hours in 2026?",
         "List the groups that meet monthly.", "How many members does the University Council have?",
         "Which faculty has the most staff?", "How many groups are inactive?",
         "Who chairs more than one group?", "Which group has the highest estimated annual governance hours?"]
out = []
for x in docs_q:
    o = agent.ask(x["q"], []); o["gold"] = x["gold"]; o["expect"] = "docs"; out.append(o)
for q in sql_q:
    out.append({"q": q, "route": agent.route(q), "expect": "sql"})
open("diagnose.jsonl", "w").write("\n".join(json.dumps(o, ensure_ascii=False) for o in out))

print("== 路由错的 ==")
for o in out:
    if o["route"] != o["expect"]: print(f"- 应走 {o['expect']}，实际 {o['route']}：{o['q']}")
print("\n== 走了 docs 但出处没命中 ==")
for o in out:
    if o.get("sources") is not None and o["gold"] not in o["sources"]: print(f"- {o['q']}  gold={o['gold']}  got={o['sources'][:3]}")
print("\n== 被判不忠实的 ==")
for o in out:
    if o.get("faithful") is False: print(f"- {o['q']}\n  回答：{o['answer'][:160]}\n  裁判：{o['judge'][:200]}")
