"""Dalla valutazione di EOS alla vista mostrata a persone (pannello, riepilogo in chat, variabili dei nodi). Qui non si giudica nulla: si ricopiano
azione, stati, punteggi e soglie di EOS. Dove EOS dice «non tarato» la vista lo dice. Nessuna percentuale inventata."""
from __future__ import annotations
from typing import Any, List, Optional
from urllib.parse import quote
from .bottoni import bottone
from .client import Esito

AZIONI = ("ACCEPT", "RETRIEVE", "REGENERATE", "VERIFY", "REVIEW", "ABSTAIN"); STATI = ("verified", "blocked", "unverified")
SPENTO = "OFF"                                       # solo del plugin: interruttore spento, EOS non è stato chiamato
NON_VERIFICATO = "NOT_VERIFIED"                      # solo del plugin: EOS non ha dato un giudizio
T = {
 "it": {"ACCEPT": "Risposta sostenuta dalle fonti", "ACCEPT_F": "Da usare con cautela: EOS la accetta con una segnalazione", "RETRIEVE": "Mancano informazioni: serve un'altra ricerca",
        "REGENERATE": "Risposta da riscrivere: una parte non regge", "VERIFY": "Da verificare prima di usarla", "REVIEW": "Serve il controllo di una persona", "ABSTAIN": "Meglio non rispondere con queste fonti",
        NON_VERIFICATO: "Non verificata: EOS non ha dato un giudizio", "ctx_ACCEPT": "Le fonti bastano per rispondere",
        "verified": "sostenuta", "blocked": "smentita o fermata", "unverified": "non verificata", "frasi": "Frasi", "parti": "La risposta non copre tutta la domanda", "non_girato": "Un controllo chiesto dalle tue regole non è stato fatto: questa risposta non si può consegnare come verificata.", "troppe": "La domanda chiede più cose di quante EOS ne abbia potute controllare: questa risposta non si può consegnare come verificata.", "senza_tabelle": "Le tabelle dei tuoi documenti non si sono potute leggere per questo controllo: questa risposta non si può consegnare come verificata.", "vecchia": "Questa versione di EOS non dice se alla risposta manca qualcosa. Aggiorna EOS per un controllo completo.", "manca": "Che cosa manca", "cerca": "Ricerche proposte", "apri": "Apri il pannello con le fonti", "sicura": "Risposta sicura", "suff": "Le fonti bastano?", "si": "sì", "no": "no", "punt": "rischio che manchi qualcosa", "sog": "soglia", "bozza": "La risposta senza EOS, con le parti fermate evidenziate", "prompt": "Il prompt corretto da EOS", "cerca_t": "Tocca una ricerca per rifarla sui documenti", "grafo": "Apri il grafo", "dice": "Il documento dice", "g_dice": "Il documento intero dice", "suff_ok": "Le informazioni trovate bastano per rispondere", "suff_no": "Le informazioni trovate non bastano per rispondere", "p_on": "⏻ Accendi EOS", "p_off": "⏻ Spegni EOS", "rete": "Online check: controllo anche sul web.", "a_fondo": "Think deeper: lo stesso modello ha riletto le frasi in più modi.", "aggiunti": "EOS ha cercato nei documenti interi e ha aggiunto {} brani prima di rispondere.", "off": "EOS è spento: nessuno ha controllato questa risposta.", "st_on": "**Con EOS** · ogni frase controllata", "st_off": "**Senza EOS** · nessuno ha controllato questa risposta", "st_nv": "**Con EOS** · non verificata: EOS non ha dato un giudizio", "basta_t": "C'erano abbastanza informazioni?", "conto": "**{} frasi su {} confermate dai documenti**", "e_ok": "Confermata", "e_no": "Sbagliata", "e_manca": "Non è nei documenti trovati", "e_ferma": "Fermata", "e_forse": "Non confermata", "e_doc": "Trovata in", "intera": "La risposta nell'insieme non regge, per esempio perché si contraddice. EOS non sa dire quale frase è sbagliata.", "e_due": "ricontrollata sul documento intero"},
 "en": {"ACCEPT": "Answer supported by the sources", "ACCEPT_F": "Use with caution: EOS accepts it with a flag", "RETRIEVE": "Information is missing: search again",
        "REGENERATE": "Rewrite the answer: part of it does not hold", "VERIFY": "Verify before using it", "REVIEW": "A person needs to check this", "ABSTAIN": "Better not to answer from these sources",
        NON_VERIFICATO: "Not verified: EOS gave no judgement", "ctx_ACCEPT": "The sources are enough to answer",
        "verified": "supported", "blocked": "contradicted or stopped", "unverified": "not verified", "frasi": "Sentences", "parti": "The answer does not cover the whole question", "non_girato": "A check that your rules require could not run, so this answer cannot be delivered as verified.", "troppe": "The question asks for more things than EOS could check, so this answer cannot be delivered as verified.", "senza_tabelle": "The tables of your documents could not be read for this check, so this answer cannot be delivered as verified.", "vecchia": "This version of EOS does not say whether something is missing from the answer. Update EOS for a complete check.", "manca": "What is missing", "cerca": "Suggested searches", "apri": "Open the panel with the sources", "sicura": "Safe answer", "suff": "Are the sources enough?", "si": "yes", "no": "no", "punt": "risk that something is missing", "sog": "threshold", "bozza": "The answer without EOS, with the stopped parts highlighted", "prompt": "The prompt corrected by EOS", "cerca_t": "Tap a search to run it on the documents", "grafo": "Open the graph", "dice": "The document says", "g_dice": "The whole document says", "suff_ok": "Enough information was found to answer", "suff_no": "Not enough information was found to answer", "p_on": "⏻ Turn EOS on", "p_off": "⏻ Turn EOS off", "rete": "Online check: the web is asked too.", "a_fondo": "Think deeper: the same model read the sentences again in different ways.", "aggiunti": "EOS searched the whole documents and added {} passages before answering.", "off": "EOS is off: nobody checked this answer.", "st_on": "**With EOS** · every sentence checked", "st_off": "**Without EOS** · nobody checked this answer", "st_nv": "**With EOS** · not verified: EOS gave no judgement", "basta_t": "Was there enough information?", "conto": "**{} of {} sentences confirmed by your documents**", "e_ok": "Confirmed", "e_no": "Wrong", "e_manca": "Not in the documents found", "e_ferma": "Stopped", "e_forse": "Not confirmed", "e_doc": "Found in", "intera": "The answer does not hold as a whole, for example because it contradicts itself. EOS cannot tell which sentence is wrong.", "e_due": "checked again on the whole document"},
}
SIMBOLI = {"verified": "✓", "blocked": "✕", "unverified": "?"}


