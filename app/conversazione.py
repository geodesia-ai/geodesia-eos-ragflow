"""Una risposta di RAGFlow dall'inizio alla fine, come il flusso di Dify: contesto → eventuali altri brani → modello → verifica → al massimo una
riscrittura → nuova verifica → testo per la chat. Il giudizio è tutto di EOS; il modello scrive soltanto."""
from __future__ import annotations
import logging, re, uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, List

from eos_core import in_rete, registro, servizio, vista
from eos_core.client import Esito
from eos_core.documenti import leggi_documenti

from . import scelta
from .prompt import brani, con_brani, con_citazioni, pulisci, senza_brani, senza_citazioni, senza_rapporti, testo

log = logging.getLogger("eos")
# inizio del prompt di sistema della seconda chiamata «cite» degli agenti (internal/agent/component/prompts/citation.go:52)
CITA = "You are an agent for adding correct citations"
PENSIERO = re.compile(r"<think>.*?</think>", re.S)
RIF = """{domanda}

A checker compared your previous answer with the sources and stopped some sentences.

Previous answer:
{bozza}

{correzioni}

{prompt}

Write the final answer in at most 5 sentences. Keep only what the sources state. If the sources do not contain part of the answer, say which part is missing."""
T = {"en": {"nascoste": "⚠️ **Hidden instructions found in the documents** (passages {})", "prima": "What EOS corrected in the first draft", "errore": "Not verified: the EOS plugin failed ({})."},
     "it": {"nascoste": "⚠️ **Istruzioni nascoste nei documenti** (brani {})", "prima": "Che cosa EOS ha corretto nella prima bozza", "errore": "Non verificata: errore della plugin di EOS ({})."}}


def _arricchisci(docs: List[dict], rf) -> List[dict]:
    """Dal nome del documento (l'unica cosa nel prompt) all'identificativo, alle date e ai dataset noti dalla lettura di RAGFlow."""
    for d in docs:
        x = (rf.noti.get(d["title"]) if rf else None) or {}
        m = d.setdefault("metadata", {}); m["doc_metadata"] = {**x.get("meta", {}), **m.get("doc_metadata", {})}
        if d.get("title") and "source_id" not in m: m.update(document_name=d["title"], source_id=x.get("id") or d["title"])
    return docs


def _nomi(rf, q: str, grezzi: List[dict]) -> None:
    """Il nodo Agent manda i brani senza il nome del documento: lo si ritrova rifacendo la ricerca nei dataset e confrontando il testo."""
    senza = {d["content"].strip(): d for d in grezzi if not d.get("title")}
    for b in sorted({b for x in rf.noti.values() for b in x["basi"]})[:10] if senza else ():
        try: r = rf.chiedi("POST", "retrieval", json={"question": q, "dataset_ids": [b], "page_size": 30})
        except Exception as x: log.warning("document names not found: %s", type(x).__name__); continue          # noqa: BLE001 - restano senza nome
        for c in (r or {}).get("chunks", []):
            if d := senza.get(str(c.get("content") or c.get("content_with_weight") or "").strip()):
                d["title"] = c.get("document_keyword") or c.get("docnm_kwd") or c.get("document_name") or ""


def _dal_grafo(e, imp, frasi: List[str], q: str, docs: List[dict], rf) -> List[dict]:
    """Brani dal grafo, solo da documenti che stanno negli stessi dataset dei brani recuperati (EOS tiene un solo grafo per applicazione)."""
    noti = rf.noti if rf else {}
    basi = {b for d in docs for b in noti.get(d.get("title", ""), {}).get("basi", ())}
    ammessi = {x["id"] for x in noti.values() if x["basi"] & basi} | {(d.get("source") or {}).get("id") for d in docs}
    return [g for g in servizio.dal_grafo(e, imp.app, frasi, q, docs, "", 10) if g["metadata"]["source_id"] in ammessi]


def _altra_ricerca(rf, ricerche: List[str], docs: List[dict]) -> List[dict]:
    """La seconda ricerca con le domande proposte da EOS, negli stessi dataset."""
    basi = sorted({b for d in docs for b in (rf.noti.get(d.get("title", ""), {}).get("basi", ()) if rf else ())})
    if not basi or not ricerche: return []
    try: r = rf.chiedi("POST", "retrieval", json={"question": " ".join(ricerche[:2]), "dataset_ids": basi, "page_size": 4})
    except Exception as x: log.warning("second search failed: %s", type(x).__name__); return []               # noqa: BLE001 - si va avanti senza
    return [{"content": c.get("content") or c.get("content_with_weight") or "", "title": c.get("document_keyword") or c.get("docnm_kwd") or c.get("document_name") or "", "metadata": {"doc_metadata": {}}}
            for c in (r or {}).get("chunks", [])[:4]]


def _unisci(*liste: List[dict], massimo: int = 18) -> List[dict]:
    visti, out = set(), []
    for d in (x for L in liste for x in L):
        if d["text"] not in visti: visti.add(d["text"]); out.append(d)
    return out[:massimo]


