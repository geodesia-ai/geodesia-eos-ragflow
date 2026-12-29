"""The Geodesia EOS plugin for RAGFlow: one service, next to RAGFlow, which RAGFlow uses through its extension points.
  /v1/...        an "OpenAI-API-Compatible" model: the chats and agents that use it have every answer checked
  /mcp, /tools/  the tools for the agents (MCP or HTTP node)
  /ui/, /api/    the pages (graph, panel, lab, memory, dashboard)"""
from __future__ import annotations
import hmac, json, logging, sys, threading, time, uuid
from urllib.parse import parse_qs, urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx

from eos_core import buttons, security
from eos_core.client import AddressError
from eos_core.documents import InvalidDocuments

from . import pages, choice, tools
from .conversation import reply
from . import chat
from .settings import Settings, try_it

MAX_BODY = 8 * 1024 * 1024
log = logging.getLogger("eos")


class ModelError(Exception):
    def __init__(self, state: int, message: str): self.state, self.message = state, message


def call_model(cfg, body: dict, uso: dict):
    """The function that calls the real model, with the same parameters asked by RAGFlow (never in streaming: first the check)."""
    name = str(body.get("model", "")).partition("@")[0]

    def llm(messages: list) -> dict:
        d = {k: v for k, v in body.items() if k not in ("stream", "stream_options", "messages", "model")} | {"model": name, "messages": messages, "stream": False}
        try: r = httpx.post(cfg.llm_url + "/chat/completions", json=d, headers={"Authorization": "Bearer " + cfg.llm_key} if cfg.llm_key else {}, timeout=600, trust_env=False)
        except httpx.HTTPError as x: raise ModelError(502, f"the model at LLM_URL did not reply ({type(x).__name__})") from None
        if r.status_code != 200: raise ModelError(r.status_code, f"the model at LLM_URL replied {r.status_code}")
        try: j = r.json(); m = j["choices"][0]["message"]
        except (ValueError, KeyError, IndexError, TypeError): raise ModelError(502, "unreadable reply from the model") from None
        for k, v in (j.get("usage") or {}).items():
            if isinstance(v, int): uso[k] = uso.get(k, 0) + v
        return m
    return llm


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    cfg: Settings

    def log_message(self, f, *a): log.debug(f, *a)

    def send(self, state: int, d, kind: str = "application/json; charset=utf-8", headers: dict | None = None):
        b = d if isinstance(d, bytes) else json.dumps(d, ensure_ascii=False).encode("utf-8", "replace")
        self.send_response(state)
        for k, v in {"Content-Type": kind, "Content-Length": str(len(b)), **(headers or {})}.items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)

    def error(self, state: int, message: str): self.send(state, {"error": {"message": message, "type": "eos_plugin_error"}, "message": message})

    def authorized(self) -> bool:
        k = self.cfg.key
        return bool(k) and hmac.compare_digest((self.headers.get("Authorization") or "").encode(), ("Bearer " + k).encode())

    def do_GET(self):
        via = self.path.split("?")[0]
        if via == "/health": return self.send(200, {"ok": True})
        if via == "/": return self.send(302, b"", headers={"Location": "/ui/chat"})
        if via == "/choice": return self.choose()
        if via == "/button.svg":
            p = {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
            return self.send(200, buttons.svg(p.get("t", "")[:120], p.get("p") == "1"), "image/svg+xml", {**security.HEADERS, "Cross-Origin-Resource-Policy": "cross-origin", "Cache-Control": "private, max-age=86400"})
        if via.startswith("/ui/"):
            x = pages.page(via[4:])
            return self.send(200, x[0], x[1], dict(security.HEADERS)) if x else self.error(404, "not found")
        if via == "/v1/models":
            if not self.authorized(): return self.error(401, "wrong API key")
            return self.send(200, {"object": "list", "data": self.models()})
        self.error(404, "not found")

    def choose(self):
        """The click on a button of the RAGFlow chat (see choice.py)."""
        p = {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}; m = p.get("m", "")
        if not self.cfg.chat_switch or not choice.register(self.cfg.key, p.get("c", ""), m, p.get("s", "")): return self.error(400, "invalid link")
        t = {"off": "EOS is now off for this conversation.", "on": "EOS is now on for this conversation.", "deep": "Think deeper is now on and Online check is off for this conversation.", "std": "Think deeper and Online check are now off for this conversation.",
             "online": "Online check is now on and Think deeper is off for this conversation.", "both": "Think deeper and Online check are now on for this conversation."}[m]
        b = ('<!doctype html><html lang="en"><meta charset="utf-8"><title>Geodesia EOS</title><link rel="stylesheet" href="ui/app.css">'
             f'<body class="solo"><main><h1>{t}</h1><p>Go back to the chat and press <b>Regenerate</b> under the last answer, or ask your next question.</p></main></body></html>')
        self.send(200, b.encode(), "text/html; charset=utf-8", dict(security.HEADERS))

    def models(self) -> list:
        try: r = httpx.get(self.cfg.llm_url + "/models", headers={"Authorization": "Bearer " + self.cfg.llm_key} if self.cfg.llm_key else {}, timeout=20, trust_env=False); names = [x["id"] for x in r.json()["data"]]
        except Exception: names = []                                                 # noqa: BLE001 - the name can always be typed by hand
        return [{"id": n + s, "object": "model", "owned_by": "geodesia-eos"} for n in names for s in ("", "@deep", "@off", "@online", "@deep-online")]

    def do_POST(self):
        via = self.path.split("?")[0]
        try:
            n = int(self.headers.get("Content-Length") or -1)
            if not 0 <= n <= MAX_BODY: self.close_connection = True; return self.error(413, "request too large")
            raw = self.rfile.read(n)
            if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json": return self.error(415, "application/json is required")
            try: d = json.loads(raw)
            except (ValueError, RecursionError): return self.error(400, "invalid JSON")
            if not isinstance(d, dict): return self.error(400, "invalid JSON")
            if via == "/api/chat": return self.chat_page(d)
            if via.startswith("/api/"): return self.send(200, pages.api(self.cfg, via[5:], d), headers=dict(security.HEADERS))
            if not self.authorized(): return self.error(401, "wrong API key")
            if via == "/v1/chat/completions": return self.chat(d)
            if via == "/mcp": return self.mcp(d)
            if via.startswith("/tools/") and via[7:] in tools.TOOLS: return self.send(200, tools.call(self.cfg, via[7:], d))
            self.error(404, "not found")
        except pages.Refusal as x: self.error(x.state, x.message)
        except (InvalidDocuments, AddressError) as x: self.error(400, str(x))
        except (BrokenPipeError, ConnectionResetError): self.close_connection = True
        except Exception as x:                                                       # noqa: BLE001 - never the text of the exception: it may hold data
            log.exception("request failed"); self.error(500, f"internal error ({type(x).__name__})")

    def chat(self, d: dict):
        if not isinstance(d.get("messages"), list) or not d.get("model"): return self.error(400, "model and messages are required")
        uso: dict = {}; llm = call_model(self.cfg, d, uso)
        base = {"id": "chatcmpl-" + uuid.uuid4().hex, "created": int(time.time()), "model": d["model"]}
        if not d.get("stream"):
            try: m = reply(self.cfg, d, llm)
            except ModelError as x: return self.error(x.state, x.message)
            return self.send(200, {**base, "object": "chat.completion", "choices": [{"index": 0, "message": m, "finish_reason": "tool_calls" if m.get("tool_calls") else "stop"}], "usage": uso})
        outcome: dict = {}

        def work():
            try: outcome["m"] = reply(self.cfg, d, llm)
            except ModelError as x: outcome["e"] = x.message
            except Exception as x: log.exception("chat failed"); outcome["e"] = f"internal error ({type(x).__name__})"       # noqa: BLE001

        t = threading.Thread(target=work, daemon=True); t.start()
        self.send_response(200); self.send_header("Content-Type", "text/event-stream; charset=utf-8"); self.send_header("Cache-Control", "no-store"); self.send_header("Connection", "close"); self.end_headers(); self.close_connection = True

        def row(x: str): self.wfile.write(x.encode("utf-8", "replace")); self.wfile.flush()
        def chunk(delta: dict, end=None, **k): row("data: " + json.dumps({**base, "object": "chat.completion.chunk", "choices": [{"index": 0, "delta": delta, "finish_reason": end}], **k}, ensure_ascii=False) + "\n\n")
        while t.is_alive():
            row(": checking\n\n"); t.join(5)
        if "e" in outcome: row("data: " + json.dumps({"error": {"message": outcome["e"], "type": "eos_plugin_error"}}) + "\n\n"); return
        m = outcome["m"]; delta = {"role": "assistant", "content": m.get("content") or ""}
        if m.get("tool_calls"): delta["tool_calls"] = [{"index": i, **x} for i, x in enumerate(m["tool_calls"])]
        chunk(delta); chunk({}, "tool_calls" if m.get("tool_calls") else "stop", usage=uso); row("data: [DONE]\n\n")

    def chat_page(self, d: dict):
        """The Chat page: the question goes to the RAGFlow chat; the events of the page carry the answer and the panel."""
        if not pages.LIMITS["chat"].passes(): return self.error(429, "too many requests")
        q = pages._t(d, "question", 4000).strip()
        if not q: return self.error(400, "empty question")
        self.send_response(200); self.send_header("Content-Type", "text/event-stream; charset=utf-8"); self.send_header("Connection", "close"); self.close_connection = True
        for k, v in security.HEADERS.items(): self.send_header(k, v)
        self.end_headers()
        for x in chat.stream(self.cfg, q, d.get("eos") != "no", pages._t(d, "conversation", 64)):
            self.wfile.write(x.encode("utf-8", "replace")); self.wfile.flush()

    def mcp(self, d: dict):
        """MCP "streamable HTTP", the minimum: initialize, tools/list, tools/call; replies in plain JSON."""
        i, method, p = d.get("id"), d.get("method"), d.get("params") if isinstance(d.get("params"), dict) else {}
        if i is None: return self.send(202, b"")                                    # notifiche
        if method == "initialize": r = {"protocolVersion": p.get("protocolVersion") or "2025-03-26", "capabilities": {"tools": {}}, "serverInfo": {"name": "geodesia-eos", "version": "0.1.1"}}
        elif method == "ping": r = {}
        elif method == "tools/list": r = {"tools": [{"name": n, "description": x, "inputSchema": {"type": "object", "properties": pr, "required": rq}} for n, (_, x, pr, rq) in tools.TOOLS.items()]}
        elif method == "tools/call" and p.get("name") in tools.TOOLS:
            out = tools.call(self.cfg, p["name"], p.get("arguments") if isinstance(p.get("arguments"), dict) else {})
            r = {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}], "isError": False}
        else: return self.send(200, {"jsonrpc": "2.0", "id": i, "error": {"code": -32601, "message": "method not found"}})
        self.send(200, {"jsonrpc": "2.0", "id": i, "result": r})


def create(cfg: Settings, host: str = "0.0.0.0", port: int = 8780) -> ThreadingHTTPServer:
    s = ThreadingHTTPServer((host, port), type("G", (Handler,), {"cfg": cfg})); s.daemon_threads = True; return s


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"); logging.getLogger("httpx").setLevel(logging.WARNING)
    try: cfg = Settings()
    except ValueError as x: sys.exit(f"Wrong settings: {x}")
    are_missing = [n for n, v in (("EOS_URL", cfg.eos_url), ("EOS_KEY", cfg.eos_key), ("LLM_URL", cfg.llm_url), ("PLUGIN_KEY", cfg.key)) if not v]
    if are_missing: sys.exit("Missing settings: " + ", ".join(are_missing))

    def startup():                                                                     # the graph starts at once, not at the first question
        for p in try_it(cfg): log.warning("check the settings - %s", p)
        try:
            if cfg.rf_key: cfg.job(cfg.eos())
        except ValueError as x: log.warning("graph not started: %s", x)
    threading.Thread(target=startup, daemon=True).start()
    log.info("Geodesia EOS plugin for RAGFlow on port 8780")
    create(cfg).serve_forever()


if __name__ == "__main__": main()
