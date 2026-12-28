"""Il grafo si costruisce da solo: ogni documento dei dataset di RAGFlow entra intero nel grafo di EOS (titolo, nomi, brani -> frasi e affermazioni).
Un solo lavoratore in sottofondo per configurazione: parte alla prima domanda o aprendo le pagine, poi riguarda ogni minuto. Nuovi, cambiati e tolti si aggiornano da soli.
Non solleva mai: un problema diventa uno stato e un avviso."""
from __future__ import annotations
import base64, threading, time
from typing import Iterable, List, Optional
import httpx
from .client import EosClient, controlla_indirizzo

OGNI, LOTTO, PAGINE, SEGNO = 60.0, 50, 20000, "ragflow:"
_serratura = threading.Lock(); _lavori: dict = {}

ORIGINALI, PESO, INSIEME = {"pdf": "pdf", "html": "html", "htm": "html", "md": "markdown", "markdown": "markdown"}, 11_000_000, 2000      # il file più grande che si manda; i brani nella chiamata che porta il file


def originale(nome: str, dati: bytes) -> Optional[dict]:
    """Il file come lo vuole EOS (titoli, pagine e tabelle si leggono da lì), None se non è di un tipo che EOS legge."""
    tipo = "pdf" if dati[:5] == b"%PDF-" else ORIGINALI.get(nome.rsplit(".", 1)[-1].lower())
    if not tipo or (tipo == "pdf") != (dati[:5] == b"%PDF-") or not dati.strip() or len(dati) > PESO: return None
    return {"kind": tipo, "content": base64.b64encode(dati).decode() if tipo == "pdf" else dati.decode("utf-8", "replace")}


def scarica(c: httpx.Client, via: str, **k) -> bytes:
    """Un file, senza mai tenerne in memoria più di quanto EOS accetta."""
    with c.stream("GET", via, timeout=60, **k) as r:
        r.raise_for_status(); parti, n = [], 0
        for b in r.iter_bytes():
            n += len(b); parti.append(b)
            if n > PESO: raise ValueError("file_too_large")
    return b"".join(parti)



class RagflowDocumenti:
    """Lettura dei dataset di RAGFlow con una API key di RAGFlow (REST /api/v1). L'identificativo di un documento è il metadato source_id, altrimenti il suo
    nome: è l'unica cosa che accompagna i brani nel prompt della chat di RAGFlow."""
    def __init__(self, url: str, chiave: str, transport: Optional[httpx.BaseTransport] = None):
        self.c = httpx.Client(base_url=controlla_indirizzo(url), headers={"Authorization": "Bearer " + (chiave or "").strip()}, timeout=20, trust_env=False, transport=transport)
        self.noti: dict = {}                                            # titolo -> {basi, source_id, valid_from, valid_to}: serve a date e isolamento tra dataset

    def chiedi(self, metodo: str, via: str, **k):
        r = self.c.request(metodo, via, **k); r.raise_for_status(); d = r.json()
        if d.get("code", 0) != 0: raise RuntimeError(f"ragflow_{d.get('code')}")                    # RAGFlow risponde 200 anche agli errori
        return d.get("data")

    def _pagine(self, via: str, campo: str = "", passo: int = 100):
        p = 1
        while True:
            d = self.chiedi("GET", via, params={"page": p, "page_size": passo}); x = d.get(campo) if campo and isinstance(d, dict) else d
            if not x: return
            yield from x
            if len(x) < passo: return
            p += 1

    def elenco(self) -> List[dict]:
        out: dict = {}; noti: dict = {}
        for b in self._pagine("datasets"):
            for x in self._pagine(f"datasets/{b['id']}/documents", "docs"):
                nome = str(x.get("name") or x["id"]); m = x.get("meta_fields") or x.get("metadata") or {}
                m = {str(k).lower(): v for k, v in m.items() if v} if isinstance(m, dict) else {}
                i = str(m.get("source_id") or m.get("id_fonte") or nome)[:256]
                noti.setdefault(nome, {"basi": set(), "id": i, "meta": {k: str(m[k]) for k in ("valid_from", "valid_to", "version") if k in m}})["basi"].add(b["id"])
                if x.get("ingestion_status") != "COMPLETED" or str(x.get("status", "1")) == "0": continue
                d = out.setdefault(i, {"id": i, "title": str(m.get("title") or nome)[:512], "parti": [], "file": nome})
                d["parti"].append((b["id"], x["id"], f"{x.get('chunk_count')}:{x.get('token_count')}:{x.get('update_time')}"))
        self.noti = noti
        for d in out.values(): d["revision"] = (SEGNO + "2:" + ",".join(sorted(p[2] for p in d["parti"])))[:200]
        return list(out.values())

    def brani(self, d: dict) -> List[str]:
        return [y["content"][:50000] for b, x, _ in d["parti"] for y in self._pagine(f"datasets/{b}/documents/{x}/chunks", "chunks")
                if y.get("available", True) not in (False, 0) and str(y.get("content") or "").strip()]

    def originale(self, d: dict) -> Optional[dict]:
        """Il file caricato in RAGFlow. None = non c'è o non si legge, e bastano i brani."""
        if len(d["parti"]) != 1 or d.get("file", "").rsplit(".", 1)[-1].lower() not in ORIGINALI: return None
        try: b, x, _ = d["parti"][0]; return originale(d["file"], scarica(self.c, f"datasets/{b}/documents/{x}"))
        except (httpx.HTTPError, httpx.InvalidURL, ValueError): return None


