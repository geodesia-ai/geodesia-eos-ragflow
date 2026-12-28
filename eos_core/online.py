""""Online check": the route /v2/online/check of EOS and how it is shown. The same in every product (Dify, RAGFlow, suite). Nothing is searched or judged here.
Rules: the web never changes the outcome on the documents; "not found" and "not confirmed" do not mean "false"; what went out to the internet is shown."""
from __future__ import annotations
from typing import Any, List
from .client import EosClient

T = {"t": "Online check", "p": "Online check", "note": "A second look on the web. It never changes the check on your documents; not found does not mean false.", "off": "The online check is not available in this EOS: an administrator has to switch it on.", "error": "The online check did not finish. The check on your documents is not affected.",
        "after": "The online check runs on the rewritten answer.", "confirmed": "Confirmed online", "not_confirmed": "Not confirmed online", "no_sources": "No pages found", "not_read": "Pages found, not read", "search_failed": "The search did not work", "search_off": "Web search is off", "sites": "{} sites", "site": "1 site",
        "found": "Reference found", "details_differ": "Reference found, but some details differ", "retracted": "Retracted article", "doi_of_another_work": "The DOI leads to another work", "not_found": "Reference not found", "lookup_failed": "Archives not reachable", "not_sent": "Not sent online: it has private data", "author": "authors", "year": "year", "differ": "differ", "arch": "in the archive", "went_out": "What was sent online", "sources": "Pages read", "rest": "{} more sentences not checked online", "port": "The DOI leads to", "unknown": "No outcome", "was_cut": "The answer is long: only the first part was checked online.", "silent": "A search engine did not answer ({}): fewer pages were read.", "blank": "Nothing to check online in this answer."}
MARKS = {"confirmed": "🟢", "found": "🟢", "retracted": "🔴", "doi_of_another_work": "🔴", "details_differ": "🟠", "not_confirmed": "🟠", "not_found": "🟠", "not_sent": "🔒"}


def _d(x: Any) -> dict: return x if isinstance(x, dict) else {}
def _l(x: Any) -> list: return x if isinstance(x, list) else []
def _t(x: Any, n: int = 600) -> str: return x[:n] if isinstance(x, str) else ""
def _u(x: Any) -> str: return x[:2000] if isinstance(x, str) and x.startswith(("https://", "http://")) else ""


def ask(eos: EosClient, question: str, answer: str, seconds: int = 30) -> dict:
    """The view of the check. state: done | off | error"""
    e = eos.call("POST", "/v2/online/check", {"question": question[:4000], "answer": answer[:40000], "max_seconds": seconds}, timeout=seconds + 25)
    if not e.ok or _d(e.payload).get("object") != "online.check": return {"state": "off" if e.state == 404 or e.code == "store_disabled" else "error", "reason": e.code, "sentences": [], "citations": [], "sent": [], "rest": 0}
    d = e.payload
    fr = [{"text": _t(s.get("text"), 2000), "outcome": _t(s.get("outcome"), 40), "sites": s.get("confirming_sites") if isinstance(s.get("confirming_sites"), int) else 0,
           "sources": [{"url": _u(x.get("url")), "site": _t(x.get("site"), 120), "title": _t(x.get("title"), 200), "data": _t(x.get("retrieved_at"), 40), "supports": x.get("supports") if isinstance(x.get("supports"), bool) else None, "passage": _t((_l(x.get("passages")) or [""])[0], 900)} for x in map(_d, _l(s.get("sources"))) if _u(x.get("url"))][:6]} for s in map(_d, _l(d.get("statements")))]
    ci = [{"text": _t(r.get("text"), 800), "outcome": _t(r.get("outcome"), 40), "different": [x for x in _l(r.get("differs")) if x in ("author", "year")], "other": _t(r.get("doi_leads_to"), 300),
           "found": {"title": _t(m.get("title"), 300), "authors": [_t(a, 80) for a in _l(m.get("authors"))][:4], "year": m.get("year") if isinstance(m.get("year"), int) else None, "revised": _t(m.get("venue"), 160), "url": _u(m.get("url")), "archive": _t(m.get("archive"), 40)} if (m := _d(r.get("match"))) else None} for r in map(_d, _l(d.get("references")))]
    return {"state": "done", "reason": "", "sentences": fr, "citations": ci, "sent": [_t(x.get("text"), 700) for x in map(_d, _l(d.get("sent_online")))], "rest": d.get("statements_left_out") if isinstance(d.get("statements_left_out"), int) else 0, "was_cut": len(answer) > 40000, "silent": [_t(x, 40) for x in _l(d.get("search_silent")) if isinstance(x, str)][:5]}


def postponed() -> dict: return {"state": "after", "reason": "", "sentences": [], "citations": [], "sent": [], "rest": 0}


def in_chat(v: dict, md, make_link=None) -> str:
    """Markdown for the chat. `md` makes external text harmless; `make_link(text, url)` writes a link the way that product accepts it."""
    L = T; r: List[str] = [f"**🌐 {L['t']}**"]; make_link = make_link or (lambda s, u: s)
    if v["state"] != "done": return "\n\n".join(r + [L[v["state"]] if v["state"] in L else L["error"]])
    for c in v["citations"]:
        x = f"{MARKS.get(c['outcome'], '⚪')} **{L.get(c['outcome'], L['unknown'])}** — {md(c['text'], 300)}"; m = c["found"]
        if m: x += f"  \n{make_link(md(m['title'], 200), m['url'])} · {md(', '.join(m['authors'][:3]), 160)} · {m['year'] or '?'}" + (f"  \n{', '.join(L[k] for k in c['different'])}: {L['differ']}" if c["different"] else "")
        if c["other"]: x += f"  \n{L['port']}: {md(c['other'], 200)}"
        r.append(x)
    for f in v["sentences"]:
        x = f"{MARKS.get(f['outcome'], '⚪')} **{L.get(f['outcome'], L['unknown'])}**" + (f" ({L['site'] if f['sites'] == 1 else L['sites'].format(f['sites'])})" if f["sites"] else "") + f" — {md(f['text'], 300)}"
        S = [s for s in f["sources"] if s["supports"]] or f["sources"]; r.append(x + ("  \n" + " · ".join(make_link(md(s["site"], 60), s["url"]) for s in S[:3]) if S else ""))
    if not v["sentences"] and not v["citations"]: r.append(L["blank"])
    if v.get("was_cut"): r.append(L["was_cut"])
    if v.get("silent") and v["sentences"]: r.append(L["silent"].format(md(", ".join(v["silent"]), 200)))
    if v["rest"]: r.append(L["rest"].format(v["rest"]))
    if v["sent"]: r.append(f"<details><summary>{L['went_out']}</summary>\n\n" + "\n\n".join(md(x, 300) for x in v["sent"]) + "\n\n</details>")
    return "\n\n".join(r + [L["note"]])
