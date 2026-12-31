"""The requests to EOS, the same for tools and pages: so the page shows what EOS returns for the same request."""
from __future__ import annotations
import re, time
from typing import List, Optional, Tuple
from . import archive, security, view
from .client import EosClient, Outcome
from .documents import MAX_DOCUMENTS, InvalidDocuments, data_ymd, read_documents, for_before

RE_APP = re.compile(r"^[a-z0-9._-]{1,64}$")
DAYS = 30


def application(x: Optional[str]) -> str:
    a = (x or "").strip().lower(); return a if RE_APP.match(a) else "ragflow"


def today() -> str: return time.strftime("%Y-%m-%d", time.gmtime())


def _day(x: str) -> str: return data_ymd(x) or str(x or "").strip()[:40] or today()              # a badly written date reaches EOS, which rejects it: never "today" in silence


def evaluation_body(question: str, docs: List[dict], answer: str = "", *, app: str = "ragflow", memory: bool = True, integrita: bool = True, as_of: str = "", case_id: str = "", round: int = 0, rounds: int = 2, deep_read: bool = False) -> dict:
    c: dict = {"question": question, "documents": docs, "output": {"detail": "full", "evidence": True}, "round": max(0, min(10, round)), "max_rounds": max(0, min(10, rounds))}
    if answer.strip(): c["answer"] = answer
    c["as_of"] = _day(as_of)                                                # without a date EOS does not exclude expired versions
    if re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", case_id or ""): c["case_id"] = case_id
    if memory and answer.strip(): c["modules"] = {"queries": "off"}                 # when the passages are not enough EOS also writes new searches, which take longer than the judgement: the check of the context gives them, before the answer. The page to try EOS keeps them
    if not integrita: c["modules"] = {**c.get("modules", {}), "integrity": "off"}                              # otherwise automatic: asked "on" with a single document, EOS sends everything to REVIEW (evaluation_unavailable)
    if memory and answer.strip(): c["reading"] = {"named_source": "graph", "question_scope": "on"}              # three checks per sentence: G1V on the sources found, on the facts of the graph, and together with the question (true, but for another case?)
    if deep_read and answer.strip(): c["reading"] = {**c.get("reading", {}), "depth": "deep"}                       # "think deeper": EOS reads the accepted sentences again in several ways
    if memory: c["knowledge"] = {"application": app, "mode": "private_stateful"}; c["receipt"] = {"return": True, "store": True}
    return c


def evaluate(eos: EosClient, body: dict) -> Tuple[Outcome, List[str]]:
    """If the operator keeps an optional part off (integrity, memory, receipts) the request is made again without it and this is declared: never in silence."""
    body, warnings = dict(body), []
    if not body.get("documents"): return Outcome(False, code="no_documents", message="No documents: without sources there is nothing to check against."), warnings
    while True:
        e = eos.evaluate(body)
        if e.state == 400 and "depth" in body.get("reading", {}) and (e.param or "").startswith("reading"): body["reading"] = {k: x for k, x in body["reading"].items() if k != "depth"}; warnings.append("plugin:think_deeper_not_available"); continue       # EOS before 1.9
        if e.state == 400 and "question_scope" in body.get("reading", {}) and (e.param or "").startswith("reading"): body["reading"] = {k: x for k, x in body["reading"].items() if k != "question_scope"}; warnings.append("plugin:reading_with_question_not_available"); continue       # EOS before 1.8
        if e.state == 400 and "reading" in body and (e.param or "").startswith("reading"): body.pop("reading"); warnings.append("plugin:graph_check_not_available"); continue       # EOS before 1.5
        if e.ok or e.state != 400 or e.code not in ("module_not_available", "store_disabled", "invalid_modules"): return e, warnings
        for field in ("receipt", "knowledge", "modules"):
            if field in body and (e.param or field).split(".")[0] == field: body.pop(field); warnings.append(f"plugin:{field}_not_available"); break
        else: return e, warnings


def check(eos: EosClient, question: str, docs: List[dict], instructions: str = "", as_of: str = "", seconds: float = 20) -> Outcome:
    o: dict = {"injection_scan": True, "check_versions": True, "completion_queries": False, "max_seconds": seconds}       # the searches come from /v2/evaluate
    o["as_of"] = _day(as_of)
    c: dict = {"question": question, "passages": for_before(docs), "options": o}
    if instructions.strip(): c["system_prompt"] = instructions
    e = eos.before(c)
    if e.code == "unknown_option": del o["completion_queries"]; e = eos.before(c)                 # an EOS made before the option
    return e


REASONS = {"off_topic": "off topic", "duplicate": "repeated", "hidden_instruction": "hidden instructions", "t": "EOS took {} of {} passages out of the context"}


