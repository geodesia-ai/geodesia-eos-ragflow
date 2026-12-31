"""From the evaluation of EOS to the view shown to people (panel, report in the chat, variables of the nodes). Nothing is judged here: action, states,
scores and thresholds of EOS are copied. Where EOS says "not calibrated" the view says so. No invented percentages."""
from __future__ import annotations
from typing import Any, List, Optional
from urllib.parse import quote
from .buttons import button
from .client import Outcome

ACTIONS = ("ACCEPT", "RETRIEVE", "REGENERATE", "VERIFY", "REVIEW", "ABSTAIN"); STATES = ("verified", "blocked", "unverified")
OFF = "OFF"                                       # only of the plugin: switch off, EOS was not called
NOT_VERIFIED = "NOT_VERIFIED"                      # only of the plugin: EOS gave no judgement
T = {"ACCEPT": "Answer supported by the sources", "ACCEPT_F": "Use with caution: EOS accepts it with a flag", "RETRIEVE": "Information is missing: search again",
        "REGENERATE": "Rewrite the answer: part of it does not hold", "VERIFY": "Verify before using it", "REVIEW": "A person needs to check this", "ABSTAIN": "Better not to answer from these sources",
        NOT_VERIFIED: "Not verified: EOS gave no judgement", "ctx_ACCEPT": "The sources are enough to answer",
        "verified": "supported", "blocked": "contradicted or stopped", "unverified": "not verified", "sentences": "Sentences", "parts": "The answer does not cover the whole question", "gaps": "Not in your documents", "suff_part": "Enough information was found only for a part of the question", "not_run": "A check that your rules require could not run, so this answer cannot be delivered as verified.", "too_many": "The question asks for more things than EOS could check, so this answer cannot be delivered as verified.", "tables_unread": "The tables of your documents could not be read for this check, so this answer cannot be delivered as verified.", "old_version": "This version of EOS does not say whether the answer can be given as verified. Check it, or update EOS.", "lacks": "What is missing", "search": "Suggested searches", "open_it": "Open the panel with the sources", "safe": "Safe answer", "suff": "Are the sources enough?", "yes": "yes", "no": "no", "risk_text": "risk that something is missing", "threshold_text": "threshold", "draft": "The answer without EOS, with the stopped parts highlighted", "prompt": "The prompt corrected by EOS", "search_t": "Tap a search to run it on the documents", "graph": "Open the graph", "says": "The document says", "g_says": "The whole document says", "suff_ok": "Enough information was found to answer", "suff_no": "Not enough information was found to answer", "p_on": "⏻ Turn EOS on", "p_off": "⏻ Turn EOS off", "network": "Online check: the web is asked too.", "deep": "Think deeper: the same model read the sentences again in different ways.", "added": "EOS searched the whole documents and added {} passages before answering.", "off": "EOS is off: nobody checked this answer.", "st_on": "**With EOS** · every sentence checked", "st_off": "**Without EOS** · nobody checked this answer", "st_nv": "**With EOS** · not verified: EOS gave no judgement", "enough_t": "Was there enough information?", "tally": "**{} of {} sentences confirmed by your documents**", "e_ok": "Confirmed", "e_no": "Wrong", "e_missing": "Not in the documents found", "e_stopped": "Stopped", "e_unsure": "Not confirmed", "e_doc": "Found in", "whole": "The answer does not hold as a whole, for example because it contradicts itself. EOS cannot tell which sentence is wrong.", "e_twice": "checked again on the whole document"}
SYMBOLS = {"verified": "✓", "blocked": "✕", "unverified": "?"}


def _d(x: Any) -> dict: return x if isinstance(x, dict) else {}
def _l(x: Any) -> list: return x if isinstance(x, list) else []
def _n(x: Any) -> Optional[float]: return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None
def _t(x: Any, n: int = 4000) -> str: return x[:n] if isinstance(x, str) else ""