def _d(x: Any) -> dict: return x if isinstance(x, dict) else {}
def _l(x: Any) -> list: return x if isinstance(x, list) else []
def _n(x: Any) -> Optional[float]: return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None
def _t(x: Any, n: int = 4000) -> str: return x[:n] if isinstance(x, str) else ""


def azione(v: dict) -> str:
    a = _d(v.get("recommendation")).get("action"); return a if a in AZIONI else "REVIEW"            # azione sconosciuta = REVIEW (regola del contratto)


def pulita(v: dict) -> bool:
    """L'unica regola per consegnare come verificata (contratto §6.4.1)."""
    r = _d(v.get("recommendation"))
    if r.get("action") != "ACCEPT" or r.get("flagged") is not False or r.get("status") != "OK": return False
    if not vecchia(v): return r.get("deliverable") is True and r.get("not_deliverable", []) == []      # solo i valori esatti: mancante o strano = no
    return bool(_l(v.get("sentences"))) and all(_d(s).get("status") == "verified" for s in v["sentences"])


def vecchia(v: dict) -> bool:
    """Un EOS prima della 1.14 non dice se la risposta e' consegnabile: si accetta solo con tutte le frasi verificate, e la scheda lo dice."""
    r = _d(v.get("recommendation")); return "deliverable" not in r and "not_deliverable" not in r


