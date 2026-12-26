"""Dai documenti di Dify (uscita del nodo Knowledge Retrieval), da testo o da JSON, ai `documents` di /v2/evaluate e ai `passages` di /v2/before-answer.
Passano solo campi del contratto (un campo sconosciuto dà 400) e si conservano titolo, fonte, versione e date: EOS giudica meglio con i titoli, e
l'ordine tra due versioni senza date è indovinato a caso."""
from __future__ import annotations
import json, re
from datetime import date, datetime, timezone
from typing import Any, List, Optional

MAX_DOCUMENTI, MAX_TESTO, MAX_TOTALE = 64, 200_000, 1_500_000
_YMD = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:$|[T ])"); _GMA = re.compile(r"^(\d{1,2})[/.](\d{1,2})[/.](\d{4})$")


class DocumentiNonValidi(ValueError):
    pass


def data_ymd(x: Any) -> Optional[str]:
    """Data in AAAA-MM-GG, oppure None: mai una data indovinata. I campi «time» di Dify sono secondi dal 1970."""
    if isinstance(x, bool) or x is None: return None
    try:
        if isinstance(x, (int, float)) or (isinstance(x, str) and re.fullmatch(r"\d{9,10}(\.\d+)?", x.strip())): return datetime.fromtimestamp(float(x), timezone.utc).date().isoformat()
        s = str(x).strip(); m = _YMD.match(s)
        if m: return date(int(m[1]), int(m[2]), int(m[3])).isoformat()
        m = _GMA.match(s)
        if m: return date(int(m[3]), int(m[2]), int(m[1])).isoformat()
    except (ValueError, OverflowError, OSError): pass
    return None


def _s(x: Any, n: int = 1000) -> Optional[str]:
    if x is None or isinstance(x, (dict, list, bool)): return None
    s = str(x).strip(); return s[:n] or None


def _uno(d: Any) -> Optional[dict]:
    if isinstance(d, str): return {"text": d} if d.strip() else None
    if not isinstance(d, dict): return None
    testo = next((d[k] for k in ("content", "text", "page_content") if isinstance(d.get(k), str) and d[k].strip()), None)
    if testo is None: return None
    m = d.get("metadata") if isinstance(d.get("metadata"), dict) else {}; dm = m.get("doc_metadata") if isinstance(m.get("doc_metadata"), dict) else {}
    src = d.get("source") if isinstance(d.get("source"), dict) else {"id": d["source"]} if isinstance(d.get("source"), str) else {}
    # nomi dei metadati anche in italiano, maiuscole ignorate; vince ciò che è scritto più vicino al brano
    tutti = {}
    for z in (m, dm, d, src):
        for k, v in z.items():
            if isinstance(k, str) and v not in (None, "", [], {}): tutti[k.strip().lower().replace(" ", "_").replace("-", "_")] = v
    def primo(*nomi): return next((tutti[n] for n in nomi if n in tutti), None)
    out: dict = {"text": testo}
    for campo, v in (("title", _s(primo("title", "titolo", "document_name", "document_title", "name"))), ("label", _s(primo("label", "etichetta", "sezione", "section")))):
        if v: out[campo] = v
    vf, vt, pub = data_ymd(primo("valid_from", "valido_dal", "in_vigore_dal")), data_ymd(primo("valid_to", "valido_al", "in_vigore_al")), data_ymd(primo("published_at", "pubblicato_il", "data", "date", "data_pubblicazione"))
    if vf and vt and vf > vt: vf = vt = None                                          # intervallo impossibile: meglio nessuna data che una sbagliata
    if vf: out["valid_from"] = vf
    if vt: out["valid_to"] = vt
    s = {}
    for campo, v in (("id", _s(primo("source_id", "id_fonte", "fonte") or src.get("id") or m.get("document_id") or m.get("document_name"), 256)), ("version", _s(primo("version", "versione"), 128)),
                     ("ref", _s(primo("ref", "url", "segment_id"), 512)), ("type", _s(primo("tipo", "source_type") or src.get("type"), 64)), ("authority", _s(primo("authority", "autorita", "autorità"), 128)), ("published_at", pub or vf)):
        if v: s[campo] = v
    if s: out["source"] = s
    riga = testo.split("\n", 1)[0].strip()                                                  # brano che comincia con «Legge — Article 33 — titolo»: è il titolo più preciso
    if " — " in riga and len(riga) <= 400 and testo.split("\n", 1)[-1].strip() and "\n" in testo:
        out["title"] = riga; out["text"] = testo.split("\n", 1)[1].lstrip("\n")                    # il titolo va nel suo campo: nel testo EOS lo prende per un'affermazione e trova conflitti tra «Recital 54» e «Recital 102»
    if "label" not in out:                                                                  # la soglia di sufficienza è misurata con titolo ED etichetta: senza, EOS la dichiara non valida
        pz = out.get("title", "").split(" — "); et = pz[1] if len(pz) > 1 else s.get("ref") or s.get("version") or ""
        if et: out["label"] = et[:200]
    return out


def leggi_documenti(x: Any) -> List[dict]:
    """→ documenti per EOS, senza doppioni identici. DocumentiNonValidi se l'ingresso è troppo grande o illeggibile."""
    if isinstance(x, str):
        t = x.strip()
        if t[:1] in "[{":
            try: x = json.loads(t)
            except ValueError: x = [t]
        else: x = [t] if t else []
    if isinstance(x, dict):
        for k in ("result", "documents", "documenti", "passages", "context"):
            if isinstance(x.get(k), list): x = x[k]; break
        else: x = [x]
    if x is None: return []
    if not isinstance(x, (list, tuple)): raise DocumentiNonValidi("documents must be a list or a text")
    piatti: List[Any] = []
    for v in x: piatti.extend(v) if isinstance(v, (list, tuple)) else piatti.append(v)           # due ricerche unite: lista di liste
    out, visti, tot = [], set(), 0
    for d in piatti:
        u = _uno(d)
        if u is None: continue
        if len(u["text"]) > MAX_TESTO: raise DocumentiNonValidi(f"a document exceeds {MAX_TESTO} characters")
        f = json.dumps({k: v for k, v in u.items() if k != "source"} | {"v": u.get("source", {}).get("version")}, sort_keys=True, ensure_ascii=False)
        if f in visti: continue
        visti.add(f); tot += len(u["text"]); out.append(u)
        if len(out) > MAX_DOCUMENTI: raise DocumentiNonValidi(f"more than {MAX_DOCUMENTI} documents")
        if tot > MAX_TOTALE: raise DocumentiNonValidi(f"the documents exceed {MAX_TOTALE} characters")
    return out


def per_prima(docs: List[dict]) -> List[dict]:
    """Gli stessi documenti nella forma di BeforeAnswerPassage (campi piatti)."""
    out = []
    for i, d in enumerate(docs):
        s = d.get("source", {}); p = {"text": d["text"], "id": i}
        for k, v in (("title", d.get("title")), ("label", d.get("label")), ("valid_from", d.get("valid_from")), ("valid_to", d.get("valid_to")), ("document_id", s.get("id")), ("version", s.get("version")), ("date", s.get("published_at"))):
            if v: p[k] = v
        out.append(p)
    return out