def collega(testo_: str, url: str) -> str:
    """Un collegamento a una fonte nel markdown della chat; un indirizzo che lo romperebbe resta solo testo."""
    return f"[{testo_}](<{url}>)" if url and not set(url) & set("<> \n\\") else testo_


def rete_in_chat(v: dict, lingua: str) -> str:
    return in_rete.in_chat(v["in_rete"], lingua, vista._md, collega) if v.get("in_rete") else ""


def rispondi(imp, corpo: dict, llm: Callable[[list], dict]) -> dict:
    """`llm(messaggi)` torna il messaggio del modello. Torna il messaggio da dare a RAGFlow."""
    variante = corpo.get("model", "").partition("@")[2]
    msgs, q, scritto, di_prima, domande = pulisci(corpo.get("messages") or [])
    sistema = next((testo(m) for m in msgs if m.get("role") == "system"), "")
    if sistema.startswith(CITA):                                                     # il nodo Agent con «Cite» fa riscrivere il messaggio dal modello: si ridà com'è, già controllato
        return {"role": "assistant", "content": next((testo(m) for m in reversed(corpo["messages"]) if m.get("role") == "user"), "")}
    e_chat, grezzi = brani(sistema)
    if not e_chat or not q: return llm(senza_rapporti(msgs))                                        # titoli, parole chiave, prove di collegamento: passano come sono
    lingua = imp.lingua if imp.lingua in T else "en"; L = T[lingua]
    modello = {"off": "off", "deep": "deep", "online": "online", "deep-online": "both"}.get(variante, "on")
    modo = modello if not imp.scelta_in_chat else scritto or scelta.prendi(domande) or di_prima or modello
    fondo, rete = modo in ("deep", "both"), modo != "off" and imp.in_rete(modo in ("online", "both"))
    pulsante = scelta.collegamento(imp.pagine, imp.chiave, domande) if imp.scelta_in_chat else None

    def messaggio(vista_, *parti: str) -> dict:
        if parti: parti = (con_citazioni(parti[0], {"frasi": []}, []), *parti[1:])          # RAGFlow non deve infilare citazioni nel rapporto
        if rete and not vista_.get("in_rete"): vista_ = {**vista_, "in_rete": True}       # la scelta resta scritta nella riga di stato
        return {"role": "assistant", "content": "\n\n".join(x for x in (vista.stato(vista_, lingua, pulsante, imp.pagine, imp.online == "choose"), *parti) if x)}

    def non_verificata(x: Exception) -> vista: return vista.costruisci(Esito(False, codice="plugin_error", messaggio=L["errore"].format(type(x).__name__)), q, [], "")

    if modo == "off":                                                               # EOS non si chiama, nulla si registra
        m = llm(msgs)
        return m if m.get("tool_calls") else messaggio(vista.spento(q, "", lingua), PENSIERO.sub("", testo(m)).strip())
    rf, caso = imp.ragflow(), "rf-" + uuid.uuid4().hex
    try:
        e = imp.eos(); w = imp.lavoro(e); avvisi = []
        if w is None: avvisi.append("plugin:grafo_solo_dai_brani:manca_la_chiave_di_ragflow")
        docs = leggi_documenti(_arricchisci(grezzi, rf))
        if w:
            _nomi(rf, q, grezzi); docs = leggi_documenti(_arricchisci(grezzi, rf))
            avvisi += registro.aspetta(w, [(d.get("source") or {}).get("id") for d in docs])
            docs = leggi_documenti(_arricchisci(grezzi, rf))                        # ora i nomi sono noti
        ctx, val, extra, aggiunti, G, tolti = None, Esito(False, codice="no_documents"), "", [], [], ""
        if docs:
            with ThreadPoolExecutor(2) as ex:
                f = ex.submit(servizio.controlla, e, q, docs); val, av = servizio.valuta(e, servizio.corpo_valuta(q, docs, app=imp.app)); prima = f.result()
            ctx = servizio.esito_contesto(val, av, prima)
            if val.ok and not ctx["basta"]:                                          # come il flusso di Dify: brani dal grafo (10) e seconda ricerca con le query di EOS
                G = _dal_grafo(e, imp, ctx["mancanti"][:6] + ctx["ricerche"][:4] + [q], q, docs, rf)
                S = _altra_ricerca(rf, ctx["ricerche"], docs)
                visti = {x["text"] for x in docs}
                aggiunti = [d for d in _unisci(leggi_documenti(G), leggi_documenti(_arricchisci(S, rf))) if d["text"] not in visti]
            P = servizio.pulisci(e, q, grezzi + aggiunti)                            # al modello arrivano solo i brani che EOS tiene: quelli di RAGFlow e quelli aggiunti
            tieni = set(P["tieni"]); tolti = servizio.tolti_in_chat(P, len(grezzi) + len(aggiunti), lingua)
            if P["errore"]: avvisi.append("plugin:contesto_non_pulito:" + P["errore"])
            msgs = senza_brani(msgs, {i for i in range(len(grezzi)) if i not in tieni})
            aggiunti = [d for i, d in enumerate(aggiunti, len(grezzi)) if i in tieni]; docs = leggi_documenti([d for i, d in enumerate(grezzi) if i in tieni])
            extra = servizio.brani_in_testo([{"title": d.get("title", ""), "content": d["text"]} for d in aggiunti], lingua) if aggiunti else ""
        tutti = _unisci(aggiunti, docs, massimo=18)
    except Exception as x:                                                           # noqa: BLE001 - mai «verificata» se qualcosa si rompe
        log.exception("context step failed"); m = llm(msgs)
        return m if m.get("tool_calls") else messaggio(non_verificata(x), PENSIERO.sub("", testo(m)).strip(), "⚠️ " + L["errore"].format(type(x).__name__))

    m = llm(con_brani(msgs, extra))
    if m.get("tool_calls"): return m
    bozza = PENSIERO.sub("", testo(m)).strip()
    try:
        def giudica(risposta: str, fonti: List[dict], giro: int) -> dict:
            pulita = senza_citazioni(risposta)
            if not pulita: return vista.costruisci(Esito(False, codice="answer_required", messaggio="The answer is empty."), q, fonti, pulita)
            return servizio.valuta_e_mostra(e, servizio.corpo_valuta(q, fonti, pulita, app=imp.app, caso=caso, giro=giro, a_fondo=fondo))

        def salva(v: dict) -> str:
            try: return servizio.pubblica(imp.memoria, v, imp.pagine, "flusso", imp.giorni)[1]
            except Exception as x: v["avvisi"].append(f"plugin:pannello_non_salvato:{type(x).__name__}"); return ""       # noqa: BLE001 - il giudizio vale anche senza pannello

        v = giudica(bozza, tutti, 0); v["avvisi"] += avvisi; primo, detto = None, ""
        rifare = v["azione"] != vista.NON_VERIFICATO and (v["conteggi"]["blocked"] > 0 or v["azione"] == "REGENERATE" or any(f.get("altra_fonte") for f in v["frasi"]))
        if rifare:
            G2 = _dal_grafo(e, imp, [f["testo"] for f in v["frasi"] if f["stato"] == "blocked" or f.get("altra_fonte")][:10] + v["mancanti"][:5] + [q], q, tutti, rf)
            k = "\n\n".join(x for x in (servizio.correzioni(v, lingua), servizio.brani_in_testo(G2, lingua)) if x)
            seconda = llm(con_brani(msgs, extra) + [{"role": "assistant", "content": bozza}, {"role": "user", "content": RIF.format(domanda=q, bozza=bozza, correzioni=k, prompt=v["prompt_corretto"])}])
            nuova = PENSIERO.sub("", testo(seconda)).strip()
            if nuova:
                if rete: v["in_rete"] = in_rete.rimandato()                        # nel pannello della bozza: si cerca sul web solo la risposta finale
                salva(v); primo, detto, bozza = v, vista.prompt_inviato(k, v["prompt_corretto"], lingua), nuova
                v = giudica(nuova, _unisci(tutti, leggi_documenti(_arricchisci(G2, None)), massimo=24), 1); v["avvisi"] += avvisi
        finale = senza_citazioni(bozza)
        if rete and finale: v["in_rete"] = in_rete.chiedi(e, q, finale)            # dopo il giudizio sui documenti, che non cambia; mai i documenti
        u = salva(v)

        consegna = bozza if v["pulita"] else servizio.consegna(v, lingua)
        consegna = con_citazioni(consegna, v, grezzi)
        sufficienza = ""
        if ctx:
            suff = "\n\n".join(x for x in (vista.riga_sufficienza(vista.costruisci(val, q, [], ""), lingua), vista.T[lingua]["aggiunti"].format(len(G)) if G else "", tolti,
                                            vista.bottoni_ricerca(ctx["ricerche"], lingua, imp.pagine) if not ctx["basta"] else "",
                                            L["nascoste"].format(", ".join(str(i + 1) for i in ctx["sospetti"])) if ctx["istruzioni_nascoste"] else "") if x)
            sufficienza = f"---\n\n**{vista.T[lingua]['basta_t']}**\n\n{suff}"
        rapporto = "---\n\n" + "\n\n".join(x for x in (vista.riepilogo(v, lingua, u, imp.pagine), rete_in_chat(v, lingua)) if x)
        corretto = f"---\n\n**{L['prima']}**\n\n" + "\n\n".join(x for x in (vista.evidenziata(primo), detto) if x) if primo else ""
        return messaggio(v, consegna, sufficienza, corretto, rapporto)                # ordine di «Answer» / «Answer after one rewrite» in Dify
    except Exception as x:                                                           # noqa: BLE001
        log.exception("verification failed")
        return messaggio(non_verificata(x), bozza, "⚠️ " + L["errore"].format(type(x).__name__))