def _citazione(c: Any, docs: List[dict]) -> Optional[dict]:
    """Citazione con posizioni controllate: se non cadono nel testo si cerca la citazione letterale, altrimenti niente evidenziazione (mai un passo a caso)."""
    c = _d(c); i = c.get("document")
    if not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < len(docs): return None
    testo, a, b, q = docs[i]["text"], c.get("start"), c.get("end"), c.get("quote") if isinstance(c.get("quote"), str) else None
    ok = isinstance(a, int) and isinstance(b, int) and 0 <= a < b <= len(testo)
    if q and (not ok or testo[a:b] != q):
        p = testo.find(q); ok = p >= 0
        if ok: a, b = p, p + len(q)
    return {"documento": i, "da": a if ok else None, "a": b if ok else None, "testo": testo[a:b] if ok else (q or ""), "punteggio": _n(c.get("score"))}


def _nom(s: dict) -> dict: return _d(s.get("named_source"))


def _grafo(s: dict) -> Optional[dict]:
    """L'esito del secondo controllo, sui fatti del grafo; None se non c'è stato."""
    g = _d(_nom(s).get("graph")); e = g.get("outcome")
    return {"esito": e, "sostegno": _n(g.get("support")), "nominato": [_t(x, 200) for x in _l(_nom(s).get("named"))][:3], "fatti": [{"testo": _t(f.get("fact"), 800), "titolo": _t(f.get("title"), 300), "documento": _t(f.get("document"), 300)} for f in map(_d, _l(g.get("facts")))][:3]} if e in ("confirmed", "not_confirmed") else None


def _frasi(v: dict, docs: List[dict], risposta: str) -> List[dict]:
    out = []
    for s in _l(v.get("sentences")):
        s = _d(s); st = s.get("status") if s.get("status") in STATI else "unverified"
        a, b = s.get("start"), s.get("end"); ok = isinstance(a, int) and isinstance(b, int) and 0 <= a < b <= len(risposta)
        cit = [x for x in (_citazione(c, docs) for c in (_l(s.get("evidence")) or [s.get("evidence")])) if x]
        ctrl = []
        for c in _l(s.get("checks")):
            c = _d(c); f = _citazione(c.get("source"), docs)
            ctrl.append({"tipo": _t(c.get("family") or c.get("name") or c.get("check") or c.get("type"), 80), "esito": _t(c.get("status") or c.get("result") or c.get("outcome"), 80), "valore": _t(c.get("text") or c.get("value"), 200), "fonte": f})
            if f and st == "blocked" and f not in cit: cit.insert(0, f)
        out.append({"id": s.get("id"), "da": a if ok else None, "a": b if ok else None, "testo": _t(s.get("text"), 20000) or (risposta[a:b] if ok else ""), "stato": st, "causa": _t(s.get("cause"), 80),
                    "sostegno": _n(s.get("support")), "contraddizione": _n(s.get("contradiction")), "citazioni": cit, "controlli": ctrl,
                    "altra_fonte": _t(_nom(s).get("message") or _d(_nom(s).get("graph")).get("message"), 1000) if s.get("cause") in ("named_source_not_confirmed", "named_article_not_confirmed", "graph_not_confirmed") else _t(_d(s.get("question_scope")).get("message"), 1000) if s.get("cause") == "question_scope_not_confirmed" else _t(_d(s.get("source_order")).get("message"), 1000) if s.get("cause") == "source_order_not_confirmed" else _t(_d(s.get("conditions") if s["cause"] == "condition_count_not_confirmed" else s.get("table_check") or s.get("version_check") or s.get("text_check")).get("message"), 1000) if s.get("cause") in ("condition_count_not_confirmed", "absence_not_proven", "unit_not_in_source", "value_of_another_cell", "another_version_differs", "version_not_confirmed") else "",      # il secondo controllo non la sostiene
                    "suggerimento": _t(_d(s.get("suggestion")).get("message"), 1000), "eccezione": _t(_d(s.get("exception")).get("message"), 1000), "grafo": _grafo(s)})
    for c in _l(v.get("claims")):                                                                   # parole segnalate (detail=full)
        c = _d(c)
        for f in out:
            if f["id"] == c.get("sentence_id") and c.get("flagged"): f.setdefault("parole", []).extend(w for w in (_t(_d(w).get("text") or _d(w).get("word") or (w if isinstance(w, str) else ""), 200) for w in _l(c.get("words"))) if w)
    return out


