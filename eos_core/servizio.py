"""Le richieste a EOS, uguali per strumenti e pagine: così la pagina mostra ciò che EOS restituisce per la stessa richiesta."""
from __future__ import annotations
import re, time
from typing import List, Optional, Tuple
from . import archivio, sicurezza, vista
from .client import EosClient, Esito
from .documenti import MAX_DOCUMENTI, DocumentiNonValidi, data_ymd, leggi_documenti, per_prima

RE_APP = re.compile(r"^[a-z0-9._-]{1,64}$")
GIORNI = 30


def applicazione(x: Optional[str]) -> str:
    a = (x or "").strip().lower(); return a if RE_APP.match(a) else "ragflow"


def oggi() -> str: return time.strftime("%Y-%m-%d", time.gmtime())


def _giorno(x: str) -> str: return data_ymd(x) or str(x or "").strip()[:40] or oggi()              # una data scritta male arriva a EOS, che la rifiuta: mai «oggi» in silenzio


def corpo_valuta(domanda: str, docs: List[dict], risposta: str = "", *, app: str = "ragflow", memoria: bool = True, integrita: bool = True, as_of: str = "", caso: str = "", giro: int = 0, giri: int = 2, a_fondo: bool = False) -> dict:
    c: dict = {"question": domanda, "documents": docs, "output": {"detail": "full", "evidence": True}, "round": max(0, min(10, giro)), "max_rounds": max(0, min(10, giri))}
    if risposta.strip(): c["answer"] = risposta
    c["as_of"] = _giorno(as_of)                                                # senza data EOS non esclude le versioni scadute
    if re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", caso or ""): c["case_id"] = caso
    if not integrita: c["modules"] = {"integrity": "off"}                              # altrimenti automatico: chiesto «on» con un solo documento, EOS manda tutto in REVIEW (evaluation_unavailable)
    if memoria and risposta.strip(): c["reading"] = {"named_source": "graph", "question_scope": "on"}              # tre controlli per frase: G1V sulle fonti trovate, sui fatti del grafo, e insieme alla domanda (vera, ma per un altro caso?)
    if a_fondo and risposta.strip(): c["reading"] = {**c.get("reading", {}), "depth": "deep"}                       # «think deeper»: EOS rilegge le frasi accettate in più modi
    if memoria: c["knowledge"] = {"application": app, "mode": "private_stateful"}; c["receipt"] = {"return": True, "store": True}
    return c


def valuta(eos: EosClient, corpo: dict) -> Tuple[Esito, List[str]]:
    """Se l'operatore tiene spenta una parte facoltativa (integrità, memoria, ricevute) si richiede senza e lo si dichiara: mai in silenzio."""
    corpo, avvisi = dict(corpo), []
    if not corpo.get("documents"): return Esito(False, codice="no_documents", messaggio="No documents: without sources there is nothing to check against."), avvisi
    while True:
        e = eos.valuta(corpo)
        if e.stato == 400 and "depth" in corpo.get("reading", {}) and (e.param or "").startswith("reading"): corpo["reading"] = {k: x for k, x in corpo["reading"].items() if k != "depth"}; avvisi.append("plugin:think_deeper_non_disponibile"); continue       # EOS prima della 1.9
        if e.stato == 400 and "question_scope" in corpo.get("reading", {}) and (e.param or "").startswith("reading"): corpo["reading"] = {k: x for k, x in corpo["reading"].items() if k != "question_scope"}; avvisi.append("plugin:lettura_con_la_domanda_non_disponibile"); continue       # EOS prima della 1.8
        if e.stato == 400 and "reading" in corpo and (e.param or "").startswith("reading"): corpo.pop("reading"); avvisi.append("plugin:controllo_sul_grafo_non_disponibile"); continue       # EOS prima della 1.5
        if e.ok or e.stato != 400 or e.codice not in ("module_not_available", "store_disabled", "invalid_modules"): return e, avvisi
        for campo in ("receipt", "knowledge", "modules"):
            if campo in corpo and (e.param or campo).split(".")[0] == campo: corpo.pop(campo); avvisi.append(f"plugin:{campo}_non_disponibile"); break
        else: return e, avvisi


def controlla(eos: EosClient, domanda: str, docs: List[dict], istruzioni: str = "", as_of: str = "", secondi: float = 20) -> Esito:
    o: dict = {"injection_scan": True, "check_versions": True, "max_seconds": secondi}
    o["as_of"] = _giorno(as_of)
    c: dict = {"question": domanda, "passages": per_prima(docs), "options": o}
    if istruzioni.strip(): c["system_prompt"] = istruzioni
    return eos.prima(c)


MOTIVI = {"it": {"off_topic": "fuori tema", "duplicate": "ripetuto", "hidden_instruction": "istruzioni nascoste", "t": "EOS ha tolto {} brani su {} dal contesto"},
          "en": {"off_topic": "off topic", "duplicate": "repeated", "hidden_instruction": "hidden instructions", "t": "EOS took {} of {} passages out of the context"}}


