"""A RAGFlow answer from beginning to end, like the Dify flow: context → more passages if needed → model → check → at most one
rewrite → new check → text for the chat. The judgement is all EOS; the model only writes."""
from __future__ import annotations
import logging, re, uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, List

from eos_core import online, registry, service, view
from eos_core.client import Outcome
from eos_core.documents import read_documents

from . import choice
from .prompt import passages, with_passages, with_citations, clean_up, without_passages, without_citations, without_reports, text

log = logging.getLogger("eos")
# beginning of the system prompt of the second "cite" call of the agents (internal/agent/component/prompts/citation.go:52)
CITE = "You are an agent for adding correct citations"
THOUGHT = re.compile(r"<think>.*?</think>", re.S)
REWRITE = """{question}

A checker compared your previous answer with the sources and stopped some sentences.

Previous answer:
{draft}

{corrections}

{prompt}

Write the final answer in at most 5 sentences. Keep only what the sources state. If the sources do not contain part of the answer, say which part is missing."""
T = {"hidden": "⚠️ **Hidden instructions found in the documents** (passages {})", "before": "What EOS corrected in the first draft", "error": "Not verified: the EOS plugin failed ({})."}


def _enrich(docs: List[dict], rf) -> List[dict]:
    """From the name of the document (the only thing in the prompt) to the identifier, the dates and the datasets known from reading RAGFlow."""
    for d in docs:
        x = (rf.known.get(d["title"]) if rf else None) or {}
        m = d.setdefault("metadata", {}); m["doc_metadata"] = {**x.get("meta", {}), **m.get("doc_metadata", {})}
        if d.get("title") and "source_id" not in m: m.update(document_name=d["title"], source_id=x.get("id") or d["title"])
    return docs


def _names(rf, q: str, raw: List[dict]) -> None:
    """The Agent node sends the passages without the name of the document: it is found again by repeating the search in the datasets and comparing the text."""
    without = {d["content"].strip(): d for d in raw if not d.get("title")}
    for b in sorted({b for x in rf.known.values() for b in x["bases"]})[:10] if without else ():
        try: r = rf.ask("POST", "retrieval", json={"question": q, "dataset_ids": [b], "page_size": 30})
        except Exception as x: log.warning("document names not found: %s", type(x).__name__); continue          # noqa: BLE001 - they stay without a name
        for c in (r or {}).get("chunks", []):
            if d := without.get(str(c.get("content") or c.get("content_with_weight") or "").strip()):
                d["title"] = c.get("document_keyword") or c.get("docnm_kwd") or c.get("document_name") or ""


def _from_graph(e, cfg, sentences: List[str], q: str, docs: List[dict], rf) -> List[dict]:
    """Passages from the graph, only from documents in the same datasets as the passages retrieved (EOS keeps one graph per application)."""
    known = rf.known if rf else {}
    bases = {b for d in docs for b in known.get(d.get("title", ""), {}).get("bases", ())}
    allowed = {x["id"] for x in known.values() if x["bases"] & bases} | {(d.get("source") or {}).get("id") for d in docs}
    return [g for g in service.from_graph(e, cfg.app, sentences, q, docs, "", 10) if g["metadata"]["source_id"] in allowed]


def _other_one_searched(rf, searches: List[str], docs: List[dict]) -> List[dict]:
    """The second search with the questions proposed by EOS, in the same datasets."""
    bases = sorted({b for d in docs for b in (rf.known.get(d.get("title", ""), {}).get("bases", ()) if rf else ())})
    if not bases or not searches: return []
    try: r = rf.ask("POST", "retrieval", json={"question": " ".join(searches[:2]), "dataset_ids": bases, "page_size": 4})
    except Exception as x: log.warning("second search failed: %s", type(x).__name__); return []               # noqa: BLE001 - go on without
    return [{"content": c.get("content") or c.get("content_with_weight") or "", "title": c.get("document_keyword") or c.get("docnm_kwd") or c.get("document_name") or "", "metadata": {"doc_metadata": {}}}
            for c in (r or {}).get("chunks", [])[:4]]


def _joined(*lists: List[dict], maximum: int = 18) -> List[dict]:
    seen, out = set(), []
    for d in (x for L in lists for x in L):
        if d["text"] not in seen: seen.add(d["text"]); out.append(d)
    return out[:maximum]


def make_link(label: str, url: str) -> str:
    """A link to a source in the markdown of the chat; an address that would break it stays plain text."""
    return f"[{label}](<{url}>)" if url and not set(url) & set("<> \n\\") else label


