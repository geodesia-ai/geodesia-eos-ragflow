"""Le pagine della plugin (chat, grafo, pannello, laboratorio, memoria, cruscotto): file fissi su /ui, dati su /api. Stesse difese della plugin di Dify."""
from __future__ import annotations
import time
from pathlib import Path

from eos_core import archivio, esempi, servizio, sicurezza
from eos_core.documenti import leggi_documenti

WEB = Path(__file__).resolve().parent.parent / "web"
FISSI = {"grafo.js": "text/javascript; charset=utf-8", "app.js": "text/javascript; charset=utf-8", "app.css": "text/css; charset=utf-8", "hanken.woff2": "font/woff2", "newsreader.woff2": "font/woff2"}
PAGINE = {"chat", "pannello", "laboratorio", "memoria", "cruscotto", "grafo"}
LIMITI = {"chat": sicurezza.Limite(20, 60), "laboratorio": sicurezza.Limite(30, 60), "altro": sicurezza.Limite(240, 60)}


class Rifiuto(Exception):
    def __init__(self, stato: int, messaggio: str): self.stato, self.messaggio = stato, messaggio


def pagina(n: str):
    """(contenuto, tipo) oppure None."""
    if n in FISSI: return (WEB / n).read_bytes(), FISSI[n]
    return ((WEB / "guscio.html").read_bytes(), "text/html; charset=utf-8") if n in PAGINE else None


def _t(d: dict, k: str, n: int) -> str:
    v = d.get(k)
    if v is None: return ""
    if not isinstance(v, str) or len(v) > n: raise Rifiuto(400, f"invalid field: {k}")
    return v


def api(imp, az: str, d: dict) -> dict:
    f = {"pannello": _pannello, "laboratorio": _laboratorio, "esempi": lambda i, x: {"esempi": esempi.ESEMPI}, "memoria": _memoria, "rivedi": _rivedi, "cruscotto": _cruscotto, "sapere": _sapere, "costruzione": _costruzione, "domande": lambda i, x: {"domande": [y.strip()[:300] for y in i.domande.split("|") if y.strip()][:6]}}.get(az)
    if f is None: raise Rifiuto(404, "not found")
    if not LIMITI.get(az, LIMITI["altro"]).passa(): raise Rifiuto(429, "too many requests")
    return f(imp, d)


def _pannello(imp, d):
    i = _t(d, "id", 64)
    if not sicurezza.RE_ID.match(i): raise Rifiuto(400, "invalid link")
    v = archivio.Archivio(imp.memoria).carica(i)
    if v is None: raise Rifiuto(404, "panel not found or expired")
    return v


def _laboratorio(imp, d):
    q = _t(d, "domanda", 4000).strip(); a = _t(d, "risposta", 60000); g = d.get("documenti")
    if not q or not isinstance(g, list) or not 0 < len(g) <= 20: raise Rifiuto(400, "a question and 1 to 20 documents are required")
    docs = leggi_documenti([{"text": _t(x, "testo", 200000), "title": _t(x, "titolo", 1000), "valid_from": _t(x, "valido_dal", 10), "valid_to": _t(x, "valido_al", 10), "version": _t(x, "versione", 100), "source_id": _t(x, "fonte", 200)} for x in g if isinstance(x, dict)])
    v = servizio.valuta_e_mostra(imp.eos(), servizio.corpo_valuta(q, docs, a, app=imp.app, memoria=False, as_of=_t(d, "alla_data", 10)))           # niente memoria: una prova non sporca le fonti vere
    servizio.pubblica(imp.memoria, v, "", "laboratorio", 7)
    return v


def _memoria(imp, d):
    app = _t(d, "applicazione", 64) or imp.app
    if not servizio.RE_APP.match(app): raise Rifiuto(400, "invalid application name")
    eos, out = imp.eos(tentativi=1), {}
    for k, c in (("conflitti", "conflicts"), ("proposte", "proposals"), ("storia", "commits")):
        e = eos.conoscenza(c, app, limit=50); x = e.dati.get("data") if e.ok else None
        out[k] = {"dati": [y for y in x if isinstance(y, dict)] if isinstance(x, list) else [], "errore": "" if e.ok else f"{e.messaggio} ({e.codice})"}
    return out


def _sapere(imp, d):
    b = d.get("brano"); p = {k: v for k, v in (("documento", _t(d, "documento", 256)), ("argomento", _t(d, "argomento", 200)), ("cerca", _t(d, "cerca", 200)), ("brano", b if isinstance(b, int) and not isinstance(b, bool) and b > 0 else 0)) if v}
    e = imp.eos(tentativi=1).sapere(imp.app, **p)
    if not e.ok: raise Rifiuto(404 if e.stato == 404 else 502, "not found" if e.stato == 404 else f"{e.messaggio} ({e.codice})")
    return e.dati


def _rivedi(imp, d):
    dec, nome, mot, app, i = _t(d, "decisione", 20), _t(d, "nome", 60).strip(), _t(d, "motivo", 500).strip(), _t(d, "applicazione", 64) or imp.app, _t(d, "id", 200)
    if dec not in ("APPROVE", "REJECT") or not nome or not mot or not i or not servizio.RE_APP.match(app): raise Rifiuto(400, "name, reason and decision are required")
    e = imp.eos(tentativi=1).rivedi(i, {"decision": dec, "rationale": mot, "reviewer": {"kind": "human", "id": nome}, "application": app})
    if not e.ok: raise Rifiuto(502 if e.stato in (0, 401, 403) or e.stato >= 500 else 409, f"{e.messaggio} ({e.codice})")
    return {"fatto": True}


def _cruscotto(imp, d):
    c = archivio.cruscotto(archivio.Archivio(imp.memoria).indice())
    for x in c["righe"] + c["senza_fonti"]: x["collegamento"] = x["id"]
    return c


def _costruzione(imp, d):
    if not imp.eos_url or not imp.rf_key: return {"fase": "da_configurare", "documenti": []}
    eos = imp.eos(tentativi=1); w = imp.lavoro(eos).stato
    e = eos.chiama("GET", "/v2/knowledge/documents", parametri={"application": imp.app}, timeout=15); D = [x for x in e.dati["data"] if x.get("active", True)] if e.ok else []
    return {k: w[k] for k in ("fase", "ora", "errore", "pronti")} | {"totale": w["documenti"], "documenti": [{"titolo": x["title"], "brani": x.get("passages", 0), "nomi": x.get("recognised_names", [])[:8], "pronto": bool(x.get("revision"))} for x in D[:500]]}
