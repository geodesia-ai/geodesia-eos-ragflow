"""From Dify documents (output of the Knowledge Retrieval node), text or JSON, to the `documents` of /v2/evaluate and the `passages` of /v2/before-answer.
Only fields of the contract go through (an unknown field gives 400) and title, source, version and dates are kept: EOS judges better with titles, and
the order between two versions without dates is a random guess."""
from __future__ import annotations
import json, re
from datetime import date, datetime, timezone
from typing import Any, List, Optional

MAX_DOCUMENTS, MAX_TEXT, MAX_TOTAL = 64, 200_000, 1_500_000
_YMD = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:$|[T ])"); _GMA = re.compile(r"^(\d{1,2})[/.](\d{1,2})[/.](\d{4})$")


class InvalidDocuments(ValueError):
    pass


def data_ymd(x: Any) -> Optional[str]:
    """A date as YYYY-MM-DD, or None: never a guessed date. The "time" fields of Dify are seconds since 1970."""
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


def _one(d: Any) -> Optional[dict]:
    if isinstance(d, str): return {"text": d} if d.strip() else None
    if not isinstance(d, dict): return None
    text = next((d[k] for k in ("content", "text", "page_content") if isinstance(d.get(k), str) and d[k].strip()), None)
    if text is None: return None
    m = d.get("metadata") if isinstance(d.get("metadata"), dict) else {}; dm = m.get("doc_metadata") if isinstance(m.get("doc_metadata"), dict) else {}
    src = d.get("source") if isinstance(d.get("source"), dict) else {"id": d["source"]} if isinstance(d.get("source"), str) else {}
    # the customer may have named the metadata in Italian: those names are accepted too, case is ignored; what is written closest to the passage wins
    meta = {}
    for z in (m, dm, d, src):
        for k, v in z.items():
            if isinstance(k, str) and v not in (None, "", [], {}): meta[k.strip().lower().replace(" ", "_").replace("-", "_")] = v
    def first(*names): return next((meta[n] for n in names if n in meta), None)
    out: dict = {"text": text}
    for field, v in (("title", _s(first("title", "titolo", "document_name", "document_title", "name"))), ("label", _s(first("label", "etichetta", "section", "sezione")))):
        if v: out[field] = v
    vf, vt, pub = data_ymd(first("valid_from", "in_force_from", "valido_dal", "in_vigore_dal")), data_ymd(first("valid_to", "in_force_to", "valido_al", "in_vigore_al")), data_ymd(first("published_at", "published_on", "publication_date", "date", "pubblicato_il", "data_pubblicazione", "data"))
    if vf and vt and vf > vt: vf = vt = None                                          # impossible interval: better no date than a wrong one
    if vf: out["valid_from"] = vf
    if vt: out["valid_to"] = vt
    s = {}
    for field, v in (("id", _s(_s(first("source_id", "id_fonte", "fonte")) or _s(meta.get("source")) or src.get("id") or m.get("document_id") or m.get("document_name"), 256)), ("version", _s(first("version", "versione"), 128)),
                     ("ref", _s(first("ref", "url", "segment_id"), 512)), ("type", _s(first("kind", "source_type", "tipo") or src.get("type"), 64)), ("authority", _s(first("authority", "autorita", "autorità"), 128)), ("published_at", pub or vf)):
        if v: s[field] = v
    if s: out["source"] = s
    row = text.split("\n", 1)[0].strip()                                                  # a passage that starts with "Law — Article 33 — title": that is the most precise title
    if " — " in row and len(row) <= 400 and text.split("\n", 1)[-1].strip() and "\n" in text:
        out["title"] = row; out["text"] = text.split("\n", 1)[1].lstrip("\n")                    # the title goes in its own field: inside the text EOS takes it for a claim and finds conflicts between "Recital 54" and "Recital 102"
    if "label" not in out:                                                                  # the sufficiency threshold is measured with title AND label: without them EOS declares it not valid
        pz = out.get("title", "").split(" — "); et = pz[1] if len(pz) > 1 else s.get("ref") or s.get("version") or ""
        if et: out["label"] = et[:200]
    return out


def read_documents(x: Any) -> List[dict]:
    """→ documents for EOS, without identical duplicates. InvalidDocuments if the input is too large or unreadable."""
    if isinstance(x, str):
        t = x.strip()
        if t[:1] in "[{":
            try: x = json.loads(t)
            except ValueError: x = [t]
        else: x = [t] if t else []
    if isinstance(x, dict):
        for k in ("result", "documents", "documents", "passages", "context"):
            if isinstance(x.get(k), list): x = x[k]; break
        else: x = [x]
    if x is None: return []
    if not isinstance(x, (list, tuple)): raise InvalidDocuments("documents must be a list or a text")
    flat: List[Any] = []
    for v in x: flat.extend(v) if isinstance(v, (list, tuple)) else flat.append(v)           # two searches joined: a list of lists
    out, seen, tot = [], set(), 0
    for d in flat:
        u = _one(d)
        if u is None: continue
        if len(u["text"]) > MAX_TEXT: raise InvalidDocuments(f"a document exceeds {MAX_TEXT} characters")
        f = json.dumps({k: v for k, v in u.items() if k != "source"} | {"v": u.get("source", {}).get("version")}, sort_keys=True, ensure_ascii=False)
        if f in seen: continue
        seen.add(f); tot += len(u["text"]); out.append(u)
        if len(out) > MAX_DOCUMENTS: raise InvalidDocuments(f"more than {MAX_DOCUMENTS} documents")
        if tot > MAX_TOTAL: raise InvalidDocuments(f"the documents exceed {MAX_TOTAL} characters")
    return out


def for_before(docs: List[dict]) -> List[dict]:
    """The same documents in the form of BeforeAnswerPassage (flat fields)."""
    out = []
    for i, d in enumerate(docs):
        s = d.get("source", {}); p = {"text": d["text"], "id": i}
        for k, v in (("title", d.get("title")), ("label", d.get("label")), ("valid_from", d.get("valid_from")), ("valid_to", d.get("valid_to")), ("document_id", s.get("id")), ("version", s.get("version")), ("date", s.get("published_at"))):
            if v: p[k] = v
        out.append(p)
    return out
