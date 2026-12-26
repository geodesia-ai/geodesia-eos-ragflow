"""Legge la richiesta che RAGFlow manda al modello: i brani recuperati, la domanda, i comandi scritti in chat. Nessun giudizio qui.
Formati dei brani (RAGFlow 1.1.0): chat = «ID: n / ├── Title: … / └── Content: …» (chat_pipeline.go, kbPrompt); agente = «[ID:x] testo» (retrieval.go, renderChunks)."""
from __future__ import annotations
import re
from typing import List, Optional, Tuple

TAG = re.compile(r"<sources>(.*?)</sources>", re.S)
BLOCCO = re.compile(r"(?:^|\n)ID: \d+\n(?=[├└]── )")
AGENTE = re.compile(r"(?:^|\n)\[ID:[^\]\s]+\] ")
# dove finisce l'ultimo brano se il prompt non ha i tag <sources>: prompt di serie di RAGFlow e regole di citazione accodate
FINE = ("\n      The above is the knowledge base.", "Based on the provided document or chat history, add citations")
CITAZIONE = re.compile(r"[ \t]*\[ID:\s*[^\]]{1,64}\]|[ \t]*##\d+\$\$")
COMANDO = re.compile(r"^\s*(without eos|with eos|think deeper|online check|senza eos|con eos|controllo online)\s*:\s*(?=\S)", re.I)
MODI = {"without eos": "off", "senza eos": "off", "with eos": "on", "con eos": "on", "think deeper": "deep", "online check": "online", "controllo online": "online"}
CODA = re.compile(r"(.*\S)\s*([●○◉◍◈])\s*", re.S)                  # i segni di Dify in coda alla domanda (li mette la pagina Chat): senza parole, la ricerca trova gli stessi brani
SEGNI = {"●": "on", "○": "off", "◉": "deep", "◍": "online", "◈": "both"}


def _insieme(a: str, b: str) -> str:
    """Due comandi scritti davanti alla stessa domanda: think deeper e online check si sommano, «off» vince."""
    return "off" if "off" in (a, b) else "both" if "both" in (a, b) or {a, b} == {"deep", "online"} else b if a in ("", "on") else a
# il messaggio scritto dalla plugin: riga di stato (con i pulsanti), risposta, poi le sezioni. Nella storia torna solo la risposta, e la riga dice la scelta.
STATO = re.compile(r"\A\s*\*\*(With EOS|Without EOS|Con EOS|Senza EOS)\*\*([^\n]*)\n*(?:\[!\[[^\n]*\n*)?")
RAPPORTO = re.compile(r"(?:\A|\n)---\s*\n+(?=\*\*Was there enough|\*\*C'erano abbastanza|\*\*What EOS corrected|\*\*Che cosa EOS|#### )")
INVISIBILE = re.compile(r"\s*<!--.*?-->", re.S)


def testo(m: dict) -> str:
    c = m.get("content")
    if isinstance(c, list): return "\n".join(str(p.get("text") or "") for p in c if isinstance(p, dict) and p.get("type") == "text")
    return c if isinstance(c, str) else ""


def _taglia(s: str) -> str:
    for f in FINE: s = s.split(f, 1)[0]
    return re.sub(r"(\n+------\s*)+$", "", s.rstrip()).rstrip()


def _blocco(b: str) -> Optional[dict]:
    testa, sep, corpo = b.partition("└── Content:\n")
    if not sep: return None
    campi = dict(re.findall(r"^[├└]── ([^:\n]+): (.*)$", testa, re.M))
    t = _taglia(corpo)
    if not t: return None
    d: dict = {"content": t, "title": campi.pop("Title", ""), "metadata": {"doc_metadata": campi}}
    return d


def brani(sistema: str) -> Tuple[bool, List[dict]]:
    """(è la richiesta di una chat con fonti?, i brani). Con i tag <sources> è «sì» anche se non c'è nessun brano."""
    m = TAG.search(sistema); zona = m[1] if m else sistema
    if BLOCCO.search(zona): out = [d for d in map(_blocco, BLOCCO.split(zona)[1:]) if d]
    elif AGENTE.search(zona): out = [{"content": t, "title": ""} for t in map(_taglia, AGENTE.split(zona)[1:]) if t]
    else: out = [{"content": zona.strip(), "title": ""}] if m and zona.strip() else []
    return bool(m or out), out