def action(v: dict) -> str:
    a = _d(v.get("recommendation")).get("action"); return a if a in ACTIONS else "REVIEW"            # unknown action = REVIEW (rule of the contract)


def accepted(r: dict) -> bool: return r.get("action") == "ACCEPT" and r.get("flagged") is False and r.get("status") == "OK"


def clean(v: dict) -> bool:
    """The only rule to deliver an answer as verified (contract §6.4.1)."""
    r = _d(v.get("recommendation")); return accepted(r) and r.get("deliverable") is True and r.get("not_deliverable", []) == []      # only the exact values: missing or odd = no


def old_version(v: dict) -> bool:
    """An EOS that says nothing about the delivery is never taken for a yes: the card says so."""
    r = _d(v.get("recommendation")); return "deliverable" not in r and "not_deliverable" not in r


def _citation(c: Any, docs: List[dict]) -> Optional[dict]:
    """A citation with checked positions: if they do not fall in the text the literal quote is searched, otherwise no highlight (never a random passage)."""
    c = _d(c); i = c.get("document")
    if not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < len(docs): return None
    text, a, b, q = docs[i]["text"], c.get("start"), c.get("end"), c.get("quote") if isinstance(c.get("quote"), str) else None
    ok = isinstance(a, int) and isinstance(b, int) and 0 <= a < b <= len(text)
    if q and (not ok or text[a:b] != q):
        p = text.find(q); ok = p >= 0
        if ok: a, b = p, p + len(q)
    return {"document": i, "start": a if ok else None, "a": b if ok else None, "text": text[a:b] if ok else (q or ""), "score": _n(c.get("score"))}


def _nom(s: dict) -> dict: return _d(s.get("named_source"))


def _graph(s: dict) -> Optional[dict]:
    """The outcome of the second check, on the facts of the graph; None if there was none."""
    g = _d(_nom(s).get("graph")); e = g.get("outcome")
    return {"outcome": e, "support": _n(g.get("support")), "named": [_t(x, 200) for x in _l(_nom(s).get("named"))][:3], "facts": [{"text": _t(f.get("fact"), 800), "title": _t(f.get("title"), 300), "document": _t(f.get("document"), 300)} for f in map(_d, _l(g.get("facts")))][:3]} if e in ("confirmed", "not_confirmed") else None


def _sentences(v: dict, docs: List[dict], answer: str) -> List[dict]:
    out = []
    for s in _l(v.get("sentences")):
        s = _d(s); st = s.get("status") if s.get("status") in STATES else "unverified"
        a, b = s.get("start"), s.get("end"); ok = isinstance(a, int) and isinstance(b, int) and 0 <= a < b <= len(answer)
        cit = [x for x in (_citation(c, docs) for c in (_l(s.get("evidence")) or [s.get("evidence")])) if x]
        ctrl = []
        for c in _l(s.get("checks")):
            c = _d(c); f = _citation(c.get("source"), docs)
            ctrl.append({"kind": _t(c.get("family") or c.get("name") or c.get("check") or c.get("type"), 80), "outcome": _t(c.get("status") or c.get("result") or c.get("outcome"), 80), "value": _t(c.get("text") or c.get("value"), 200), "source": f})
            if f and st == "blocked" and f not in cit: cit.insert(0, f)
        out.append({"id": s.get("id"), "start": a if ok else None, "a": b if ok else None, "text": _t(s.get("text"), 20000) or (answer[a:b] if ok else ""), "state": st, "cause": _t(s.get("cause"), 80),
                    "support": _n(s.get("support")), "contradiction": _n(s.get("contradiction")), "citations": cit, "checks": ctrl,
                    "other_source": _t(_nom(s).get("message") or _d(_nom(s).get("graph")).get("message"), 1000) if s.get("cause") in ("named_source_not_confirmed", "named_article_not_confirmed", "graph_not_confirmed") else _t(_d(s.get("question_scope")).get("message"), 1000) if s.get("cause") == "question_scope_not_confirmed" else _t(_d(s.get("source_order")).get("message"), 1000) if s.get("cause") == "source_order_not_confirmed" else _t(_d(s.get("conditions") if s["cause"] == "condition_count_not_confirmed" else s.get("limit_check") or s.get("table_check") or s.get("version_check") or s.get("value_check") or s.get("text_check")).get("message"), 1000) if s.get("cause") in ("condition_count_not_confirmed", "absence_not_proven", "unit_not_in_source", "row_of_another_value", "row_not_unique", "value_of_another_cell", "another_version_differs", "version_not_confirmed", "another_value_fits_better") else "",      # the second check does not support it
                    "suggestion": _t(_d(s.get("suggestion")).get("message"), 1000), "exception": _t(_d(s.get("exception")).get("message"), 1000), "graph": _graph(s)})
    for c in _l(v.get("claims")):                                                                   # words pointed out (detail=full)
        c = _d(c)
        for f in out:
            if f["id"] == c.get("sentence_id") and c.get("flagged"): f.setdefault("words", []).extend(w for w in (_t(_d(w).get("text") or _d(w).get("word") or (w if isinstance(w, str) else ""), 200) for w in _l(c.get("words"))) if w)
    return out


