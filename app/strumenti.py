"""Gli stessi cinque strumenti della plugin di Dify, per gli agenti di RAGFlow: via MCP o con il nodo HTTP («Invoke»)."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor

from eos_core import in_rete, registro, servizio, vista
from eos_core.client import Esito
from eos_core.documenti import leggi_documenti

from .conversazione import rete_in_chat
from .prompt import brani, senza_citazioni

COSA = {"conflicts", "proposals", "history", "debt", "receipt"}


def _documenti(imp, x) -> list:
    """Lista di brani, JSON di Retrieval («json»/«chunks») oppure il testo «formalized_content»."""
    if isinstance(x, str) and x.lstrip().startswith(("[ID:", "\nID:", "ID:")): x = brani(x)[1]
    elif isinstance(x, (list, dict)):
        x = x.get("chunks", x) if isinstance(x, dict) else x
        if isinstance(x, list): x = [({**d, "title": d.get("title") or d.get("document_name") or d.get("docnm_kwd") or ""} if isinstance(d, dict) else d) for d in x]
    return leggi_documenti(x)


def _grafo(imp, e, docs) -> list:
    w = imp.lavoro(e)
    return registro.aspetta(w, [(d.get("source") or {}).get("id") for d in docs]) if w else ["plugin:grafo_solo_dai_brani:manca_la_chiave_di_ragflow"]


def check_context(imp, p: dict) -> dict:
    q, e = str(p.get("question") or ""), imp.eos(); docs = _documenti(imp, p.get("documents")); av = _grafo(imp, e, docs); prima = Esito(False, codice="not_run")
    if not docs: val = Esito(True, 200, {"object": "eos.evaluation", "recommendation": {"action": "RETRIEVE", "reason": "no_documents", "flagged": True, "status": "OK"}, "sufficiency": {"status": "insufficient"}})
    else:
        with ThreadPoolExecutor(2) as ex:
            f = ex.submit(servizio.controlla, e, q, docs, str(p.get("instructions") or ""), str(p.get("as_of") or "")); val, a = servizio.valuta(e, servizio.corpo_valuta(q, docs, app=imp.app, as_of=str(p.get("as_of") or ""))); prima = f.result(); av += a
    r = servizio.esito_contesto(val, av, prima)
    G = servizio.dal_grafo(e, imp.app, r["mancanti"][:6] + r["ricerche"][:4] + [q], q, docs, str(p.get("as_of") or ""), 10) if val.ok and docs and not r["basta"] else []
    P = servizio.pulisci(e, q, docs + G, str(p.get("as_of") or "")); tieni, n = set(P["tieni"]), len(docs)
    if P["errore"]: av.append("plugin:contesto_non_pulito:" + P["errore"])
    return {"documents": [{"title": d.get("title", ""), "content": d.get("text") or d.get("content") or ""} for i, d in enumerate(docs + G) if i in tieni], "removed": [{"title": x["titolo"], "content": x["testo"], "reason": x["motivo"]} for x in P["tolti"]], "context_cleaned": P["pulito"], "enough": r["basta"], "action": r["azione"], "missing": r["mancanti"], "searches": r["ricerche"], "hidden_instructions": r["istruzioni_nascoste"], "suspect_documents": r["sospetti"],
            "graph_passages": [d for i, d in enumerate(G, n) if i in tieni], "warnings": av, "verified": val.ok, "error": val.codice}


def verify_answer(imp, p: dict) -> dict:
    q, a, lingua = str(p.get("question") or ""), senza_citazioni(str(p.get("answer") or "")), imp.lingua
    e = imp.eos(); docs = _documenti(imp, p.get("documents")); av = _grafo(imp, e, docs)
    try: giro = int(float(p.get("round") or 0))
    except (TypeError, ValueError): giro = 0
    fondo = str(p.get("think_deeper")).lower() in ("true", "1", "on", "yes")
    v = servizio.valuta_e_mostra(e, servizio.corpo_valuta(q, docs, a, app=imp.app, as_of=str(p.get("as_of") or ""), caso=str(p.get("case_id") or ""), giro=giro, a_fondo=fondo)) if a else vista.costruisci(Esito(False, codice="answer_required", messaggio="The answer is empty."), q, docs, a)
    v["avvisi"] += av
    n = v["conteggi"]; ok = v["azione"] != vista.NON_VERIFICATO
    rifare = ok and (n["blocked"] > 0 or v["azione"] == "REGENERATE" or any(f.get("altra_fonte") for f in v["frasi"]))
    if imp.in_rete(str(p.get("online_check")).lower() in ("true", "1", "on", "yes")) and a:          # dopo il giudizio, che non cambia
        v["in_rete"] = in_rete.rimandato() if rifare and giro == 0 else in_rete.chiedi(e, q, a)
    linea = rete_in_chat(v, lingua)
    try: _, u = servizio.pubblica(imp.memoria, v, imp.pagine, "flusso", imp.giorni)
    except Exception as x: u = ""; v["avvisi"].append(f"plugin:pannello_non_salvato:{type(x).__name__}")          # noqa: BLE001
    return {"action": v["azione"], "deliverable": v["pulita"], "supported": n["verified"], "blocked": n["blocked"], "not_verified": n["unverified"],
            "rewrite": rifare, "corrections": servizio.correzioni(v, lingua), "corrected_prompt": v["prompt_corretto"],
            "answer_to_deliver": servizio.consegna(v, lingua), "safe_answer": v["risposta_sicura"], "report": "\n\n".join(x for x in (vista.stato(v, lingua), vista.riepilogo(v, lingua, u), linea) if x), "panel": u, "online_check": linea,
            "evaluation_id": v["valutazione"], "receipt_id": v["ricevuta"], "warnings": v["avvisi"], "verified": ok, "error": "" if ok else v["motivo"]}


def correct_prompt(imp, p: dict) -> dict:
    m, docs = str(p.get("prompt_template") or ""), _documenti(imp, p.get("documents"))
    if m.count("{{CONTEXT}}") != 1: r = Esito(False, codice="invalid_template", messaggio="The prompt must contain {{CONTEXT}} exactly once.")
    elif not docs: r = Esito(False, codice="no_documents", messaggio="No documents.")
    else: r = imp.eos().correggi({"prompt_template": m, "context": [{k: d[k] for k in ("text", "title", "label") if k in d} for d in docs], "answer": str(p.get("answer") or "")})
    if r.ok and not isinstance(r.dati.get("corrected_prompt"), str): r = Esito(False, r.stato, codice="eos_malformed", messaggio="EOS reply without a corrected prompt")
    return {"corrected_prompt": r.dati["corrected_prompt"] if r.ok else m, "modified": r.ok and r.dati.get("modified") is True, "verified": r.ok, "error": r.codice}


def memory_and_receipts(imp, p: dict) -> dict:
    cosa, e = str(p.get("what") or "conflicts"), imp.eos()
    if cosa not in COSA: return {"error": "unknown_request", "verified": False}
    if cosa == "receipt":
        i = str(p.get("evaluation_id") or "").strip(); r = e.valutazione(i) if i else Esito(False, codice="evaluation_required", messaggio="The evaluation ID is required.")
        if not r.ok or not isinstance(r.dati.get("receipt"), dict): return {"error": r.codice or "eos_malformed", "verified": False}
        k = e.verifica_ricevuta(r.dati["receipt"])
        return {"receipt": r.dati, "intact": k.ok and k.dati.get("hash_valid") is True, "valid_signature": k.ok and k.dati.get("signature_valid") is True, "note": "A valid receipt proves that the record has not changed, not that it is true.", "verified": True, "error": k.codice}
    r = e.conoscenza({"history": "commits"}.get(cosa, cosa), imp.app)
    el = [x for x in ((r.dati.get("reviews") if cosa == "debt" else r.dati.get("data")) or []) if isinstance(x, dict)] if r.ok else []
    return {"count": len(el), "items": el[:50], "verified": r.ok, "error": r.codice}


def eos_status(imp, p: dict) -> dict:
    e = imp.eos(); a, c = e.pronto(), e.capacita(); d = c.dati if c.ok else {}; mod = d.get("modules") if isinstance(d.get("modules"), dict) else {}
    return {"ready": a.ok, "memory": d.get("memory") is True, "archive": d.get("store") is True, "modules": sorted(k for k, m in mod.items() if isinstance(m, dict) and m.get("present") and m.get("default") != "off"), "verified": a.ok and c.ok, "error": c.codice or a.codice}


_S, _D = {"type": "string"}, {"type": "string", "description": "Retrieved passages: the formalized_content of Retrieval, or a JSON list of chunks."}
STRUMENTI = {
    "check_context": (check_context, "Ask EOS whether the retrieved passages are enough to answer, what is missing and whether they contain hidden instructions.", {"question": _S, "documents": _D, "instructions": _S, "as_of": _S}, ["question", "documents"]),
    "verify_answer": (verify_answer, "Check an answer against its sources, sentence by sentence. Treat it as verified only when deliverable is true.", {"question": _S, "answer": _S, "documents": _D, "think_deeper": {"type": "boolean"}, "online_check": {"type": "boolean", "description": "Also look up references and sentences on the web (never sends the documents)."}, "case_id": _S, "round": {"type": "integer"}, "as_of": _S}, ["question", "answer", "documents"]),
    "correct_prompt": (correct_prompt, "Correct a prompt that contains {{CONTEXT}} once.", {"prompt_template": _S, "documents": _D, "answer": _S}, ["prompt_template", "documents"]),
    "memory_and_receipts": (memory_and_receipts, "Read conflicts, proposals, history, pending reviews, or a signed receipt.", {"what": {"type": "string", "enum": sorted(COSA)}, "evaluation_id": _S}, []),
    "eos_status": (eos_status, "Is EOS ready, and which modules are on.", {}, []),
}


def chiama(imp, nome: str, p: dict) -> dict:
    """Mai un'eccezione verso l'agente: un errore è «non verificato»."""
    try: return STRUMENTI[nome][0](imp, p)
    except ValueError as x: return {"verified": False, "action": vista.NON_VERIFICATO, "deliverable": False, "error": "invalid_input", "message": str(x)}
    except Exception as x: return {"verified": False, "action": vista.NON_VERIFICATO, "deliverable": False, "error": "plugin_error", "message": type(x).__name__}                    # noqa: BLE001
