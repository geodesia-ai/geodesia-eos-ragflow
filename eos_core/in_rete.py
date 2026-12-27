"""«Online check»: la rotta /v2/online/check di EOS e come si mostra. Uguale in tutti i prodotti (Dify, RAGFlow, suite). Qui non si cerca e non si giudica nulla.
Regole: il web non cambia mai l'esito sui documenti; «non trovata» e «non confermata» non vogliono dire «falsa»; si mostra che cosa è uscito verso internet."""
from __future__ import annotations
from typing import Any, List
from .client import EosClient

T = {
 "en": {"t": "Online check", "p": "Online check", "nota": "A second look on the web. It never changes the check on your documents; not found does not mean false.", "spento": "The online check is not available in this EOS: an administrator has to switch it on.", "errore": "The online check did not finish. The check on your documents is not affected.",
        "dopo": "The online check runs on the rewritten answer.", "confirmed": "Confirmed online", "not_confirmed": "Not confirmed online", "no_sources": "No pages found", "not_read": "Pages found, not read", "search_failed": "The search did not work", "search_off": "Web search is off", "siti": "{} sites", "sito": "1 site",
        "found": "Reference found", "details_differ": "Reference found, but some details differ", "retracted": "Retracted article", "doi_of_another_work": "The DOI leads to another work", "not_found": "Reference not found", "lookup_failed": "Archives not reachable", "not_sent": "Not sent online: it has private data", "author": "authors", "year": "year", "differ": "differ", "arch": "in the archive", "uscito": "What was sent online", "fonti": "Pages read", "resto": "{} more sentences not checked online", "porta": "The DOI leads to", "ignoto": "No outcome", "tagliata": "The answer is long: only the first part was checked online.", "muti": "A search engine did not answer ({}): fewer pages were read.", "vuoto": "Nothing to check online in this answer."},
 "it": {"t": "Controllo online", "p": "Online check", "nota": "Un secondo sguardo sul web. Non cambia mai il controllo sui tuoi documenti; non trovata non vuol dire falsa.", "spento": "Il controllo online non è disponibile in questo EOS: lo deve accendere chi lo amministra.", "errore": "Il controllo online non è finito. Il controllo sui tuoi documenti resta valido.",
        "dopo": "Il controllo online si fa sulla risposta riscritta.", "confirmed": "Confermata online", "not_confirmed": "Non confermata online", "no_sources": "Nessuna pagina trovata", "not_read": "Pagine trovate, non lette", "search_failed": "La ricerca non ha funzionato", "search_off": "Ricerca sul web spenta", "siti": "{} siti", "sito": "1 sito",
        "found": "Citazione trovata", "details_differ": "Citazione trovata, ma alcuni dati non tornano", "retracted": "Articolo ritirato", "doi_of_another_work": "Il DOI porta a un altro lavoro", "not_found": "Citazione non trovata", "lookup_failed": "Archivi non raggiungibili", "not_sent": "Non inviata online: contiene dati riservati", "author": "autori", "year": "anno", "differ": "non corrispondono", "arch": "nell'archivio", "uscito": "Che cosa è stato inviato online", "fonti": "Pagine lette", "resto": "altre {} frasi non controllate online", "porta": "Il DOI porta a", "ignoto": "Nessun esito", "tagliata": "La risposta è lunga: online è stata controllata solo la prima parte.", "muti": "Un motore di ricerca non ha risposto ({}): sono state lette meno pagine.", "vuoto": "In questa risposta non c'è nulla da controllare online."}}
SEGNI = {"confirmed": "🟢", "found": "🟢", "retracted": "🔴", "doi_of_another_work": "🔴", "details_differ": "🟠", "not_confirmed": "🟠", "not_found": "🟠", "not_sent": "🔒"}


def _d(x: Any) -> dict: return x if isinstance(x, dict) else {}
def _l(x: Any) -> list: return x if isinstance(x, list) else []
def _t(x: Any, n: int = 600) -> str: return x[:n] if isinstance(x, str) else ""
def _u(x: Any) -> str: return x[:2000] if isinstance(x, str) and x.startswith(("https://", "http://")) else ""