def _scores(v: dict) -> List[dict]:
    out = []
    for name, s in _d(v.get("scores")).items():
        s = _d(s); cal = _d(s.get("calibration"))
        out.append({"name": _t(name, 60), "available": s.get("availability") == "evaluated", "state": _t(s.get("availability"), 40), "reason": _t(s.get("reason"), 80), "value": _n(s.get("score")), "threshold": _n(s.get("threshold")),
                    "direction": _t(s.get("direction"), 40), "kind": _t(s.get("score_type"), 60), "calibration": _t(cal.get("status") or cal.get("state"), 60) or "NOT_CALIBRATED"})
    return out


def build(e: Outcome, question: str, docs: List[dict], answer: str) -> dict:
    """The full view. With a negative outcome: action NOT_VERIFIED, every part empty, never "verified"."""
    base = {"question": question, "answer": answer, "documents": [{"text": d["text"], "title": d.get("title", ""), "label": d.get("label", ""), "valid_from": d.get("valid_from", ""), "valid_to": d.get("valid_to", ""),
            "source": _d(d.get("source")).get("id", ""), "version": _d(d.get("source")).get("version", ""), "published": _d(d.get("source")).get("published_at", "")} for d in docs], "ms": e.ms}
    if not e.ok:
        return {**base, "action": NOT_VERIFIED, "clean": False, "limited": False, "flagged": True, "reason": e.code, "message": e.message, "risk_state": "", "sentences": [], "counts": dict.fromkeys(STATES, 0), "sufficiency": {"state": "", "value": None, "threshold": None},
                "missing": [], "unanswered": [], "not_in_sources": [], "not_deliverable": [], "searches": [], "safe_answer": "", "corrected_prompt": "", "scores": [], "conflicts": [], "excluded_dates": [], "warnings": [], "evaluation_id": "", "receipt_id": "", "versions": {}, "phase": "", "memory": {}, "graph": {}}
    v = e.payload; r, suf, rem = _d(v.get("recommendation")), _d(v.get("sufficiency")), _d(v.get("remediation")); sentences = _sentences(v, docs, answer); safe = _d(rem.get("safe_answer"))
    conf = [{"id": _t(c.get("id"), 200), "relation": _t(c.get("relation"), 80), "state": _t(c.get("status"), 80), "a": _citation(c.get("a"), docs), "b": _citation(c.get("b"), docs)} for c in map(_d, _l(_d(v.get("integrity")).get("conflicts")))]
    return {**base, "action": action(v), "clean": clean(v), "limited": accepted(r) and old_version(v), "flagged": r.get("flagged") is not False, "reason": _t(r.get("reason"), 120), "message": "", "risk_state": _t(r.get("status"), 60), "phase": _t(v.get("stage"), 40),
            "sentences": sentences, "counts": {s: sum(f["state"] == s for f in sentences) for s in STATES}, "sufficiency": {"state": _t(suf.get("status"), 60), "value": _n(suf.get("score")), "threshold": _n(suf.get("threshold"))},
            "missing": [_t(x, 1000) for x in _l(suf.get("missing_facts")) if isinstance(x, str)] or [_t(x.get("text"), 1000) for x in map(_d, _l(suf.get("requirements"))) if x.get("supported") is False],
            "unanswered": [_t(x.get("message") or x.get("text"), 1000) for x in map(_d, _l(_d(v.get("question_parts")).get("parts"))) if x.get("state") == "unanswered"],
            "not_in_sources": [_t(x.get("message") or f"The sources do not answer this part: «{_t(x.get('text'), 300)}».", 1000) for x in map(_d, _l(_d(v.get("question_parts")).get("parts"))) if x.get("state") == "not_in_sources"], "not_deliverable": [_t(x, 80) for x in _l(r.get("not_deliverable")) if isinstance(x, str)],
            "searches": [_t(q.get("text"), 1000) for q in map(_d, _l(rem.get("queries"))) if _t(q.get("text")).strip()], "state_searches": _t(rem.get("queries_status"), 60),
            "safe_answer": _t(safe.get("text"), 100000), "corrected_prompt": _t(rem.get("corrected_prompt"), 200000), "scores": _scores(v), "conflicts": conf,
            "excluded_dates": [{"document": x.get("document"), "reason": _t(x.get("reason"), 200)} for x in map(_d, _l(_d(v.get("dates")).get("excluded")))], "warnings": [_t(x, 200) for x in _l(v.get("warnings")) if isinstance(x, str)] + (["plugin:memory_not_recorded"] if _d(v.get("knowledge")).get("status") in ("failed", "skipped") else []),
            "evaluation_id": _t(v.get("evaluation_id"), 200), "receipt_id": _t(_d(v.get("receipt")).get("receipt_id"), 200), "versions": {k: _t(str(x), 200) for k, x in _d(v.get("versions")).items()},
            "graph": {"checked": _d(v.get("named_source")).get("graph_checked") or 0, "confirmed_count": _d(v.get("named_source")).get("graph_confirmed") or 0} if v.get("named_source") else {},
            "deep": bool(_d(v.get("depth"))), "memory": {"state": _t(_d(v.get("knowledge")).get("status"), 60), "signals": len(_l(_d(v.get("knowledge")).get("signals")))}}


