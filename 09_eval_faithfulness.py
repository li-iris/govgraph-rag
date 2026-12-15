"""第 9 步：批量评测——路由准不准、回答忠不忠实。抽 30 道文档题 + 10 道统计题。"""
import json, random
import importlib
agent = importlib.import_module("08_rag_agent")

random.seed(1)
qa = [json.loads(l) for l in open("qa.jsonl", encoding="utf-8")]
docs_q = random.sample(qa, 30)
sql_q = ["How many governance groups are there?", "Which person sits on the most groups?",
         "How many committees report to the Academic Board?", "What are the total meeting hours in 2026?",
         "List the groups that meet monthly.", "How many members does the University Council have?",
         "Which faculty has the most staff?", "How many groups are inactive?",
         "Who chairs more than one group?", "Which group has the highest estimated annual governance hours?"]
route_ok = faithful = hit = 0
for x in docs_q:
    o = agent.ask(x["q"], [])
    route_ok += o["route"] == "docs"
    if o["route"] == "docs":
        faithful += o["faithful"]; hit += x["gold"] in o["sources"]
for q in sql_q:
    route_ok += agent.route(q) == "sql"
print(f"routing accuracy: {route_ok}/{len(docs_q)+len(sql_q)}")
print(f"docs answers: source hit {hit}/30, faithful {faithful}/30")