def clean_up(eos: EosClient, question: str, rows: List[dict], as_of: str = "", seconds: float = 20) -> dict:
    """The passages to give to the model, as they arrived: repeated ones and those with hidden instructions are out. Only EOS decides: if it does not reply or cannot do it, they all stay, and this is said."""
    r = {"keep": list(range(len(rows))), "removed": [], "cleaned": False, "error": ""}
    try: L = [(i, d[0]) for i, x in enumerate(rows) if (d := read_documents([x]))]
    except InvalidDocuments as e: r["error"] = str(e); return r
    if not L or not question.strip(): return r
    if len(L) > MAX_DOCUMENTS: r["error"] = f"more than {MAX_DOCUMENTS} documents"; return r
    body = {"question": question, "passages": for_before([d for _, d in L]), "options": {"clean_context": True, "completion_queries": False, "injection_scan": True, "check_versions": False, "engine_readings": False, "max_seconds": seconds, "as_of": _day(as_of)}}
    e = eos.before(body)
    if e.code == "unknown_option": del body["options"]["engine_readings"]; e = eos.before(body)                 # an EOS before 1.15.5 also reads what is not used here: slower, same outcome
    c = e.payload.get("clean_context") if e.ok else None; c = c if isinstance(c, dict) else {}; T = {x["passage"]: str(x.get("reason") or "") for x in c.get("removed") or [] if isinstance(x, dict) and type(x.get("passage")) is int}; K = c.get("kept")
    if not isinstance(K, list) or not all(type(i) is int for i in K) or sorted([*K, *T]) != list(range(len(L))): r["error"] = "clean_context_not_available" if e.ok or e.code == "unknown_option" else e.code or "eos_malformed"; return r
    return {"keep": [L[i][0] for i in K], "removed": [{"row": L[i][0], "reason": T[i], "title": L[i][1].get("title", ""), "text": L[i][1]["text"]} for i in sorted(T)], "cleaned": c.get("topic_check") in ("read", "read_in_part", "restored", "not_requested"), "error": "" if c.get("topic_check") != "not_read" else "topic_not_read"}


def removed_in_chat(p: dict, n: int) -> str:
    """One line with the count, then what was taken out and why (six at most)."""
    M = REASONS
    if not p["removed"]: return ""
    brief = lambda s, k: view._md(re.sub(r"!?\[[^\]]*\]\([^)]*\)", "", " ".join(s.split()))[:k])
    return "🧹 " + M["t"].format(len(p["removed"]), n) + ".\n\n" + "\n".join(f"- {M.get(x['reason'], x['reason'])}: {brief(x['title'], 60)} — {brief(x['text'], 90)}…" for x in p["removed"][:6])


def publish(storage, v: dict, address: str, origin: str, days: int = DAYS) -> Tuple[str, str]:
    """Saves the view for the pages and returns (identifier, link). From the flow it is saved only if the address of the pages is set."""
    u = (address or "").strip().rstrip("/"); u = u if u.startswith(("http://", "https://")) else ""
    if not u and origin != "lab": return "", ""
    i = security.new_id(); archive.Archive(storage).save(i, v, int(time.time()) + days * 86400, origin)
    return i, f"{u}/ui/panel#{i}" if u else ""


def evaluate_and_show(eos: EosClient, body: dict) -> dict:
    e, av = evaluate(eos, body); v = view.build(e, body["question"], body["documents"], body.get("answer", "")); v["warnings"] += av; return v


def stopped(v: dict) -> bool:
    """A sentence was blocked, or holds for another source: the answer is to be written again."""
    return v["action"] != view.NOT_VERIFIED and (v["counts"]["blocked"] > 0 or any(f.get("other_source") for f in v["sentences"]))


def with_searches(v: dict, ctx: dict | None) -> dict:
    """The judgement comes without searches: beside it go the ones EOS wrote for the question before the answer (`ctx`, from context_outcome), when the passages are not enough."""
    if v["action"] != view.NOT_VERIFIED and v["sufficiency"]["state"] != "sufficient": v.update({x: v[x] or (ctx or {}).get(x, []) for x in ("missing", "searches")})
    return v


INJECTIONS = ("injected_instruction", "injected_instruction_suspect")


