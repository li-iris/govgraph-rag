"""第 21 步：大语料评测题。人工写 150 道太慢，用「大模型出题 + 程序严格过滤 + 人工抽查」：
  1. 随机抽 90 份文档，每份随机取一段原文，让大模型出 1 道题：问题必须点名是哪份政策，答案必须是原文里一字不差的 3–15 个词；再出一个换说法的版本。
  2. 程序过滤：答案在该文档原文里能找到；答案在其他文档里找不到（否则判分会被别的文档蒙对）；问题里不能直接含答案。
  3. 加上之前 45 道人工题，合并成 qa_big.jsonl。判分时还要求命中的块来自正确的文档。"""
import json, os, random, re, importlib, time
from openai import OpenAI
norm = lambda s: re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", s.lower())).strip()
llm = OpenAI(api_key=os.environ["GROQ_API_KEY"], base_url="https://api.groq.com/openai/v1", timeout=60, max_retries=0)
MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")
FAST = os.environ.get("GROQ_FAST_MODEL", "openai/gpt-oss-20b")
docs = [json.loads(l) for l in open("real_docs_big.jsonl", encoding="utf-8")]
ND = {d["doc"]: norm(d["text"]) for d in docs}
old = {d["doc"] for d in map(json.loads, open("real_docs.jsonl", encoding="utf-8"))}
random.seed(7)
pool = [d for d in docs if d["doc"] not in old]
random.shuffle(pool)

PROMPT = """You write test questions for a search system over UNSW policy documents.
Document title: {title}
Passage:
\"\"\"{passage}\"\"\"
Write ONE factual question answerable from this passage. Rules:
- The question must name the policy/procedure or topic so it is answerable among 150 other UNSW documents (e.g. "Under the UNSW Fraud Policy, who ...").
- "answer" must be copied EXACTLY, word for word, from the passage: 3 to 15 words, the specific fact (a number, role, time limit, body, condition). No paraphrase.
- "q_para" asks the same thing in different, everyday words, without copying phrases from the passage.
- Neither question may contain the answer text.
Return only JSON: {{"q": "...", "answer": "...", "q_para": "..."}}"""

def ask(msg):
    """每次请求最多等 60 秒；限流会打印原因。当天额度用完（per day）就自动换小模型继续。"""
    global MODEL
    for i in range(4):
        try:
            r = llm.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": msg}], temperature=0.3)
            return r.choices[0].message.content or ""
        except Exception as e:
            m = str(e)
            if "per day" in m.lower() and MODEL != FAST:
                print(f"   [{MODEL} 今日额度用完，换 {FAST}]", flush=True); MODEL = FAST; continue
            wait = 15 * (i + 1)
            why = "今日额度用完" if "per day" in m.lower() else "每分钟限流" if "per minute" in m.lower() else m[:100]
            print(f"   [请求失败：{why}，{wait}s 后重试]", flush=True); time.sleep(wait)
    return ""

# 断点续跑：每保留一题立刻写盘；重跑时跳过已处理过的文档
PART = "qa_gen_partial.jsonl"
done = {}
if os.path.exists(PART):
    for l in open(PART, encoding="utf-8"):
        r = json.loads(l); done[r["src_doc"]] = r["raw"]
out, rej = [], {"json": 0, "not_in_doc": 0, "not_unique": 0, "len": 0, "leak": 0}
part = open(PART, "a", encoding="utf-8")
for d in pool[:90]:
    w = d["text"].split()
    start = random.randint(0, max(0, len(w) - 220))
    passage = " ".join(w[start:start + 220])
    title = " ".join(d["text"].split("\n")[0:3])[:120]
    if d["doc"] in done and done[d["doc"]]:
        raw = done[d["doc"]]                      # 上次已出过题：直接用存下来的结果，不再调用模型
    elif os.environ.get("OFFLINE") == "1":
        continue                                  # OFFLINE=1：只用已存下的题收尾，不再调用模型
    else:
        raw = ask(PROMPT.format(title=title, passage=passage))
        part.write(json.dumps({"src_doc": d["doc"], "raw": raw}, ensure_ascii=False) + "\n"); part.flush()
    try:
        x = json.loads(re.search(r"\{.*\}", raw, re.S).group(0))
        q, a, qp = x["q"].strip(), x["answer"].strip(), x["q_para"].strip()
    except Exception:
        rej["json"] += 1; continue
    na = norm(a)
    if not (3 <= len(na.split()) <= 15): rej["len"] += 1; continue
    if na not in ND[d["doc"]]: rej["not_in_doc"] += 1; continue
    if any(na in t for k, t in ND.items() if k != d["doc"]): rej["not_unique"] += 1; continue
    if na in norm(q) or na in norm(qp): rej["leak"] += 1; continue
    out.append({"q": q, "answer": a, "type": "gen_plain", "docs": [d["doc"]]})
    out.append({"q": qp, "answer": a, "type": "gen_para", "docs": [d["doc"]]})
    print(f"{len(out)//2:3} ok  {d['doc'][:40]:40} {q[:70]}", flush=True)

manual = [json.loads(l) for l in open("qa_real.jsonl", encoding="utf-8")]
for m in manual:   # 人工题：凡是原来 14 份里含这句答案的文档都算对；大语料新文档里碰巧出现同样字眼不算
    m["type"] = "manual_" + m["type"]; m["docs"] = [k for k in old if norm(m["answer"]) in ND[k]]; m.pop("doc", None)
allq = manual + out
open("qa_big.jsonl", "w", encoding="utf-8").write("\n".join(json.dumps(x, ensure_ascii=False) for x in allq))
print(f"\nkept {len(out)//2} generated pairs ({len(out)} questions) + {len(manual)} manual = {len(allq)}")
print("rejected:", rej)