def pulisci(eos: EosClient, domanda: str, righe: List[dict], as_of: str = "", secondi: float = 20) -> dict:
    """I brani da dare al modello, come sono arrivati: fuori i ripetuti e quelli con istruzioni nascoste. Decide solo EOS: se non risponde o non sa farlo restano tutti, e si dice."""
    r = {"tieni": list(range(len(righe))), "tolti": [], "pulito": False, "errore": ""}
    try: L = [(i, d[0]) for i, x in enumerate(righe) if (d := leggi_documenti([x]))]
    except DocumentiNonValidi as e: r["errore"] = str(e); return r
    if not L or not domanda.strip(): return r
    if len(L) > MAX_DOCUMENTI: r["errore"] = f"more than {MAX_DOCUMENTI} documents"; return r
    e = eos.prima({"question": domanda, "passages": per_prima([d for _, d in L]), "options": {"clean_context": True, "completion_queries": False, "injection_scan": True, "check_versions": False, "max_seconds": secondi, "as_of": _giorno(as_of)}})
    c = e.dati.get("clean_context") if e.ok else None; c = c if isinstance(c, dict) else {}; T = {x["passage"]: str(x.get("reason") or "") for x in c.get("removed") or [] if isinstance(x, dict) and type(x.get("passage")) is int}; K = c.get("kept")
    if not isinstance(K, list) or not all(type(i) is int for i in K) or sorted([*K, *T]) != list(range(len(L))): r["errore"] = "clean_context_not_available" if e.ok or e.codice == "unknown_option" else e.codice or "eos_malformed"; return r
    return {"tieni": [L[i][0] for i in K], "tolti": [{"riga": L[i][0], "motivo": T[i], "titolo": L[i][1].get("title", ""), "testo": L[i][1]["text"]} for i in sorted(T)], "pulito": c.get("topic_check") in ("read", "read_in_part", "restored", "not_requested"), "errore": "" if c.get("topic_check") != "not_read" else "topic_not_read"}


def tolti_in_chat(p: dict, n: int, lingua: str) -> str:
    """Una riga con il conto, poi che cosa e' uscito e perche' (al massimo sei)."""
    M = MOTIVI.get(lingua, MOTIVI["en"])
    if not p["tolti"]: return ""
    breve = lambda s, k: vista._md(re.sub(r"!?\[[^\]]*\]\([^)]*\)", "", " ".join(s.split()))[:k])
    return "🧹 " + M["t"].format(len(p["tolti"]), n) + ".\n\n" + "\n".join(f"- {M.get(x['motivo'], x['motivo'])}: {breve(x['titolo'], 60)} — {breve(x['testo'], 90)}…" for x in p["tolti"][:6])


def pubblica(storage, v: dict, indirizzo: str, origine: str, giorni: int = GIORNI) -> Tuple[str, str]:
    """Salva la vista per le pagine e torna (identificativo, collegamento). Dal flusso si salva solo se l'indirizzo delle pagine è impostato."""
    u = (indirizzo or "").strip().rstrip("/"); u = u if u.startswith(("http://", "https://")) else ""
    if not u and origine != "laboratorio": return "", ""
    i = sicurezza.nuovo_id(); archivio.Archivio(storage).salva(i, v, int(time.time()) + giorni * 86400, origine)
    return i, f"{u}/ui/pannello#{i}" if u else ""


def valuta_e_mostra(eos: EosClient, corpo: dict) -> dict:
    e, av = valuta(eos, corpo); v = vista.costruisci(e, corpo["question"], corpo["documents"], corpo.get("answer", "")); v["avvisi"] += av; return v


INIEZIONI = ("injected_instruction", "injected_instruction_suspect")


def esito_contesto(val: Esito, avvisi: List[str], prima: Esito) -> dict:
    """Unisce la valutazione senza risposta e il controllo «prima della risposta». `basta` è vero solo se EOS lo dice."""
    v = val.dati if val.ok else {}; suf = v.get("sufficiency") if isinstance(v.get("sufficiency"), dict) else {}
    vs = vista.costruisci(val, "", [], "")
    pr = prima.dati.get("properties", {}) if prima.ok else {}; pulito = pr.get("clean") if isinstance(pr.get("clean"), dict) else {}
    inie = [x for x in (pulito.get("evidence") or []) if isinstance(x, dict) and x.get("check") in INIEZIONI]
    return {"basta": val.ok and suf.get("status") == "sufficient", "azione": vs["azione"], "mancanti": vs["mancanti"], "ricerche": vs["ricerche"], "istruzioni_nascoste": bool(inie),
            "sospetti": sorted({x["passage"] for x in inie if isinstance(x.get("passage"), int)}), "estratti": [str(x.get("excerpt") or "")[:300] for x in inie], "controllo_istruzioni": prima.ok,
            "da_sistemare": (prima.dati.get("summary") or {}).get("to_fix", []) if prima.ok else [], "decisione_prima": prima.dati["decision"].get("v2_action", "") if prima.ok else "", "avvisi": avvisi}


