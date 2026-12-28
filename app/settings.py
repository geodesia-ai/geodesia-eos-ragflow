"""Settings (environment variables) and the storage of the plugin (files in a folder)."""
from __future__ import annotations
import hashlib, os, threading
from pathlib import Path

from eos_core import registry
from eos_core.client import EosClient
from eos_core.service import application


class Storage:
    """get/set/exist/delete on files: the shape that archive.py expects."""
    def __init__(self, folder: str):
        self.d = Path(folder); self.d.mkdir(parents=True, exist_ok=True)

    def _f(self, k: str) -> Path: return self.d / hashlib.sha256(k.encode()).hexdigest()
    def exist(self, k: str) -> bool: return self._f(k).exists()
    def get(self, k: str) -> bytes: return self._f(k).read_bytes()
    def set(self, k: str, v: bytes):
        t = self._f(k).with_suffix(f".{threading.get_ident()}"); t.write_bytes(v); os.replace(t, self._f(k))
    def delete(self, k: str): self._f(k).unlink(missing_ok=True)


class Settings:
    def __init__(self, env=os.environ):
        v = lambda k, d="": str(env.get(k) or d).strip()
        self.eos_url, self.eos_key = v("EOS_URL"), v("EOS_KEY")
        self.llm_url, self.llm_key = v("LLM_URL").rstrip("/"), v("LLM_KEY")
        self.key = v("PLUGIN_KEY")
        self.rf_url, self.rf_key = v("RAGFLOW_URL", "http://ragflow-cpu:9380/api/v1"), v("RAGFLOW_KEY")
        self.app = application(v("EOS_APPLICATION", "ragflow"))
        self.pages = v("PAGES_URL", "http://127.0.0.1:8780").rstrip("/")
        try: self.days = max(1, min(365, int(v("PANEL_DAYS", "30"))))
        except ValueError: self.days = 30
        self.chat_switch = v("EOS_CHAT_SWITCH", "true").lower() not in ("false", "0", "no", "off")
        self.chat, self.questions = v("RAGFLOW_CHAT"), v("SUGGESTED_QUESTIONS")
        self.online = v("ONLINE_CHECK", "choose").lower()                  # choose | always | never
        if self.online not in ("choose", "always", "never"): raise ValueError("ONLINE_CHECK must be choose, always or never")
        self.memory = Storage(v("DATA_DIR", "/data"))
        self._rf = None

    def online_result(self, asked: bool) -> bool:
        """"Online check" for this answer: `never` wins over everything, `always` keeps it on."""
        return self.online == "always" or self.online != "never" and asked

    def eos(self, **k) -> EosClient: return EosClient(self.eos_url, self.eos_key, **k)

    def ragflow(self):
        """The reader of the datasets (only one), or None without a RAGFlow API key."""
        if self._rf is None and self.rf_key: self._rf = registry.RagflowDocuments(self.rf_url, self.rf_key)
        return self._rf

    def job(self, e: EosClient):
        return registry.start(e, self.app, self.ragflow()) if self.rf_key else None


def try_it(cfg) -> list:
    """The problems, in order, in the words of the person who has to fix them (in Dify they are checked when the credentials are saved)."""
    try: e = cfg.eos(timeout=20, attempts=1)
    except ValueError as x: return [f"EOS_URL: {x}"]
    r = e.capabilities()
    if not r.ok: return [f"EOS_URL: nobody answers at {e.url} ({r.code})" if r.state == 0 else f"EOS_KEY: refused by EOS ({r.code})" if r.state in (401, 403) else f"EOS: {r.message} ({r.code})"]
    r = e.call("GET", "/v2/knowledge/documents", params={"application": cfg.app}, timeout=20)
    if not r.ok and not (r.code == "store_disabled" and "no memory for this application" in r.message): return [f"EOS graph: EOS 1.5 or newer with the memory on is needed ({r.code})"]
    if not cfg.rf_key: return ["RAGFLOW_KEY: missing; it is needed to build the graph from your documents"]
    try: cfg.ragflow().ask("GET", "datasets", params={"page": 1, "page_size": 1})
    except Exception as x: return [f"RAGFLOW_KEY or RAGFLOW_URL: RAGFlow did not accept them ({type(x).__name__})"]           # noqa: BLE001
    return []