def title(view: dict) -> str:
    L = T; a = view["action"]
    if a == "ACCEPT": return (L["ctx_ACCEPT"] if not view["answer"] else L["ACCEPT"]) if view["clean"] else L["ACCEPT_F"]
    return L[a]


def _md(s: str, n: int = 600) -> str:
    """External text inside the markdown of the chat: no HTML, links, code blocks or new lines."""
    s = " ".join(s.split()); s = s[:n] + ("…" if len(s) > n else "")
    for a, b in (("&", "&amp;"), ("<", "&lt;"), (">", "&gt;")): s = s.replace(a, b)
    s = s.translate({ord(c): f"&#{ord(c)};" for c in "\\`*_[]()#|~!$"})   # a single pass: the "#" of the entities must not be encoded again
    return s.replace("://", "&#58;//")


def state(view: dict, link_for=None, pages: str = "", online_button: bool = True) -> str:
    """The first line of the message: with or without EOS and, if allowed, the buttons. `button(mode)` gives the address that chooses "off", "on", "std", "deep",
    "online" or "both": think deeper and online check are switched on one by one. `online_button` is false if the administrator has already decided about the online check."""
    L = T; off = view["action"] == OFF; r = L["st_off"] if off else L["st_nv"] if view["action"] == NOT_VERIFIED else L["st_on"]
    ground, network = bool(view.get("deep")), bool(view.get("online_result")) and not off
    r += (". " + L["deep"] if ground else "") + ((" " if ground else ". ") + L["network"] if network else "")
    if not link_for: return r
    mode = lambda f, o: ("both" if o else "deep") if f else ("online" if o else "std")
    tick_mark = lambda on, other, name: " " + button(f'{"☑" if on else "☐"} {name}', link_for(other), pages, on)
    tick = "" if off else tick_mark(ground, mode(not ground, network), "Think deeper") + (tick_mark(network, mode(ground, not network), "Online check") if online_button else "")
    return r + "\n\n" + button(L["p_on"] if off else L["p_off"], link_for("on" if off else "off"), pages, off) + tick