class Lavoro:
    def __init__(self, eos: EosClient, app: str, rf: RagflowDocumenti):
        self.eos, self.app, self.rf, self.prima, self.vivo = eos, app, rf, set(), False
        self.stato: dict = {"fase": "in_attesa", "documenti": 0, "pronti": 0, "ora": "", "errore": "", "pronti_id": set(), "finito": 0.0}

    intero = legge = True                                            # legge: EOS sa leggere il file originale (dalla 1.14)

    def _manda(self, d: dict) -> None:
        r = self.eos.chiama("PUT", "/v2/knowledge/documents", {"application": self.app, "documents": [d]}, timeout=330 if "original" in d else 120)
        if not r.ok and "original" in d and r.codice not in ("eos_unreachable", "unauthorized", "invalid_api_key"):                                       # un file che EOS non legge non ferma il caricamento: restano i brani
            if r.codice == "unknown_field" and r.param.endswith("original"): self.legge = False
            P = d["passages"]; fine = {k: d[k] for k in ("revision", "complete") if k in d}; base = {k: x for k, x in d.items() if k not in ("original", "revision", "complete")}
            for k in range(0, len(P), LOTTO): self._manda({**base, "passages": P[k:k + LOTTO], "append": k > 0, **(fine if k + LOTTO >= len(P) else {"complete": False} if self.intero else {})})
            return
        if r.codice == "unknown_field" and "complete" in d: self.intero = False; return self._manda({k: x for k, x in d.items() if k != "complete"})      # EOS che non sa tenere il testo vecchio fino all'ultimo pezzo
        if not r.ok: raise RuntimeError(r.codice)

    def giro(self) -> None:
        """Una passata completa. La versione si scrive solo con l'ultimo lotto: un documento interrotto a metà risulta non finito e si riprende."""
        s = self.stato
        try:
            s.update(fase="legge", errore=""); e = self.eos.chiama("GET", "/v2/knowledge/documents", parametri={"application": self.app}, timeout=30)
            if not e.ok and e.codice != "store_disabled": raise RuntimeError(e.codice)     # store_disabled = applicazione ancora senza grafo: è la prima volta
            noti = {x["id"]: x for x in e.dati["data"]} if e.ok else {}; D = self.rf.elenco()
            fatto = lambda d: (n := noti.get(d["id"])) is not None and n.get("active", True) and n.get("revision") == d["revision"] and n["title"] == d["title"]
            s.update(documenti=len(D), pronti_id={d["id"] for d in D if fatto(d)}); s["pronti"] = len(s["pronti_id"]); fare = [d for d in D if not fatto(d)]
            while fare:
                fare.sort(key=lambda d: d["id"] not in self.prima); d = fare.pop(0); s.update(fase="costruisce", ora=d["title"]); P = self.rf.brani(d)       # prima i documenti della domanda in corso
                base = {"id": d["id"], "title": d["title"], "text": "\n".join(P)[:PAGINE]}
                o = self.rf.originale(d) if self.legge and P else None; k = 0
                while k < max(1, len(P)):
                    passo = INSIEME if o else LOTTO; fine = k + passo >= len(P); s["ora"] = f"{d['title']} ({min(k + passo, len(P))}/{len(P)})"; self._manda({**base, "passages": P[k:k + passo], "append": k > 0, **({"original": o} if o else {}), **({"revision": d["revision"]} if fine else {"complete": False} if self.intero else {})}); k += passo; o = None
                s["pronti_id"].add(d["id"]); s["pronti"] += 1
            vivi = {d["id"] for d in D}
            for n in noti.values():                                                  # tolti da RAGFlow: non si cancellano, ma non contano più
                if n["id"] not in vivi and n.get("active") and str(n.get("revision") or "").startswith(SEGNO): self._manda({"id": n["id"], "title": n["title"], "names": n.get("names") or [], "revision": n["revision"], "active": False})
            s.update(fase="pronto", ora="")
        except Exception as e:                                                       # noqa: BLE001 - si riprova al giro dopo
            s.update(fase="errore", ora="", errore=str(e)[:80] if isinstance(e, RuntimeError) else type(e).__name__)
        s["finito"] = time.monotonic()

    def _sempre(self, k: tuple) -> None:
        while _lavori.get(k) is self: self.giro(); time.sleep(OGNI)


def avvia(eos: EosClient, app: str, rf: RagflowDocumenti) -> Lavoro:
    """Il lavoratore di questa configurazione, acceso se non lo è già. Una configurazione nuova della stessa applicazione spegne quella di prima."""
    k = (eos.url, app, str(rf.c.base_url))
    with _serratura:
        w = _lavori.get(k)
        if w is None or w.eos._chiave != eos._chiave or w.rf.c.headers["authorization"] != rf.c.headers["authorization"]:
            _lavori.clear(); w = _lavori[k] = Lavoro(eos, app, rf)
        if not w.vivo: w.vivo = True; threading.Thread(target=w._sempre, args=(k,), daemon=True).start()
    return w


def aspetta(w: Lavoro, fonti: Iterable[str], secondi: float = 10.0) -> List[str]:
    """Dà precedenza ai documenti della domanda e li aspetta per poco; poi un avviso dice che cosa manca ancora."""
    ids = {str(x) for x in fonti if x}; w.prima |= ids; fine = time.monotonic() + secondi
    while time.monotonic() < fine:
        s = w.stato
        if s["fase"] in ("pronto", "errore") or (s["fase"] == "costruisce" and ids <= s["pronti_id"]): break
        time.sleep(.2)
    s = w.stato
    return [f"plugin:grafo_non_aggiornato:{s['errore']}"] if s["fase"] == "errore" else [] if s["fase"] == "pronto" or (ids and ids <= s["pronti_id"]) else [f"plugin:grafo_in_costruzione:{s['pronti']}/{s['documenti']}"]
