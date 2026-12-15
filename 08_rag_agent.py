"""第 8 步：把检索接上大模型，做成能回答问题的助手。
流程：查询改写（处理追问） → 路由（统计类走 SQL，文档类走 RAG） → 检索（混合+重排） → 带出处回答 → 忠实度自检。
大模型用 Groq（和问数 Agent 同一个 key）：先在终端 export GROQ_API_KEY=...（不要写进代码）。"""
import json, os, re, sqlite3, sys, time
from openai import OpenAI
from bm25 import BM25
from vec import VectorIndex
from rrf import rrf
from fastembed.rerank.cross_encoder import TextCrossEncoder

DB = os.environ.get("GOVGRAPH_DB", "govgraph.db")
MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")
FAST = os.environ.get("GROQ_FAST_MODEL", "openai/gpt-oss-20b")   # 改写、路由、裁判用小模型，省额度
llm = OpenAI(api_key=os.environ["GROQ_API_KEY"], base_url="https://api.groq.com/openai/v1")

CHUNKS = os.environ.get("GG_CHUNKS", "chunks.jsonl")          # 换真实文档：GG_CHUNKS=real_chunks_fixed_ctx.jsonl
VECS = os.environ.get("GG_VECS", "chunk_vecs.npy")             # 每套块用自己的向量缓存，避免互相覆盖
chunks = [json.loads(l) for l in open(CHUNKS, encoding="utf-8")]
texts = [c["text"] for c in chunks]
bm, vi = BM25(texts), VectorIndex(texts, cache=VECS)
ce = TextCrossEncoder(model_name="Xenova/ms-marco-MiniLM-L-6-v2")

def chat(msgs, model=MODEL, temp=0):
    for i in range(5):                       # 免费额度有每分钟限流：遇到 429 等一会儿再试
        try:
            r = llm.chat.completions.create(model=model, messages=msgs, temperature=temp)
            return (r.choices[0].message.content or "").strip()
        except Exception as e:
            if "429" not in str(e) and "rate" not in str(e).lower(): raise
            time.sleep(10 * (i + 1))
    raise RuntimeError("rate limited 5 times")

# ① 查询改写：把「那它的主席是谁？」这种追问，结合历史改成能独立检索的完整问题
def rewrite(q, history):
    if not history: return q
    h = "\n".join(f"User: {u}\nAssistant: {a}" for u, a in history[-3:])
    return chat([{"role": "system", "content": "Rewrite the user's last question into one standalone search query. Resolve pronouns using the conversation. Output only the query."},
                 {"role": "user", "content": f"{h}\nUser: {q}"}], model=FAST)

# ② 路由：要跨很多条记录算数/排序/汇总的走 SQL；问某一个委员会/某一份文件里写的事实走文档。
# 例题故意不和评测题重复（否则路由分数是背答案）。旧版只按「how many」这类字眼判断，「某委员会最多几人」会被误送去 SQL。新版加了正反例，拿不准默认 docs。
ROUTE_PROMPT = """Decide where to answer the question from.
sql  = needs counting, ranking, averages or listing ACROSS MANY records in the governance database
       (e.g. "Which groups have no chair?", "Average meeting duration per group", "Rank faculties by number of committee seats", "Count the meetings held online").
docs = asks about ONE committee, board, role or policy: what its documents say about its chair, members, size, quorum, meetings, purpose, rules or procedures
       (e.g. "How long is a Council member's term?", "How many students sit on a Faculty Board?", "Who may attend the University Research Committee?").
A question about a single named body is docs even if it starts with "how many". If unsure, answer docs.
Output one word: sql or docs."""
def route(q):
    out = chat([{"role": "system", "content": ROUTE_PROMPT}, {"role": "user", "content": q}], model=FAST).lower()
    return "sql" if out.strip().startswith("sql") else "docs"

# ③ 检索：混合召回 20 → 重排取 5
def retrieve(q, k=5):
    cand = rrf([bm.top(q, 20), vi.top(q, 20)], top=20)
    s = list(ce.rerank(q, [texts[i] for i in cand]))
    return [chunks[cand[j]] for j in sorted(range(len(cand)), key=lambda j: -s[j])][:k]

# ④ 带出处回答：只许用给的资料，每句标 [块id]，资料里没有就说不知道（防编造）
def answer_docs(q):
    ctx = retrieve(q)
    blob = "\n\n".join(f"[{c['id']}] {c['text']}" for c in ctx)
    a = chat([{"role": "system", "content": "Answer ONLY from the context. Cite the chunk id in square brackets after each fact, e.g. [G02#3]. If the context does not contain the answer, say you don't know."},
              {"role": "user", "content": f"Context:\n{blob}\n\nQuestion: {q}"}])
    return a, ctx

SCHEMA = "governance_groups(entity_id, governance_group_name, group_type, chair_name, reports_to, meeting_frequency, status, estimated_annual_governance_hours); memberships(governance_group_id, member_name, governance_role); meetings(governance_group_id, meeting_date, duration_hours, mode); staff(staff_id, name, role, faculty)"
def answer_sql(q):
    sql = chat([{"role": "system", "content": f"Write ONE SQLite SELECT query for the question. Schema: {SCHEMA}. Output only SQL, no markdown."},
                {"role": "user", "content": q}])
    sql = re.sub(r"^```\w*|```$", "", sql.strip()).strip()
    if not re.match(r"(?is)^\s*(select|with)\b", sql) or ";" in sql.rstrip(";"):
        return f"Refused unsafe SQL: {sql}", sql
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)   # 只读打开，第二层保护
    try:
        rows = con.execute(sql).fetchmany(20)
    except Exception as e:
        return f"SQL error: {e}", sql
    a = chat([{"role": "user", "content": f"Question: {q}\nSQL result rows: {rows}\nAnswer briefly using only these rows."}])
    return a, sql

# ⑤ 忠实度：让另一个模型当裁判，检查回答里的每个事实是否都能在资料里找到
def faithful(answer, ctx):
    blob = "\n".join(c["text"] for c in ctx)
    v = chat([{"role": "system", "content": "You are a strict judge. Reply 'YES' if every factual claim in the answer is supported by the context (or the answer says it doesn't know), otherwise 'NO: <unsupported claim>'."},
              {"role": "user", "content": f"Context:\n{blob}\n\nAnswer:\n{answer}"}], model=FAST)
    return v.upper().startswith("YES"), v

def ask(q, history):
    sq = rewrite(q, history)
    r = route(sq)
    if r == "sql":
        a, sql = answer_sql(sq)
        if not a.startswith(("SQL error", "Refused")):
            return {"q": q, "search_q": sq, "route": r, "answer": a, "sql": sql}
        r = "sql->docs"                      # 兜底：SQL 写不出或报错，就退回查文档，而不是把报错丢给用户
    a, ctx = answer_docs(sq); ok, verdict = faithful(a, ctx)
    return {"q": q, "search_q": sq, "route": r, "answer": a, "sources": [c["id"] for c in ctx], "faithful": ok, "judge": verdict}

if __name__ == "__main__":
    hist = []
    print("GovGraph assistant. Type a question (empty line to quit).")
    while True:
        q = input("\n> ").strip()
        if not q: break
        out = ask(q, hist)
        print(json.dumps(out, indent=2, ensure_ascii=False))
        hist.append((q, out["answer"]))
