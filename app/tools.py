"""The same five tools as the Dify plugin, for the RAGFlow agents: through MCP or with the HTTP node ("Invoke")."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor

from eos_core import online, registry, service, view
from eos_core.client import Outcome
from eos_core.documents import read_documents
from eos_core.release import newer_release

from .conversation import online_in_chat
from .prompt import passages, without_citations

WHAT = {"conflicts", "proposals", "history", "debt", "receipt"}


def _documents(cfg, x) -> list:
    """A list of passages, the JSON of Retrieval ("json"/"chunks") or the text "formalized_content"."""
    if isinstance(x, str) and x.lstrip().startswith(("[ID:", "\nID:", "ID:")): x = passages(x)[1]
    elif isinstance(x, (list, dict)):
        x = x.get("chunks", x) if isinstance(x, dict) else x
        if isinstance(x, list): x = [({**d, "title": d.get("title") or d.get("document_name") or d.get("docnm_kwd") or ""} if isinstance(d, dict) else d) for d in x]
    return read_documents(x)


def _graph(cfg, e, docs) -> list:
    w = cfg.job(e)
    return registry.wait_for(w, [(d.get("source") or {}).get("id") for d in docs]) if w else ["plugin:graph_from_passages_only:ragflow_key_missing"]


def check_context(cfg, p: dict) -> dict:
    q, e = str(p.get("question") or ""), cfg.eos(); docs = _documents(cfg, p.get("documents")); av = _graph(cfg, e, docs); before = Outcome(False, code="not_run")
    if not docs: val = Outcome(True, 200, {"object": "eos.evaluation", "recommendation": {"action": "RETRIEVE", "reason": "no_documents", "flagged": True, "status": "OK"}, "sufficiency": {"status": "insufficient"}})
    else:
        with ThreadPoolExecutor(2) as ex:
            f = ex.submit(service.check, e, q, docs, str(p.get("instructions") or ""), str(p.get("as_of") or "")); val, a = service.evaluate(e, service.evaluation_body(q, docs, app=cfg.app, as_of=str(p.get("as_of") or ""))); before = f.result(); av += a
    r = service.context_outcome(val, av, before)
    G = service.from_graph(e, cfg.app, r["missing"][:6] + r["searches"][:4] + [q], q, docs, str(p.get("as_of") or ""), 10) if val.ok and docs and not r["enough"] else []
    P = service.clean_up(e, q, docs + G, str(p.get("as_of") or "")); keep, n = set(P["keep"]), len(docs)
    if P["error"]: av.append("plugin:context_not_cleaned:" + P["error"])
    return {"documents": [{"title": d.get("title", ""), "content": d.get("text") or d.get("content") or ""} for i, d in enumerate(docs + G) if i in keep], "removed": [{"title": x["title"], "content": x["text"], "reason": x["reason"]} for x in P["removed"]], "context_cleaned": P["cleaned"], "enough": r["enough"], "action": r["action"], "missing": r["missing"], "searches": r["searches"], "hidden_instructions": r["hidden_instructions"], "suspect_documents": r["suspects"],
            "graph_passages": [d for i, d in enumerate(G, n) if i in keep], "warnings": av, "verified": val.ok, "error": val.code}


def verify_answer(cfg, p: dict) -> dict:
    q, a = str(p.get("question") or ""), without_citations(str(p.get("answer") or ""))
    e = cfg.eos(); docs = _documents(cfg, p.get("documents")); av = _graph(cfg, e, docs)
    try: round = int(float(p.get("round") or 0))
    except (TypeError, ValueError): round = 0
    ground = str(p.get("think_deeper")).lower() in ("true", "1", "on", "yes")
    v = service.evaluate_and_show(e, service.evaluation_body(q, docs, a, app=cfg.app, as_of=str(p.get("as_of") or ""), case_id=str(p.get("case_id") or ""), round=round, deep_read=ground)) if a else view.build(Outcome(False, code="answer_required", message="The answer is empty."), q, docs, a)
    v["warnings"] += av
    n = v["counts"]; ok = v["action"] != view.NOT_VERIFIED
    redo = ok and (n["blocked"] > 0 or v["action"] == "REGENERATE" or any(f.get("other_source") for f in v["sentences"]))
    if cfg.online_result(str(p.get("online_check")).lower() in ("true", "1", "on", "yes")) and a:          # after the judgement, which does not change
        v["online_result"] = online.postponed() if redo and round == 0 else online.ask(e, q, a)
    line = online_in_chat(v)
    try: _, u = service.publish(cfg.memory, v, cfg.pages, "stream", cfg.days)
    except Exception as x: u = ""; v["warnings"].append(f"plugin:panel_not_saved:{type(x).__name__}")          # noqa: BLE001
    return {"action": v["action"], "deliverable": v["clean"], "supported": n["verified"], "blocked": n["blocked"], "not_verified": n["unverified"],
            "rewrite": redo, "corrections": service.corrections(v), "corrected_prompt": v["corrected_prompt"],
            "answer_to_deliver": service.deliver(v), "safe_answer": v["safe_answer"], "report": "\n\n".join(x for x in (view.state(v), view.report(v, u), line) if x), "panel": u, "online_check": line,
            "evaluation_id": v["evaluation_id"], "receipt_id": v["receipt_id"], "warnings": v["warnings"], "verified": ok, "error": "" if ok else v["reason"]}


def correct_prompt(cfg, p: dict) -> dict:
    m, docs = str(p.get("prompt_template") or ""), _documents(cfg, p.get("documents"))
    if m.count("{{CONTEXT}}") != 1: r = Outcome(False, code="invalid_template", message="The prompt must contain {{CONTEXT}} exactly once.")
    elif not docs: r = Outcome(False, code="no_documents", message="No documents.")
    else: r = cfg.eos().correct({"prompt_template": m, "context": [{k: d[k] for k in ("text", "title", "label") if k in d} for d in docs], "answer": str(p.get("answer") or "")})
    if r.ok and not isinstance(r.payload.get("corrected_prompt"), str): r = Outcome(False, r.state, code="eos_malformed", message="EOS reply without a corrected prompt")
    return {"corrected_prompt": r.payload["corrected_prompt"] if r.ok else m, "modified": r.ok and r.payload.get("modified") is True, "verified": r.ok, "error": r.code}


def memory_and_receipts(cfg, p: dict) -> dict:
    what, e = str(p.get("what") or "conflicts"), cfg.eos()
    if what not in WHAT: return {"error": "unknown_request", "verified": False}
    if what == "receipt":
        i = str(p.get("evaluation_id") or "").strip(); r = e.evaluation_id(i) if i else Outcome(False, code="evaluation_required", message="The evaluation ID is required.")
        if not r.ok or not isinstance(r.payload.get("receipt"), dict): return {"error": r.code or "eos_malformed", "verified": False}
        k = e.verify_receipt(r.payload["receipt"])
        return {"receipt": r.payload, "intact": k.ok and k.payload.get("hash_valid") is True, "valid_signature": k.ok and k.payload.get("signature_valid") is True, "notes": "A valid receipt proves that the record has not changed, not that it is true.", "verified": True, "error": k.code}
    r = e.knowledge_section({"history": "commits"}.get(what, what), cfg.app)
    el = [x for x in ((r.payload.get("reviews") if what == "debt" else r.payload.get("data")) or []) if isinstance(x, dict)] if r.ok else []
    return {"count": len(el), "items": el[:50], "verified": r.ok, "error": r.code}


def eos_status(cfg, p: dict) -> dict:
    e = cfg.eos(); a, c = e.ready(), e.capabilities(); d = c.payload if c.ok else {}; mod = d.get("modules") if isinstance(d.get("modules"), dict) else {}
    return {"ready": a.ok, "memory": d.get("memory") is True, "archive": d.get("store") is True, "modules": sorted(k for k, m in mod.items() if isinstance(m, dict) and m.get("present") and m.get("default") != "off"), "verified": a.ok and c.ok, "error": c.code or a.code, "update": newer_release("ragflow")}


_S, _D = {"type": "string"}, {"type": "string", "description": "Retrieved passages: the formalized_content of Retrieval, or a JSON list of chunks."}
TOOLS = {
    "check_context": (check_context, "Ask EOS whether the retrieved passages are enough to answer, what is missing and whether they contain hidden instructions.", {"question": _S, "documents": _D, "instructions": _S, "as_of": _S}, ["question", "documents"]),
    "verify_answer": (verify_answer, "Check an answer against its sources, sentence by sentence. Treat it as verified only when deliverable is true.", {"question": _S, "answer": _S, "documents": _D, "think_deeper": {"type": "boolean"}, "online_check": {"type": "boolean", "description": "Also look up references and sentences on the web (never sends the documents)."}, "case_id": _S, "round": {"type": "integer"}, "as_of": _S}, ["question", "answer", "documents"]),
    "correct_prompt": (correct_prompt, "Correct a prompt that contains {{CONTEXT}} once.", {"prompt_template": _S, "documents": _D, "answer": _S}, ["prompt_template", "documents"]),
    "memory_and_receipts": (memory_and_receipts, "Read conflicts, proposals, history, pending reviews, or a signed receipt.", {"what": {"type": "string", "enum": sorted(WHAT)}, "evaluation_id": _S}, []),
    "eos_status": (eos_status, "Is EOS ready, and which modules are on. `update` is the number of a newer version of the plugin, if there is one.", {}, []),
}


def call(cfg, name: str, p: dict) -> dict:
    """Never an exception towards the agent: an error is "not verified"."""
    try: return TOOLS[name][0](cfg, p)
    except ValueError as x: return {"verified": False, "action": view.NOT_VERIFIED, "deliverable": False, "error": "invalid_input", "message": str(x)}
    except Exception as x: return {"verified": False, "action": view.NOT_VERIFIED, "deliverable": False, "error": "plugin_error", "message": type(x).__name__}                    # noqa: BLE001