def is_off(question: str, answer: str) -> dict:
    """The view of an answer that nobody checked: never "verified"."""
    v = build(Outcome(False, code="eos_off", message=T["off"]), question, [], answer); v["action"] = OFF; return v


def highlighted(v: dict) -> str:
    """The answer as it was, with the stopped sentences in bold (RAGFlow removes <mark>). Only states of EOS: nothing is judged here."""
    r, here, out = v["answer"], 0, []
    p = lambda s: "\n".join(_md(x, 4000) for x in s.split("\n"))
    def chunk(s, st):
        n = s.strip(); a = s[:len(s) - len(s.lstrip())]; b = s[len(s.rstrip()):]
        return a + (f"**✕ {_md(n, 4000)}**" if st == "blocked" else f"**❓ {_md(n, 4000)}**" if st == "another" else f"❓ {_md(n, 4000)}" if st == "unverified" else f"✓ {_md(n, 4000)}") + b
    for f in v["sentences"]:
        if f["start"] is None or f["start"] < here: continue
        out += [p(r[here:f["start"]]) if r[here:f["start"]].strip() else r[here:f["start"]], chunk(r[f["start"]:f["a"]], "another" if f.get("other_source") else f["state"])]; here = f["a"]
    return "".join(out + [p(r[here:]) if r[here:].strip() else ""])


def sent_prompt(corrections: str, fixed: str) -> str:
    """A box that opens with the text EOS adds to the rewrite request; empty if there is nothing to correct."""
    t = "\n".join(x for x in (corrections, fixed) if x.strip())
    return f"<details><summary>What EOS told the model</summary>\n\n" + "\n\n".join(_md(x, 1500) for x in t[:6000].split("\n") if x.strip()) + "\n\n</details>" if t else ""


def sufficiency_line(v: dict) -> str:
    """Are the sources found enough? One line in words, with the risk measured by EOS and the threshold used."""
    L, s = T, v["sufficiency"]; st, x, g = str(s.get("state") or ""), s.get("value"), s.get("threshold")
    if not st: return ""
    seg = {"sufficient": f"🟢 **{L['suff_ok']}**", "insufficient": f"🔴 **{L['suff_no']}**", "part": f"🟠 **{L['suff_part']}**"}.get("part" if st == "sufficient" and v.get("not_in_sources") else st, f"❓ **{L['suff']}** {_md(st, 60)}")
    return seg if x is None else f"{seg}  \n{L['risk_text']}: {x:.2f}" + (f" ({L['threshold_text']} {g:.2f})" if g is not None else "")