def _punteggi(v: dict) -> List[dict]:
    out = []
    for nome, s in _d(v.get("scores")).items():
        s = _d(s); cal = _d(s.get("calibration"))
        out.append({"nome": _t(nome, 60), "disponibile": s.get("availability") == "evaluated", "stato": _t(s.get("availability"), 40), "motivo": _t(s.get("reason"), 80), "valore": _n(s.get("score")), "soglia": _n(s.get("threshold")),
                    "direzione": _t(s.get("direction"), 40), "tipo": _t(s.get("score_type"), 60), "taratura": _t(cal.get("status") or cal.get("state"), 60) or "NOT_CALIBRATED"})
    return out


def costruisci(e: Esito, domanda: str, docs: List[dict], risposta: str) -> dict:
    """La vista completa. Con un esito negativo: azione NOT_VERIFIED, ogni parte vuota, mai «verificata»."""
    base = {"domanda": domanda, "risposta": risposta, "documenti": [{"testo": d["text"], "titolo": d.get("title", ""), "etichetta": d.get("label", ""), "valido_dal": d.get("valid_from", ""), "valido_al": d.get("valid_to", ""),
            "fonte": _d(d.get("source")).get("id", ""), "versione": _d(d.get("source")).get("version", ""), "pubblicato": _d(d.get("source")).get("published_at", "")} for d in docs], "ms": e.ms}
    if not e.ok:
        return {**base, "azione": NON_VERIFICATO, "pulita": False, "limitata": False, "segnalata": True, "motivo": e.codice, "messaggio": e.messaggio, "stato_rischio": "", "frasi": [], "conteggi": dict.fromkeys(STATI, 0), "sufficienza": {"stato": "", "valore": None, "soglia": None},
                "mancanti": [], "non_risposte": [], "non_consegnabile": [], "ricerche": [], "risposta_sicura": "", "prompt_corretto": "", "punteggi": [], "conflitti": [], "date_escluse": [], "avvisi": [], "valutazione": "", "ricevuta": "", "versioni": {}, "fase": "", "memoria": {}, "grafo": {}}
    v = e.dati; r, suf, rem = _d(v.get("recommendation")), _d(v.get("sufficiency")), _d(v.get("remediation")); frasi = _frasi(v, docs, risposta); sicura = _d(rem.get("safe_answer"))
    conf = [{"id": _t(c.get("id"), 200), "relazione": _t(c.get("relation"), 80), "stato": _t(c.get("status"), 80), "a": _citazione(c.get("a"), docs), "b": _citazione(c.get("b"), docs)} for c in map(_d, _l(_d(v.get("integrity")).get("conflicts")))]
    return {**base, "azione": azione(v), "pulita": pulita(v), "limitata": pulita(v) and vecchia(v), "segnalata": r.get("flagged") is not False, "motivo": _t(r.get("reason"), 120), "messaggio": "", "stato_rischio": _t(r.get("status"), 60), "fase": _t(v.get("stage"), 40),
            "frasi": frasi, "conteggi": {s: sum(f["stato"] == s for f in frasi) for s in STATI}, "sufficienza": {"stato": _t(suf.get("status"), 60), "valore": _n(suf.get("score")), "soglia": _n(suf.get("threshold"))},
            "mancanti": [_t(x, 1000) for x in _l(suf.get("missing_facts")) if isinstance(x, str)] or [_t(x.get("text"), 1000) for x in map(_d, _l(suf.get("requirements"))) if x.get("supported") is False],
            "non_risposte": [_t(x.get("text"), 1000) for x in map(_d, _l(_d(v.get("question_parts")).get("parts"))) if x.get("state") == "unanswered"], "non_consegnabile": [_t(x, 80) for x in _l(r.get("not_deliverable")) if isinstance(x, str)],
            "ricerche": [_t(q.get("text"), 1000) for q in map(_d, _l(rem.get("queries"))) if _t(q.get("text")).strip()], "stato_ricerche": _t(rem.get("queries_status"), 60),
            "risposta_sicura": _t(sicura.get("text"), 100000), "prompt_corretto": _t(rem.get("corrected_prompt"), 200000), "punteggi": _punteggi(v), "conflitti": conf,
            "date_escluse": [{"documento": x.get("document"), "motivo": _t(x.get("reason"), 200)} for x in map(_d, _l(_d(v.get("dates")).get("excluded")))], "avvisi": [_t(x, 200) for x in _l(v.get("warnings")) if isinstance(x, str)] + (["plugin:memoria_non_registrata"] if _d(v.get("knowledge")).get("status") in ("failed", "skipped") else []),
            "valutazione": _t(v.get("evaluation_id"), 200), "ricevuta": _t(_d(v.get("receipt")).get("receipt_id"), 200), "versioni": {k: _t(str(x), 200) for k, x in _d(v.get("versions")).items()},
            "grafo": {"controllate": _d(v.get("named_source")).get("graph_checked") or 0, "confermate": _d(v.get("named_source")).get("graph_confirmed") or 0} if v.get("named_source") else {},
            "a_fondo": bool(_d(v.get("depth"))), "memoria": {"stato": _t(_d(v.get("knowledge")).get("status"), 60), "segnali": len(_l(_d(v.get("knowledge")).get("signals")))}}


