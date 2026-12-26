"""Impostazioni (variabili d'ambiente) e la memoria del plugin (file in una cartella)."""
from __future__ import annotations
import hashlib, os, threading
from pathlib import Path

from eos_core import registro
from eos_core.client import EosClient
from eos_core.servizio import applicazione


class Memoria:
    """get/set/exist/delete su file: la forma che archivio.py si aspetta."""
    def __init__(self, cartella: str):
        self.d = Path(cartella); self.d.mkdir(parents=True, exist_ok=True)

    def _f(self, k: str) -> Path: return self.d / hashlib.sha256(k.encode()).hexdigest()
    def exist(self, k: str) -> bool: return self._f(k).exists()
    def get(self, k: str) -> bytes: return self._f(k).read_bytes()
    def set(self, k: str, v: bytes):
        t = self._f(k).with_suffix(f".{threading.get_ident()}"); t.write_bytes(v); os.replace(t, self._f(k))
    def delete(self, k: str): self._f(k).unlink(missing_ok=True)


class Impostazioni:
    def __init__(self, env=os.environ):
        v = lambda k, d="": str(env.get(k) or d).strip()
        self.eos_url, self.eos_key = v("EOS_URL"), v("EOS_KEY")
        self.llm_url, self.llm_key = v("LLM_URL").rstrip("/"), v("LLM_KEY")
        self.chiave = v("PLUGIN_KEY")
        self.rf_url, self.rf_key = v("RAGFLOW_URL", "http://ragflow-cpu:9380/api/v1"), v("RAGFLOW_KEY")
        self.app = applicazione(v("EOS_APPLICATION", "ragflow"))
        self.pagine = v("PAGES_URL", "http://127.0.0.1:8780").rstrip("/")
        self.lingua = v("EOS_LANGUAGE", "en")
        try: self.giorni = max(1, min(365, int(v("PANEL_DAYS", "30"))))
        except ValueError: self.giorni = 30
        self.scelta_in_chat = v("EOS_CHAT_SWITCH", "true").lower() not in ("false", "0", "no", "off")
        self.chat, self.domande = v("RAGFLOW_CHAT"), v("SUGGESTED_QUESTIONS")
        self.online = v("ONLINE_CHECK", "choose").lower()                  # choose | always | never
        if self.online not in ("choose", "always", "never"): raise ValueError("ONLINE_CHECK must be choose, always or never")
        self.memoria = Memoria(v("DATA_DIR", "/data"))
        self._rf = None

    def in_rete(self, chiesto: bool) -> bool:
        """«Online check» per questa risposta: `never` vince su tutto, `always` lo accende sempre."""
        return self.online == "always" or self.online != "never" and chiesto

    def eos(self, **k) -> EosClient: return EosClient(self.eos_url, self.eos_key, **k)

    def ragflow(self):
        """Il lettore dei dataset (uno solo), o None senza API key di RAGFlow."""
        if self._rf is None and self.rf_key: self._rf = registro.RagflowDocumenti(self.rf_url, self.rf_key)
        return self._rf

    def lavoro(self, e: EosClient):
        return registro.avvia(e, self.app, self.ragflow()) if self.rf_key else None


def prova(imp) -> list:
    """I problemi, in ordine, con le parole di chi deve risolverli (in Dify si controllano salvando le credenziali)."""
    try: e = imp.eos(timeout=20, tentativi=1)
    except ValueError as x: return [f"EOS_URL: {x}"]
    r = e.capacita()
    if not r.ok: return [f"EOS_URL: nobody answers at {e.url} ({r.codice})" if r.stato == 0 else f"EOS_KEY: refused by EOS ({r.codice})" if r.stato in (401, 403) else f"EOS: {r.messaggio} ({r.codice})"]
    r = e.chiama("GET", "/v2/knowledge/documents", parametri={"application": imp.app}, timeout=20)
    if not r.ok and not (r.codice == "store_disabled" and "no memory for this application" in r.messaggio): return [f"EOS graph: EOS 1.5 or newer with the memory on is needed ({r.codice})"]
    if not imp.rf_key: return ["RAGFLOW_KEY: missing; it is needed to build the graph from your documents"]
    try: imp.ragflow().chiedi("GET", "datasets", params={"page": 1, "page_size": 1})
    except Exception as x: return [f"RAGFLOW_KEY or RAGFLOW_URL: RAGFlow did not accept them ({type(x).__name__})"]           # noqa: BLE001
    return []