def context_outcome(val: Outcome, warnings: List[str], before: Outcome) -> dict:
    """Joins the evaluation without an answer and the check "before the answer". `enough` is true only if EOS says so."""
    v = val.payload if val.ok else {}; suf = v.get("sufficiency") if isinstance(v.get("sufficiency"), dict) else {}
    vs = view.build(val, "", [], "")
    pr = before.payload.get("properties", {}) if before.ok else {}; cleaned = pr.get("clean") if isinstance(pr.get("clean"), dict) else {}
    inie = [x for x in (cleaned.get("evidence") or []) if isinstance(x, dict) and x.get("check") in INJECTIONS]
    return {"enough": val.ok and suf.get("status") == "sufficient", "action": vs["action"], "missing": vs["missing"], "searches": vs["searches"], "hidden_instructions": bool(inie),
            "suspects": sorted({x["passage"] for x in inie if isinstance(x.get("passage"), int)}), "excerpts": [str(x.get("excerpt") or "")[:300] for x in inie], "instructions_checked": before.ok,
            "to_fix": (before.payload.get("summary") or {}).get("to_fix", []) if before.ok else [], "decision_before": before.payload["decision"].get("v2_action", "") if before.ok else "", "warnings": warnings}


SENTENCES = {"no": "I cannot give a verified answer with the available sources.", "only": "This answers only a part of the question.", "exception_left": "This answer leaves out an exception.", "leaves_out": "Left out:", "stays": "Not answered:", "part": "I report only what the sources support:", "nv": "This answer was not verified: EOS gave no judgement.",
                "corr": "These sentences of the previous answer do not hold. Rewrite the answer using only the sources and correct them:", "source": "the source says", "graph": "More passages of the same documents: they are sources, use them if they answer the question."}


def gaps(v: dict) -> str:
    """What the sources do not say, in the words of EOS. It goes with every answer, even an accepted one."""
    return "".join("\n\nℹ️ " + x for x in v.get("not_in_sources") or [])


def deliver(v: dict) -> str:
    """The text to give to the user. The whole answer goes through only if EOS accepts it without reservations."""
    F = SENTENCES
    if v["clean"]: return v["answer"] + gaps(v)
    if v["limited"]: return "⚠️ " + view.T["old_version"] + "\n\n" + v["answer"] + gaps(v)
    if v["action"] == view.NOT_VERIFIED: return "⚠️ " + F["nv"] + "\n\n" + v["answer"]
    stays = "\n\n" + F["stays"] + "".join("\n- " + x for x in v["unanswered"]) if v["unanswered"] else ""; stays += gaps(v)
    if v["action"] == "ACCEPT" and v["not_deliverable"] and set(v["not_deliverable"]) <= {"question_part_unanswered", "exception_left_out"}:      # every sentence holds, but something is missing
        leaves_out = [f["exception"] for f in v["sentences"] if f["exception"]]
        return "⚠️ " + F["only" if v["unanswered"] else "exception_left"] + "\n\n" + v["answer"] + ("\n\n" + F["leaves_out"] + "".join("\n- " + x for x in leaves_out) if leaves_out else "") + stays
    return F["part"] + "\n\n" + v["safe_answer"] + stays if v["safe_answer"].strip() else F["no"] + ("\n\n" + "\n".join("- " + x for x in v["missing"][:5]) if v["missing"] else "") + gaps(v)


def from_graph(eos: EosClient, app: str, sentences: List[str], question: str, docs: List[dict], as_of: str = "", n: int = 8) -> List[dict]:
    """The passages of the whole documents closest to what is missing or does not hold, in the form of the passages. It is a search: then EOS reads them like any other source."""
    S = [x.strip()[:4000] for x in dict.fromkeys(sentences) if x and x.strip()][:20]
    if not S: return []
    ids = [i for i in dict.fromkeys(str((d.get("source") or {}).get("id") or "")[:256] for d in docs) if i][:100]
    r = eos.call("POST", "/v2/knowledge/facts", {"application": app, "statements": S, "question": question[:20000], "documents": ids, "as_of": _day(as_of), "limit": n}, timeout=20)
    return [{"content": x["text"], "title": x.get("title") or "", "metadata": {"source_id": x["document"], "document_name": x.get("title") or "", "_source": "eos_graph"}} for x in r.payload.get("data") or [] if isinstance(x, dict) and x.get("text")] if r.ok else []      # EOS before 1.6 or an empty graph: go on without


def passages_as_text(G: List[dict]) -> str:
    return "" if not G else SENTENCES["graph"] + "\n" + "\n".join(f"- [{g['title']}] {' '.join(g['content'].split())[:1200]}" for g in G[:6])


def corrections(v: dict) -> str:
    F = SENTENCES; r = [f"- «{f['text']}»" + (f" ({F['source']}: «{f['citations'][0]['text'][:400]}»)" if f["citations"] and f["citations"][0]["text"] else "") + (f" ({f['suggestion']})" if f.get("suggestion") else "") for f in v["sentences"] if f["state"] == "blocked"] + [f"- «{f['text']}» ({f['other_source']})" + (f" ({f['suggestion']})" if f.get("suggestion") else "") for f in v["sentences"] if f.get("other_source")]
    return F["corr"] + "\n" + "\n".join(r) if r else ""