def titolo(vista: dict, lingua: str = "en") -> str:
    L = T.get(lingua, T["en"]); a = vista["azione"]
    if a == "ACCEPT": return (L["ctx_ACCEPT"] if not vista["risposta"] else L["ACCEPT"]) if vista["pulita"] else L["ACCEPT_F"]
    return L[a]


def _md(s: str, n: int = 600) -> str:
    """Testo esterno dentro il markdown della chat: niente HTML, collegamenti, blocchi di codice o righe nuove."""
    s = " ".join(s.split()); s = s[:n] + ("…" if len(s) > n else "")
    for a, b in (("&", "&amp;"), ("<", "&lt;"), (">", "&gt;")): s = s.replace(a, b)
    s = s.translate({ord(c): f"&#{ord(c)};" for c in "\\`*_[]()#|~!$"})   # una sola passata: il «#» delle entità non va ricodificato
    return s.replace("://", "&#58;//")


def stato(vista: dict, lingua: str = "en", pulsante=None, pagine: str = "", bottone_rete: bool = True) -> str:
    """La prima riga del messaggio: con o senza EOS e, se permesso, i pulsanti. `pulsante(modo)` dà l'indirizzo che sceglie «off», «on», «std», «deep»,
    «online» o «both»: think deeper e online check si accendono uno per uno. `bottone_rete` è falso se l'amministratore ha già deciso per l'online check."""
    L = T.get(lingua, T["en"]); off = vista["azione"] == SPENTO; r = L["st_off"] if off else L["st_nv"] if vista["azione"] == NON_VERIFICATO else L["st_on"]
    fondo, rete = bool(vista.get("a_fondo")), bool(vista.get("in_rete")) and not off
    r += (". " + L["a_fondo"] if fondo else "") + ((" " if fondo else ". ") + L["rete"] if rete else "")
    if not pulsante: return r
    modo = lambda f, o: ("both" if o else "deep") if f else ("online" if o else "std")
    spunta = lambda acceso, altro, nome: " " + bottone(f'{"☑" if acceso else "☐"} {nome}', pulsante(altro), pagine, acceso)
    tick = "" if off else spunta(fondo, modo(not fondo, rete), "Think deeper") + (spunta(rete, modo(fondo, not rete), "Online check") if bottone_rete else "")
    return r + "\n\n" + bottone(L["p_on"] if off else L["p_off"], pulsante("on" if off else "off"), pagine, off) + tick