def chiedi(eos: EosClient, domanda: str, risposta: str, secondi: int = 30) -> dict:
    """La vista del controllo. stato: fatto | spento | errore"""
    e = eos.chiama("POST", "/v2/online/check", {"question": domanda[:4000], "answer": risposta[:40000], "max_seconds": secondi}, timeout=secondi + 25)
    if not e.ok or _d(e.dati).get("object") != "online.check": return {"stato": "spento" if e.stato == 404 or e.codice == "store_disabled" else "errore", "motivo": e.codice, "frasi": [], "citazioni": [], "inviati": [], "resto": 0}
    d = e.dati
    fr = [{"testo": _t(s.get("text"), 2000), "esito": _t(s.get("outcome"), 40), "siti": s.get("confirming_sites") if isinstance(s.get("confirming_sites"), int) else 0,
           "fonti": [{"url": _u(x.get("url")), "sito": _t(x.get("site"), 120), "titolo": _t(x.get("title"), 200), "data": _t(x.get("retrieved_at"), 40), "sostiene": x.get("supports") if isinstance(x.get("supports"), bool) else None, "brano": _t((_l(x.get("passages")) or [""])[0], 900)} for x in map(_d, _l(s.get("sources"))) if _u(x.get("url"))][:6]} for s in map(_d, _l(d.get("statements")))]
    ci = [{"testo": _t(r.get("text"), 800), "esito": _t(r.get("outcome"), 40), "diverso": [x for x in _l(r.get("differs")) if x in ("author", "year")], "altro": _t(r.get("doi_leads_to"), 300),
           "trovata": {"titolo": _t(m.get("title"), 300), "autori": [_t(a, 80) for a in _l(m.get("authors"))][:4], "anno": m.get("year") if isinstance(m.get("year"), int) else None, "rivista": _t(m.get("venue"), 160), "url": _u(m.get("url")), "archivio": _t(m.get("archive"), 40)} if (m := _d(r.get("match"))) else None} for r in map(_d, _l(d.get("references")))]
    return {"stato": "fatto", "motivo": "", "frasi": fr, "citazioni": ci, "inviati": [_t(x.get("text"), 700) for x in map(_d, _l(d.get("sent_online")))], "resto": d.get("statements_left_out") if isinstance(d.get("statements_left_out"), int) else 0, "tagliata": len(risposta) > 40000, "muti": [_t(x, 40) for x in _l(d.get("search_silent")) if isinstance(x, str)][:5]}


def rimandato() -> dict: return {"stato": "dopo", "motivo": "", "frasi": [], "citazioni": [], "inviati": [], "resto": 0}


def in_chat(v: dict, lingua: str, md, collega=None) -> str:
    """Markdown per la chat. `md` rende innocuo il testo esterno; `collega(testo, url)` scrive un collegamento come lo accetta quel prodotto."""
    L = T.get(lingua, T["en"]); r: List[str] = [f"**🌐 {L['t']}**"]; collega = collega or (lambda s, u: s)
    if v["stato"] != "fatto": return "\n\n".join(r + [L[v["stato"]] if v["stato"] in L else L["errore"]])
    for c in v["citazioni"]:
        x = f"{SEGNI.get(c['esito'], '⚪')} **{L.get(c['esito'], L['ignoto'])}** — {md(c['testo'], 300)}"; m = c["trovata"]
        if m: x += f"  \n{collega(md(m['titolo'], 200), m['url'])} · {md(', '.join(m['autori'][:3]), 160)} · {m['anno'] or '?'}" + (f"  \n{', '.join(L[k] for k in c['diverso'])}: {L['differ']}" if c["diverso"] else "")
        if c["altro"]: x += f"  \n{L['porta']}: {md(c['altro'], 200)}"
        r.append(x)
    for f in v["frasi"]:
        x = f"{SEGNI.get(f['esito'], '⚪')} **{L.get(f['esito'], L['ignoto'])}**" + (f" ({L['sito'] if f['siti'] == 1 else L['siti'].format(f['siti'])})" if f["siti"] else "") + f" — {md(f['testo'], 300)}"
        S = [s for s in f["fonti"] if s["sostiene"]] or f["fonti"]; r.append(x + ("  \n" + " · ".join(collega(md(s["sito"], 60), s["url"]) for s in S[:3]) if S else ""))
    if not v["frasi"] and not v["citazioni"]: r.append(L["vuoto"])
    if v.get("tagliata"): r.append(L["tagliata"])
    if v.get("muti") and v["frasi"]: r.append(L["muti"].format(md(", ".join(v["muti"]), 200)))
    if v["resto"]: r.append(L["resto"].format(v["resto"]))
    if v["inviati"]: r.append(f"<details><summary>{L['uscito']}</summary>\n\n" + "\n\n".join(md(x, 300) for x in v["inviati"]) + "\n\n</details>")
    return "\n\n".join(r + [L["nota"]])