def pulisci(messaggi: List[dict]) -> Tuple[List[dict], str, str, str, List[str]]:
    """(messaggi per il modello, domanda, modo scritto nella domanda, modo dell'ultima risposta, domande dell'utente).
    Comandi e segni si tolgono; dalle risposte di prima restano solo le parole della risposta."""
    out, scritto, stato, domande = [], "", "", []
    for m in messaggi:
        m = dict(m); t = testo(m)
        if m.get("role") == "user":
            scritto = ""
            while x := COMANDO.match(t): scritto, t = _insieme(scritto, MODI[x[1].lower()]), t[x.end():]
            if x := CODA.fullmatch(t): scritto, t = SEGNI[x[2]], x[1]
            domande.append(t.strip())
        elif m.get("role") == "assistant" and (x := STATO.match(t)):
            fondo, rete = "Think deeper" in x[2], "Online check" in x[2]
            stato = "off" if x[1] in ("Without EOS", "Senza EOS") else "both" if fondo and rete else "deep" if fondo else "online" if rete else "on"
            t = INVISIBILE.sub("", RAPPORTO.split(t[x.end():], 1)[0]).strip()
        else: out.append(m); continue
        if isinstance(m.get("content"), str): m["content"] = t
        out.append(m)
    return out, domande[-1] if domande else "", scritto, stato, domande


# i prompt di servizio di RAGFlow (riscrittura della domanda, suggerimenti) ricopiano la conversazione, rapporti compresi
CITATO = re.compile(r"\n---\s*\n+(?=\*\*Was there enough|\*\*C'erano abbastanza|\*\*What EOS corrected|\*\*Che cosa EOS|#### ).*?(?=\nUSER: |\nASSISTANT: |\n## |\Z)", re.S)
PULSANTI = re.compile(r"\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\) ?")


def senza_rapporti(messaggi: List[dict]) -> List[dict]:
    return [{**m, "content": PULSANTI.sub("", CITATO.sub("", m["content"]))} if isinstance(m.get("content"), str) and "[![" in m["content"] else m for m in messaggi]


def senza_citazioni(s: str) -> str: return CITAZIONE.sub("", s).strip()


def con_citazioni(risposta: str, v: dict, brani_ragflow: List[dict]) -> str:
    """Se la risposta non ha citazioni, RAGFlow ne infila dopo ogni frase del messaggio che somiglia a un brano, anche dentro il rapporto e i collegamenti
    (citation.go, InsertCitations). Basta un segno nel testo perché non lo faccia: quelli veri dalle prove di EOS, altrimenti uno invisibile."""
    if re.search(r"\[(?:ID:\s*)?\d+\]", risposta): return risposta
    posto = {d["content"].strip(): i for i, d in enumerate(brani_ragflow)}
    messi = 0
    for f in v["frasi"]:
        c = next((c for c in f["citazioni"] if c["testo"]), None)
        if f["stato"] != "verified" or not c: continue
        i = posto.get(v["documenti"][c["documento"]]["testo"].strip()); t = f["testo"].rstrip()
        if i is not None and t and t in risposta:
            fine = t[-1] if t[-1] in ".!?" else ""; risposta = risposta.replace(t, f"{t[:len(t) - len(fine)]} [ID:{i}]{fine}", 1); messi += 1
    return risposta if messi else risposta + " <!-- [ID:0] -->"


def senza_brani(messaggi: List[dict], via: set) -> List[dict]:
    """Toglie dal messaggio di sistema i brani con questi numeri (l'ordine di `brani`). Gli altri restano come li ha scritti RAGFlow, con il loro ID: le citazioni non si spostano."""
    if not via: return messaggi
    out = [dict(m) for m in messaggi]
    for m in out:
        if m.get("role") != "system" or not isinstance(m.get("content"), str): continue
        c = m["content"]; x = TAG.search(c); a, b = x.span(1) if x else (0, len(c)); z = c[a:b]; rx = BLOCCO if BLOCCO.search(z) else AGENTE if AGENTE.search(z) else None
        if rx is None: m["content"] = c[:a] + c[b:] if x and 0 in via else c; break
        I = [y.start() for y in rx.finditer(z)] + [len(z)]; n, pezzi = 0, [z[:I[0]]]
        for i, j in zip(I, I[1:]):
            p = z[i:j]; vero = _blocco(p.split("\n", 1)[1] if rx is BLOCCO and not p.startswith("ID: ") else p) if rx is BLOCCO else _taglia(rx.sub("", p, count=1))
            if not vero: pezzi.append(p); continue                           # senza testo: `brani` non lo conta
            if n in via:
                k = min((y for f in FINE if (y := p.find(f)) >= 0), default=-1); pezzi.append(p[k:] if k >= 0 else "")            # dopo l'ultimo brano restano le istruzioni di RAGFlow
            else: pezzi.append(p)
            n += 1
        m["content"] = c[:a] + "".join(pezzi) + c[b:]; break
    return out


def con_brani(messaggi: List[dict], extra: str) -> List[dict]:
    """Aggiunge brani al messaggio di sistema, dentro <sources> se c'è."""
    if not extra: return messaggi
    out = [dict(m) for m in messaggi]
    for m in out:
        if m.get("role") == "system" and isinstance(m.get("content"), str):
            c = m["content"]; k = c.find("</sources>")
            m["content"] = c[:k] + "\n\n" + extra + "\n" + c[k:] if k >= 0 else c + "\n\n" + extra
            break
    return out