def online_in_chat(v: dict) -> str:
    return online.in_chat(v["online_result"], view._md, make_link) if v.get("online_result") else ""


def reply(cfg, body: dict, llm: Callable[[list], dict]) -> dict:
    """`llm(messages)` returns the message of the model. Returns the message to give to RAGFlow."""
    variant = body.get("model", "").partition("@")[2]
    msgs, q, written, earlier, questions = clean_up(body.get("messages") or [])
    system = next((text(m) for m in msgs if m.get("role") == "system"), "")
    if system.startswith(CITE):                                                     # the Agent node with "Cite" has the message rewritten by the model: it is given back as it is, already checked
        return {"role": "assistant", "content": next((text(m) for m in reversed(body["messages"]) if m.get("role") == "user"), "")}
    is_chat, raw = passages(system)
    if not is_chat or not q: return llm(without_reports(msgs))                                        # titles, keywords, connection tests: they go through as they are
    L = T
    model = {"off": "off", "deep": "deep", "online": "online", "deep-online": "both"}.get(variant, "on")
    mode = model if not cfg.chat_switch else written or choice.take(questions) or earlier or model
    ground, network = mode in ("deep", "both"), mode != "off" and cfg.online_result(mode in ("online", "both"))
    button = choice.link(cfg.pages, cfg.key, questions) if cfg.chat_switch else None

    def message(view_, *parts: str) -> dict:
        if parts: parts = (with_citations(parts[0], {"sentences": []}, []), *parts[1:])          # RAGFlow must not insert citations in the report
        if network and not view_.get("online_result"): view_ = {**view_, "online_result": True}       # the choice stays written in the status line
        return {"role": "assistant", "content": "\n\n".join(x for x in (view.state(view_, button, cfg.pages, cfg.online == "choose"), *parts) if x)}

    def not_verified_card(x: Exception) -> view: return view.build(Outcome(False, code="plugin_error", message=L["error"].format(type(x).__name__)), q, [], "")

    if mode == "off":                                                               # EOS is not called, nothing is recorded
        m = llm(msgs)
        return m if m.get("tool_calls") else message(view.is_off(q, ""), THOUGHT.sub("", text(m)).strip())
    rf, case_id = cfg.ragflow(), "rf-" + uuid.uuid4().hex
    try:
        e = cfg.eos(); w = cfg.job(e); warnings = []
        if w is None: warnings.append("plugin:graph_from_passages_only:ragflow_key_missing")
        docs = read_documents(_enrich(raw, rf))
        if w:
            _names(rf, q, raw); docs = read_documents(_enrich(raw, rf))
            warnings += registry.wait_for(w, [(d.get("source") or {}).get("id") for d in docs])
            docs = read_documents(_enrich(raw, rf))                        # now the names are known
        ctx, val, extra, added, G, removed = None, Outcome(False, code="no_documents"), "", [], [], ""
        if docs:
            with ThreadPoolExecutor(2) as ex:
                f = ex.submit(service.check, e, q, docs); val, av = service.evaluate(e, {**service.evaluation_body(q, docs, app=cfg.app), "modules": {"queries": "off"}}); before = f.result()
            ctx = service.context_outcome(val, av, before)
            if val.ok and not ctx["enough"]:                                          # passages from the graph (10). The new searches wait: they are written only if the draft does not hold
                G = _from_graph(e, cfg, ctx["missing"][:6] + [q], q, docs, rf)
                seen = {x["text"] for x in docs}
                added = [d for d in read_documents(G) if d["text"] not in seen]
            P = service.clean_up(e, q, raw + added)                            # the model receives only the passages that EOS keeps: those of RAGFlow and those added
            keep = set(P["keep"]); removed = service.removed_in_chat(P, len(raw) + len(added))
            if P["error"]: warnings.append("plugin:context_not_cleaned:" + P["error"])
            msgs = without_passages(msgs, {i for i in range(len(raw)) if i not in keep})
            added = [d for i, d in enumerate(added, len(raw)) if i in keep]; docs = read_documents([d for i, d in enumerate(raw) if i in keep])
            extra = service.passages_as_text([{"title": d.get("title", ""), "content": d["text"]} for d in added]) if added else ""
        everyone = _joined(added, docs, maximum=18)
    except Exception as x:                                                           # noqa: BLE001 - never "verified" if something breaks
        log.exception("context step failed"); m = llm(msgs)
        return m if m.get("tool_calls") else message(not_verified_card(x), THOUGHT.sub("", text(m)).strip(), "⚠️ " + L["error"].format(type(x).__name__))

    m = llm(with_passages(msgs, extra))
    if m.get("tool_calls"): return m
    draft = THOUGHT.sub("", text(m)).strip()
    try:
        def judges(answer: str, sources: List[dict], round: int) -> dict:
            clean = without_citations(answer)
            if not clean: return view.build(Outcome(False, code="answer_required", message="The answer is empty."), q, sources, clean)
            return service.with_searches(service.evaluate_and_show(e, service.evaluation_body(q, sources, clean, app=cfg.app, case_id=case_id, round=round, deep_read=ground)), ctx)

        def save(v: dict) -> str:
            try: return service.publish(cfg.memory, v, cfg.pages, "stream", cfg.days)[1]
            except Exception as x: v["warnings"].append(f"plugin:panel_not_saved:{type(x).__name__}"); return ""       # noqa: BLE001 - the judgement holds even without a panel

        v = judges(draft, everyone, 0); v["warnings"] += warnings; first, told = None, ""
        short = bool(ctx) and v["action"] not in ("ACCEPT", view.NOT_VERIFIED) and v["sufficiency"]["state"] != "sufficient"
        redo = service.stopped(v) or v["action"] == "REGENERATE" or short
        if redo:
            found = []
            if short:                                                               # now the searches are used: EOS writes them, RAGFlow runs them, the rewrite has what they find
                w2, _ = service.evaluate(e, service.evaluation_body(q, docs, app=cfg.app)); c = service.context_outcome(w2, [], Outcome(False)); ctx.update({x: ctx[x] or c[x] for x in ("missing", "searches")})
                seen = {x["text"] for x in everyone}; S = [d for d in _other_one_searched(rf, ctx["searches"], docs) if d["content"] not in seen]
                if S: P = service.clean_up(e, q, S); found = [] if P["error"] else [S[i] for i in P["keep"]]
            G2 = found + _from_graph(e, cfg, [f["text"] for f in v["sentences"] if f["state"] == "blocked" or f.get("other_source")][:10] + (v["missing"] or ctx["missing"] if ctx else [])[:5] + (ctx["searches"][:4] if ctx else []) + [q], q, everyone, rf)
            k = "\n\n".join(x for x in (service.corrections(v), service.passages_as_text(G2)) if x)
            second_pass = llm(with_passages(msgs, extra) + [{"role": "assistant", "content": draft}, {"role": "user", "content": REWRITE.format(question=q, draft=draft, corrections=k, prompt=v["corrected_prompt"])}])
            fresh = THOUGHT.sub("", text(second_pass)).strip()
            if fresh:
                if network: v["online_result"] = online.postponed()                        # in the panel of the draft: only the final answer is searched on the web
                save(v); first, told, draft = v, view.sent_prompt(k, v["corrected_prompt"]), fresh
                v = judges(fresh, _joined(everyone, read_documents(_enrich(G2, rf if found else None)), maximum=24), 1); v["warnings"] += warnings
        final = without_citations(draft)
        if network and final: v["online_result"] = online.ask(e, q, final)            # after the judgement on the documents, which does not change; never the documents
        u = save(v)

        deliver = draft + service.gaps(v) if v["clean"] else service.deliver(v)
        deliver = with_citations(deliver, v, raw)
        sufficiency = ""
        if ctx:
            suff = "\n\n".join(x for x in (view.sufficiency_line({**view.build(val, q, [], ""), "not_in_sources": v["not_in_sources"]}), view.T["added"].format(len(G)) if G else "", removed,
                                            view.search_buttons(ctx["searches"], cfg.pages) if not ctx["enough"] else "",
                                            L["hidden"].format(", ".join(str(i + 1) for i in ctx["suspects"])) if ctx["hidden_instructions"] else "") if x)
            sufficiency = f"---\n\n**{view.T['enough_t']}**\n\n{suff}"
        summary = "---\n\n" + "\n\n".join(x for x in (view.report(v, u, cfg.pages), online_in_chat(v)) if x)
        fixed = f"---\n\n**{L['before']}**\n\n" + "\n\n".join(x for x in (view.highlighted(first), told) if x) if first else ""
        return message(v, deliver, sufficiency, fixed, summary)                # order of "Answer" / "Answer after one rewrite" in Dify
    except Exception as x:                                                           # noqa: BLE001
        log.exception("verification failed")
        return message(not_verified_card(x), draft, "⚠️ " + L["error"].format(type(x).__name__))