def listing(v: dict) -> str:
    """Each sentence with its outcome in words and, below, what the documents say. The outcomes are those of EOS."""
    L, out = T, []; start = lambda t: f" — {_md(t, 120)}" if t else ""
    for f in v["sentences"][:12]:
        c = next((c for c in f["citations"] if c["text"]), None); g = f.get("graph") or {}; done = next(iter(g.get("facts") or []), None); tit = v["documents"][c["document"]]["title"] if c else ""
        if f["state"] == "verified":
            if not tit and done and g.get("outcome") == "confirmed": tit = done["title"]                      # EOS gave no citation: the document read again from the graph
            r = [f"🟢 **{L['e_ok']}** — {_md(f['text'], 400)}" + (f"  \n{L['e_doc']}: {_md(tit, 120)}" if tit else "") + (f" · {L['e_twice']}" if g.get("outcome") == "confirmed" else "")]
        elif f["state"] == "blocked":
            r = [f"🔴 **{L['e_no'] if f['cause'] == 'contradicts_context' else L['e_missing'] if f['cause'] == 'not_in_context' else L['e_stopped']}** — {_md(f['text'], 400)}"]
            if c: r.append(f"↳ {L['says']}: «{_md(c['text'], 400)}»{start(tit)}")
        else:
            r = [f"🟠 **{L['e_unsure']}** — {_md(f['text'], 400)}" + (f"  \n{_md(f['other_source'], 400)}" if f.get("other_source") else "")]
            if f.get("other_source") and done: r.append(f"↳ {L['g_says']}: «{_md(done['text'], 400)}»{start(done['title'])}")
        if f.get("exception"): r.append("⚠️ " + _md(f["exception"], 400))
        if f.get("suggestion"): r.append("💡 " + _md(f["suggestion"], 400))
        out.append("\n\n".join(r))
    return "\n\n".join(out)


def search_buttons(searches: List[str], pages: str = "") -> str:
    """The suggested searches: each button opens the Chat page of EOS and runs it (inside the RAGFlow chat a button cannot send a message)."""
    L = T
    if not searches or not pages: return ""
    return f"{L['search_t']}:\n\n" + "\n\n".join(button("🔎 " + x, f"{pages}/ui/chat?q={quote(x, safe='')}", pages) for x in searches[:4])


def report(view: dict, panel: str = "", pages: str = "") -> str:
    """The outcome inside the RAGFlow chat, in words: title, count, sentences, buttons; sufficiency is in the variable "sufficiency". No iframe, styles or scripts (they are blocked there)."""
    L = T; seg = "✅" if view["action"] == "ACCEPT" and view["clean"] else "⛔" if view["action"] in ("REGENERATE", "ABSTAIN") else "⚠️"
    r = [f"#### {seg} {title(view)}"]
    if view["action"] == NOT_VERIFIED: r.append(_md(view["message"]))
    if view["reason"] == "not_localized" and view["action"] != NOT_VERIFIED: r.append(L["whole"])
    if view["sentences"]: r += [L["tally"].format(view["counts"]["verified"], len(view["sentences"])), listing(view)]
    if view["unanswered"]: r.append(f"**{L['parts']}**\n\n" + "\n".join("- " + _md(x, 240) for x in view["unanswered"]))
    if view.get("not_in_sources"): r.append(f"**{L['gaps']}**\n\n" + "\n".join("- " + _md(x, 400) for x in view["not_in_sources"]))
    r += [L[t] for k, t in (("required_check_unavailable", "not_run"), ("question_not_fully_checked", "too_many"), ("table_check_unavailable", "tables_unread")) if k in view["not_deliverable"]] + [L["old_version"]] * bool(view.get("limited"))
    if view["missing"]: r.append(f"**{L['lacks']}**\n\n" + "\n".join("- " + _md(x, 240) for x in view["missing"][:4]))
    if view["searches"] and not view["clean"]: r.append(search_buttons(view["searches"], pages))
    if view["corrected_prompt"] and not view["clean"]: r.append(f"<details><summary>{L['prompt']}</summary>\n\n" + "\n\n".join(_md(x, 1500) for x in view["corrected_prompt"][:6000].split("\n") if x.strip()) + "\n\n</details>")
    if panel.startswith(("http://", "https://")): r.append(button(L["open_it"], panel, panel.split("/ui/")[0]) + " " + button(L["graph"], panel.split("/ui/")[0] + "/ui/graph", panel.split("/ui/")[0]))
    return "\n\n".join(r)