FRASI = {"it": {"no": "Con le fonti disponibili non posso dare una risposta verificata.", "solo": "Questa risposta copre solo una parte della domanda.", "eccez": "Questa risposta tace un'eccezione.", "tace": "Non detto:", "resta": "Senza risposta:", "parte": "Riporto solo ciò che le fonti sostengono:", "nv": "Questa risposta non è stata verificata: EOS non ha dato un giudizio.",
                "corr": "Queste frasi della risposta precedente non reggono. Riscrivi la risposta usando solo le fonti e correggile:", "fonte": "la fonte dice", "grafo": "Altri brani degli stessi documenti: sono fonti, usali se rispondono alla domanda."},
         "en": {"no": "I cannot give a verified answer with the available sources.", "solo": "This answers only a part of the question.", "eccez": "This answer leaves out an exception.", "tace": "Left out:", "resta": "Not answered:", "parte": "I report only what the sources support:", "nv": "This answer was not verified: EOS gave no judgement.",
                "corr": "These sentences of the previous answer do not hold. Rewrite the answer using only the sources and correct them:", "fonte": "the source says", "grafo": "More passages of the same documents: they are sources, use them if they answer the question."}}


def consegna(v: dict, lingua: str) -> str:
    """Il testo da dare all'utente. La risposta intera passa solo se EOS la accetta senza riserve."""
    F = FRASI.get(lingua, FRASI["en"])
    if v["pulita"]: return v["risposta"]
    if v["azione"] == vista.NON_VERIFICATO: return "⚠️ " + F["nv"] + "\n\n" + v["risposta"]
    resta = "\n\n" + F["resta"] + "".join("\n- " + x for x in v["non_risposte"]) if v["non_risposte"] else ""
    if v["azione"] == "ACCEPT" and v["non_consegnabile"] and set(v["non_consegnabile"]) <= {"question_part_unanswered", "exception_left_out"}:      # ogni frase regge, ma manca qualcosa
        tace = [f["eccezione"] for f in v["frasi"] if f["eccezione"]]
        return "⚠️ " + F["solo" if v["non_risposte"] else "eccez"] + "\n\n" + v["risposta"] + ("\n\n" + F["tace"] + "".join("\n- " + x for x in tace) if tace else "") + resta
    return F["parte"] + "\n\n" + v["risposta_sicura"] + resta if v["risposta_sicura"].strip() else F["no"] + ("\n\n" + "\n".join("- " + x for x in v["mancanti"][:5]) if v["mancanti"] else "")


def dal_grafo(eos: EosClient, app: str, frasi: List[str], domanda: str, docs: List[dict], as_of: str = "", n: int = 8) -> List[dict]:
    """I brani dei documenti interi più vicini a ciò che manca o non regge, nella forma dei brani. È una ricerca: poi EOS li legge come ogni altra fonte."""
    S = [x.strip()[:4000] for x in dict.fromkeys(frasi) if x and x.strip()][:20]
    if not S: return []
    ids = [i for i in dict.fromkeys(str((d.get("source") or {}).get("id") or "")[:256] for d in docs) if i][:100]
    r = eos.chiama("POST", "/v2/knowledge/facts", {"application": app, "statements": S, "question": domanda[:20000], "documents": ids, "as_of": _giorno(as_of), "limit": n}, timeout=20)
    return [{"content": x["text"], "title": x.get("title") or "", "metadata": {"source_id": x["document"], "document_name": x.get("title") or "", "_source": "eos_graph"}} for x in r.dati.get("data") or [] if isinstance(x, dict) and x.get("text")] if r.ok else []      # EOS prima della 1.6 o grafo vuoto: si va avanti senza


def brani_in_testo(G: List[dict], lingua: str) -> str:
    return "" if not G else FRASI.get(lingua, FRASI["en"])["grafo"] + "\n" + "\n".join(f"- [{g['title']}] {' '.join(g['content'].split())[:1200]}" for g in G[:6])


def correzioni(v: dict, lingua: str) -> str:
    F = FRASI.get(lingua, FRASI["en"]); r = [f"- «{f['testo']}»" + (f" ({F['fonte']}: «{f['citazioni'][0]['testo'][:400]}»)" if f["citazioni"] and f["citazioni"][0]["testo"] else "") + (f" ({f['suggerimento']})" if f.get("suggerimento") else "") for f in v["frasi"] if f["stato"] == "blocked"] + [f"- «{f['testo']}» ({f['altra_fonte']})" + (f" ({f['suggerimento']})" if f.get("suggerimento") else "") for f in v["frasi"] if f.get("altra_fonte")]
    return F["corr"] + "\n" + "\n".join(r) if r else ""