def spento(domanda: str, risposta: str, lingua: str = "en") -> dict:
    """La vista di una risposta che nessuno ha controllato: mai «verificata»."""
    v = costruisci(Esito(False, codice="eos_off", messaggio=T.get(lingua, T["en"])["off"]), domanda, [], risposta); v["azione"] = SPENTO; return v


def evidenziata(v: dict) -> str:
    """La risposta com'era, con le frasi fermate in grassetto (RAGFlow toglie <mark>). Solo stati di EOS: qui non si giudica."""
    r, qui, out = v["risposta"], 0, []
    p = lambda s: "\n".join(_md(x, 4000) for x in s.split("\n"))
    def pezzo(s, st):
        n = s.strip(); a = s[:len(s) - len(s.lstrip())]; b = s[len(s.rstrip()):]
        return a + (f"**✕ {_md(n, 4000)}**" if st == "blocked" else f"**❓ {_md(n, 4000)}**" if st == "altra" else f"❓ {_md(n, 4000)}" if st == "unverified" else f"✓ {_md(n, 4000)}") + b
    for f in v["frasi"]:
        if f["da"] is None or f["da"] < qui: continue
        out += [p(r[qui:f["da"]]) if r[qui:f["da"]].strip() else r[qui:f["da"]], pezzo(r[f["da"]:f["a"]], "altra" if f.get("altra_fonte") else f["stato"])]; qui = f["a"]
    return "".join(out + [p(r[qui:]) if r[qui:].strip() else ""])


def prompt_inviato(correzioni: str, corretto: str, lingua: str) -> str:
    """Riquadro apribile con il testo che EOS aggiunge alla richiesta di riscrittura; vuoto se non c'è nulla da correggere."""
    t = "\n".join(x for x in (correzioni, corretto) if x.strip())
    return f"<details><summary>{'Che cosa EOS ha detto al modello' if lingua == 'it' else 'What EOS told the model'}</summary>\n\n" + "\n\n".join(_md(x, 1500) for x in t[:6000].split("\n") if x.strip()) + "\n\n</details>" if t else ""


def riga_sufficienza(v: dict, lingua: str) -> str:
    """Le fonti trovate bastano? Una riga in parole, con il rischio misurato da EOS e la soglia usata."""
    L, s = T.get(lingua, T["en"]), v["sufficienza"]; st, x, g = str(s.get("stato") or ""), s.get("valore"), s.get("soglia")
    if not st: return ""
    seg = {"sufficient": f"🟢 **{L['suff_ok']}**", "insufficient": f"🔴 **{L['suff_no']}**"}.get(st, f"❓ **{L['suff']}** {_md(st, 60)}")
    return seg if x is None else f"{seg}  \n{L['punt']}: {x:.2f}" + (f" ({L['sog']} {g:.2f})" if g is not None else "")


