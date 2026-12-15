"""第 1 步：从 GovGraph 的种子库生成「委员会职责说明书（ToR）」文档库。
数据库里每个委员会只有一句 purpose，太短，没法做 RAG；
真实系统里这些信息写在上传的 ToR 文件里（governance_documents 功能）。
所以这里按库里的真实字段，拼出每个委员会一份结构化 ToR 文档（标注 synthetic）。"""
import json, sqlite3, sys
from pathlib import Path

DB = sys.argv[1] if len(sys.argv) > 1 else "govgraph.db"
OUT = Path("docs"); OUT.mkdir(exist_ok=True)
con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
con.row_factory = sqlite3.Row

def j(x):
    try: return json.loads(x or "[]")
    except Exception: return []

groups = con.execute("select * from governance_groups order by entity_id").fetchall()
tor = {r["governance_group_id"]: r for r in con.execute("select * from tor_summaries")}
n = 0
for g in groups:
    gid, name = g["entity_id"], g["governance_group_name"]
    t = tor.get(gid)
    mem = con.execute("select member_name, position_title, governance_role, ex_officio "
                      "from memberships where governance_group_id=? order by governance_role!='Chair', member_name", (gid,)).fetchall()
    mtg = con.execute("select count(*), min(meeting_date), max(meeting_date), avg(duration_hours), "
                      "group_concat(distinct mode) from meetings where governance_group_id=?", (gid,)).fetchone()
    kids = j(g["child_governance_groups"]); rel = j(g["related_governance_groups"])
    sec = []
    sec.append(("Purpose", f"The {name} is a {g['group_type'] or 'governance group'} at {g['owner_level'] or 'the university'} level, "
                f"owned by {g['owner_organisation'] or 'an unspecified area'}. Its purpose is to {(g['purpose'] or 'support governance').rstrip('.').lower()}. "
                f"Main themes: {g['governance_themes'] or 'not recorded'}."))
    sec.append(("Chair and secretariat", f"The {name} is chaired by {g['chair_name'] or 'a chair not yet recorded'}"
                f"{' ('+t['chair_role']+')' if t and t['chair_role'] else ''}. "
                f"Secretariat support is provided by {g['secretariat_name'] or 'no recorded secretariat'}."))
    lines = [f"- {m['member_name']}, {m['position_title'] or 'member'} ({m['governance_role']}{', ex officio' if m['ex_officio'] else ''})" for m in mem]
    sec.append(("Membership", f"The {name} has {len(mem)} recorded members:\n" + "\n".join(lines)))
    sec.append(("Quorum and meetings", f"Quorum for the {name}: {(t['quorum'] if t and t['quorum'] else 'not specified in the terms of reference')}. "
                f"It meets {(g['meeting_frequency'] or 'at an unspecified frequency').lower()}, typically for {g['typical_meeting_duration'] or 'an unspecified number of'} hours. "
                f"{mtg[0]} meetings are recorded between {mtg[1]} and {mtg[2]}, mode: {mtg[4] or 'unknown'}."))
    sec.append(("Reporting and delegated authority", f"The {name} reports to {g['reports_to'] or 'no formal body (no reporting line recorded)'}. "
                f"Its delegated authority level is: {g['delegated_authority_level'] or 'not recorded'}. "
                f"Sub-committees reporting to it: {', '.join(kids) if kids else 'none'}. Related groups: {', '.join(rel) if rel else 'none'}."))
    sec.append(("Status and review", f"Status: {g['status'] or 'unknown'}. Established {g['start_date'] or 'on an unknown date'}; "
                f"next review due {g['review_date'] or 'not scheduled'}. Estimated annual governance hours: {g['estimated_annual_governance_hours'] or 'not estimated'}."))
    body = f"# Terms of Reference: {name} ({gid})\n\n> synthetic document generated from GovGraph seed data\n\n" + \
           "\n\n".join(f"## {h}\n{s}" for h, s in sec)
    (OUT / f"{gid}.md").write_text(body, encoding="utf-8"); n += 1

pw = con.execute("select scenario, steps, notes from pathways").fetchall()
(OUT / "PATHWAYS.md").write_text("# Approval pathways\n\n" + "\n\n".join(
    f"## {p['scenario']}\nA {p['scenario'].lower()} must be approved in this order: {' -> '.join(j(p['steps']))}. Note: {p['notes'] or ''}" for p in pw), encoding="utf-8")
ec = con.execute("select case_type, governance_group_name, description from edge_cases").fetchall()
(OUT / "EDGE_CASES.md").write_text("# Known governance issues\n\n" + "\n\n".join(
    f"## {e['case_type']}: {e['governance_group_name']}\n{e['governance_group_name']} is flagged as '{e['case_type']}'. {e['description']}" for e in ec), encoding="utf-8")
ag = con.execute("select metric, description from analytics_guidance").fetchall()
(OUT / "ANALYTICS_GUIDE.md").write_text("# Analytics guide\n\n" + "\n\n".join(
    f"## {a['metric']}\nHow GovGraph measures {a['metric'].lower()}: {a['description']}" for a in ag), encoding="utf-8")
print(f"wrote {n} ToR docs + 3 guide docs to {OUT}/")
