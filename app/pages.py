"""The pages of the plugin (chat, graph, panel, lab, memory, dashboard): fixed files on /ui, data on /api. Same protection as the Dify plugin."""
from __future__ import annotations
import time
from pathlib import Path

from eos_core import archive, examples, service, security
from eos_core.documents import read_documents

WEB = Path(__file__).resolve().parent.parent / "web"
FIXED = {"graph.js": "text/javascript; charset=utf-8", "app.js": "text/javascript; charset=utf-8", "app.css": "text/css; charset=utf-8", "hanken.woff2": "font/woff2", "newsreader.woff2": "font/woff2"}
PAGES = {"chat", "panel", "lab", "memory", "dashboard", "graph"}
LIMITS = {"chat": security.Limit(20, 60), "lab": security.Limit(30, 60), "other": security.Limit(240, 60)}


class Refusal(Exception):
    def __init__(self, state: int, message: str): self.state, self.message = state, message


def page(n: str):
    """(content, type) or None."""
    if n in FIXED: return (WEB / n).read_bytes(), FIXED[n]
    return ((WEB / "shell.html").read_bytes(), "text/html; charset=utf-8") if n in PAGES else None


def _t(d: dict, k: str, n: int) -> str:
    v = d.get(k)
    if v is None: return ""
    if not isinstance(v, str) or len(v) > n: raise Refusal(400, f"invalid field: {k}")
    return v


def api(cfg, az: str, d: dict) -> dict:
    f = {"panel": _panel, "lab": _lab, "examples": lambda i, x: {"examples": examples.EXAMPLES}, "memory": _memory, "review": _review, "dashboard": _dashboard, "knowledge": _knowledge, "building": _building, "questions": lambda i, x: {"questions": [y.strip()[:300] for y in i.questions.split("|") if y.strip()][:6]}}.get(az)
    if f is None: raise Refusal(404, "not found")
    if not LIMITS.get(az, LIMITS["other"]).passes(): raise Refusal(429, "too many requests")
    return f(cfg, d)


def _panel(cfg, d):
    i = _t(d, "id", 64)
    if not security.RE_ID.match(i): raise Refusal(400, "invalid link")
    v = archive.Archive(cfg.memory).load(i)
    if v is None: raise Refusal(404, "panel not found or expired")
    return v


def _lab(cfg, d):
    q = _t(d, "question", 4000).strip(); a = _t(d, "answer", 60000); g = d.get("documents")
    if not q or not isinstance(g, list) or not 0 < len(g) <= 20: raise Refusal(400, "a question and 1 to 20 documents are required")
    docs = read_documents([{"text": _t(x, "text", 200000), "title": _t(x, "title", 1000), "valid_from": _t(x, "valid_from", 10), "valid_to": _t(x, "valid_to", 10), "version": _t(x, "version", 100), "source_id": _t(x, "source", 200)} for x in g if isinstance(x, dict)])
    v = service.evaluate_and_show(cfg.eos(), service.evaluation_body(q, docs, a, app=cfg.app, memory=False, as_of=_t(d, "as_of", 10)))           # no memory: a try does not touch the real sources
    service.publish(cfg.memory, v, "", "lab", 7)
    return v


def _memory(cfg, d):
    app = _t(d, "application", 64) or cfg.app
    if not service.RE_APP.match(app): raise Refusal(400, "invalid application name")
    eos, out = cfg.eos(attempts=1), {}
    for k, c in (("conflicts", "conflicts"), ("proposals", "proposals"), ("history", "commits")):
        e = eos.knowledge_section(c, app, limit=50); x = e.payload.get("data") if e.ok else None
        out[k] = {"payload": [y for y in x if isinstance(y, dict)] if isinstance(x, list) else [], "error": "" if e.ok else f"{e.message} ({e.code})"}
    return out


def _knowledge(cfg, d):
    b = d.get("passage"); p = {k: v for k, v in (("document", _t(d, "document", 256)), ("topic", _t(d, "topic", 200)), ("search", _t(d, "search", 200)), ("passage", b if isinstance(b, int) and not isinstance(b, bool) and b > 0 else 0)) if v}
    e = cfg.eos(attempts=1).knowledge(cfg.app, **p)
    if not e.ok: raise Refusal(404 if e.state == 404 else 502, "not found" if e.state == 404 else f"{e.message} ({e.code})")
    return e.payload


def _review(cfg, d):
    dec, name, mot, app, i = _t(d, "decision", 20), _t(d, "name", 60).strip(), _t(d, "reason", 500).strip(), _t(d, "application", 64) or cfg.app, _t(d, "id", 200)
    if dec not in ("APPROVE", "REJECT") or not name or not mot or not i or not service.RE_APP.match(app): raise Refusal(400, "name, reason and decision are required")
    e = cfg.eos(attempts=1).review(i, {"decision": dec, "rationale": mot, "reviewer": {"kind": "human", "id": name}, "application": app})
    if not e.ok: raise Refusal(502 if e.state in (0, 401, 403) or e.state >= 500 else 409, f"{e.message} ({e.code})")
    return {"done": True}


def _dashboard(cfg, d):
    c = archive.dashboard(archive.Archive(cfg.memory).index())
    for x in c["rows"] + c["without_sources"]: x["link"] = x["id"]
    return c


def _building(cfg, d):
    if not cfg.eos_url or not cfg.rf_key: return {"phase": "not_configured", "documents": []}
    eos = cfg.eos(attempts=1); w = cfg.job(eos).state
    e = eos.call("GET", "/v2/knowledge/documents", params={"application": cfg.app}, timeout=15); D = [x for x in e.payload["data"] if x.get("active", True)] if e.ok else []
    return {k: w[k] for k in ("phase", "now_at", "error", "ready_count")} | {"total": w["documents"], "documents": [{"title": x["title"], "passages": x.get("passages", 0), "names": x.get("recognised_names", [])[:8], "ready": bool(x.get("revision"))} for x in D[:500]]}