def elenco(v: dict, lingua: str) -> str:
    """Ogni frase con l'esito in parole e, sotto, che cosa dicono i documenti. Gli esiti sono quelli di EOS."""
    L, out = T.get(lingua, T["en"]), []; da = lambda t: f" — {_md(t, 120)}" if t else ""
    for f in v["frasi"][:12]:
        c = next((c for c in f["citazioni"] if c["testo"]), None); g = f.get("grafo") or {}; fatto = next(iter(g.get("fatti") or []), None); tit = v["documenti"][c["documento"]]["titolo"] if c else ""
        if f["stato"] == "verified":
            if not tit and fatto and g.get("esito") == "confirmed": tit = fatto["titolo"]                      # EOS non ha dato una citazione: il documento riletto dal grafo
            r = [f"🟢 **{L['e_ok']}** — {_md(f['testo'], 400)}" + (f"  \n{L['e_doc']}: {_md(tit, 120)}" if tit else "") + (f" · {L['e_due']}" if g.get("esito") == "confirmed" else "")]
        elif f["stato"] == "blocked":
            r = [f"🔴 **{L['e_no'] if f['causa'] == 'contradicts_context' else L['e_manca'] if f['causa'] == 'not_in_context' else L['e_ferma']}** — {_md(f['testo'], 400)}"]
            if c: r.append(f"↳ {L['dice']}: «{_md(c['testo'], 400)}»{da(tit)}")
        else:
            r = [f"🟠 **{L['e_forse']}** — {_md(f['testo'], 400)}" + (f"  \n{_md(f['altra_fonte'], 400)}" if f.get("altra_fonte") else "")]
            if f.get("altra_fonte") and fatto: r.append(f"↳ {L['g_dice']}: «{_md(fatto['testo'], 400)}»{da(fatto['titolo'])}")
        if f.get("eccezione"): r.append("⚠️ " + _md(f["eccezione"], 400))
        if f.get("suggerimento"): r.append("💡 " + _md(f["suggerimento"], 400))
        out.append("\n\n".join(r))
    return "\n\n".join(out)


def bottoni_ricerca(ricerche: List[str], lingua: str, pagine: str = "") -> str:
    """Le ricerche proposte: ogni pulsante apre la pagina Chat di EOS e la esegue (dentro la chat di RAGFlow un pulsante non può mandare un messaggio)."""
    L = T.get(lingua, T["en"])
    if not ricerche or not pagine: return ""
    return f"{L['cerca_t']}:\n\n" + "\n\n".join(bottone("🔎 " + x, f"{pagine}/ui/chat?q={quote(x, safe='')}", pagine) for x in ricerche[:4])


def riepilogo(vista: dict, lingua: str = "en", pannello: str = "", pagine: str = "") -> str:
    """L'esito dentro la chat di RAGFlow, in parole: titolo, conto, frasi, pulsanti; la sufficienza è nella variabile «sufficienza». Niente iframe, stili o script (là sono bloccati)."""
    L = T.get(lingua, T["en"]); seg = "✅" if vista["azione"] == "ACCEPT" and vista["pulita"] else "⛔" if vista["azione"] in ("REGENERATE", "ABSTAIN") else "⚠️"
    r = [f"#### {seg} {titolo(vista, lingua)}"]
    if vista["azione"] == NON_VERIFICATO: r.append(_md(vista["messaggio"]))
    if vista["motivo"] == "not_localized" and vista["azione"] != NON_VERIFICATO: r.append(L["intera"])
    if vista["frasi"]: r += [L["conto"].format(vista["conteggi"]["verified"], len(vista["frasi"])), elenco(vista, lingua)]
    if vista["non_risposte"]: r.append(f"**{L['parti']}**\n\n" + "\n".join("- " + _md(x, 240) for x in vista["non_risposte"]))
    r += [L[t] for k, t in (("required_check_unavailable", "non_girato"), ("question_not_fully_checked", "troppe"), ("table_check_unavailable", "senza_tabelle")) if k in vista["non_consegnabile"]] + [L["vecchia"]] * bool(vista.get("limitata"))
    if vista["mancanti"]: r.append(f"**{L['manca']}**\n\n" + "\n".join("- " + _md(x, 240) for x in vista["mancanti"][:4]))
    if vista["ricerche"] and not vista["pulita"]: r.append(bottoni_ricerca(vista["ricerche"], lingua, pagine))
    if vista["prompt_corretto"] and not vista["pulita"]: r.append(f"<details><summary>{L['prompt']}</summary>\n\n" + "\n\n".join(_md(x, 1500) for x in vista["prompt_corretto"][:6000].split("\n") if x.strip()) + "\n\n</details>")
    if pannello.startswith(("http://", "https://")): r.append(bottone(L["apri"], pannello, pannello.split("/ui/")[0]) + " " + bottone(L["grafo"], pannello.split("/ui/")[0] + "/ui/grafo", pannello.split("/ui/")[0]))
    return "\n\n".join(r)
