"""La plugin di Geodesia EOS per RAGFlow: un solo servizio, accanto a RAGFlow, che RAGFlow usa dai suoi punti di estensione.
  /v1/...        modello «OpenAI-API-Compatible»: le chat e gli agenti che lo usano hanno ogni risposta controllata
  /mcp, /tools/  gli strumenti per gli agenti (MCP o nodo HTTP)
  /ui/, /api/    le pagine (grafo, pannello, laboratorio, memoria, cruscotto)"""
from __future__ import annotations
import hmac, json, logging, sys, threading, time, uuid
from urllib.parse import parse_qs, urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx

from eos_core import bottoni, sicurezza
from eos_core.client import ErroreIndirizzo
from eos_core.documenti import DocumentiNonValidi

from . import pagine, scelta, strumenti
from .conversazione import rispondi
from . import chat
from .impostazioni import Impostazioni, prova

MAX_CORPO = 8 * 1024 * 1024
log = logging.getLogger("eos")


class ErroreModello(Exception):
    def __init__(self, stato: int, messaggio: str): self.stato, self.messaggio = stato, messaggio


def chiama_modello(imp, corpo: dict, uso: dict):
    """La funzione che interroga il modello vero, con gli stessi parametri chiesti da RAGFlow (mai in streaming: prima si controlla)."""
    nome = str(corpo.get("model", "")).partition("@")[0]

    def llm(messaggi: list) -> dict:
        d = {k: v for k, v in corpo.items() if k not in ("stream", "stream_options", "messages", "model")} | {"model": nome, "messages": messaggi, "stream": False}
        try: r = httpx.post(imp.llm_url + "/chat/completions", json=d, headers={"Authorization": "Bearer " + imp.llm_key} if imp.llm_key else {}, timeout=600, trust_env=False)
        except httpx.HTTPError as x: raise ErroreModello(502, f"the model at LLM_URL did not reply ({type(x).__name__})") from None
        if r.status_code != 200: raise ErroreModello(r.status_code, f"the model at LLM_URL replied {r.status_code}")
        try: j = r.json(); m = j["choices"][0]["message"]
        except (ValueError, KeyError, IndexError, TypeError): raise ErroreModello(502, "unreadable reply from the model") from None
        for k, v in (j.get("usage") or {}).items():
            if isinstance(v, int): uso[k] = uso.get(k, 0) + v
        return m
    return llm


class Gestore(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    imp: Impostazioni

    def log_message(self, f, *a): log.debug(f, *a)

    def manda(self, stato: int, d, tipo: str = "application/json; charset=utf-8", intestazioni: dict | None = None):
        b = d if isinstance(d, bytes) else json.dumps(d, ensure_ascii=False).encode("utf-8", "replace")
        self.send_response(stato)
        for k, v in {"Content-Type": tipo, "Content-Length": str(len(b)), **(intestazioni or {})}.items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)

    def errore(self, stato: int, messaggio: str): self.manda(stato, {"error": {"message": messaggio, "type": "eos_plugin_error"}, "messaggio": messaggio})

    def autorizzato(self) -> bool:
        k = self.imp.chiave
        return bool(k) and hmac.compare_digest((self.headers.get("Authorization") or "").encode(), ("Bearer " + k).encode())

    def do_GET(self):
        via = self.path.split("?")[0]
        if via == "/health": return self.manda(200, {"ok": True})
        if via == "/": return self.manda(302, b"", intestazioni={"Location": "/ui/chat"})
        if via == "/scelta": return self.scegli()
        if via == "/pulsante.svg":
            p = {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
            return self.manda(200, bottoni.svg(p.get("t", "")[:120], p.get("p") == "1"), "image/svg+xml", {**sicurezza.INTESTAZIONI, "Cross-Origin-Resource-Policy": "cross-origin", "Cache-Control": "private, max-age=86400"})
        if via.startswith("/ui/"):
            x = pagine.pagina(via[4:])
            return self.manda(200, x[0], x[1], dict(sicurezza.INTESTAZIONI)) if x else self.errore(404, "not found")
        if via == "/v1/models":
            if not self.autorizzato(): return self.errore(401, "wrong API key")
            return self.manda(200, {"object": "list", "data": self.modelli()})
        self.errore(404, "not found")

    def scegli(self):
        """Il clic su un pulsante della chat di RAGFlow (vedi scelta.py)."""
        p = {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}; m = p.get("m", "")
        if not self.imp.scelta_in_chat or not scelta.registra(self.imp.chiave, p.get("c", ""), m, p.get("s", "")): return self.errore(400, "invalid link")
        t = {"off": "EOS is now off for this conversation.", "on": "EOS is now on for this conversation.", "deep": "Think deeper is now on and Online check is off for this conversation.", "std": "Think deeper and Online check are now off for this conversation.",
             "online": "Online check is now on and Think deeper is off for this conversation.", "both": "Think deeper and Online check are now on for this conversation."}[m]
        b = ('<!doctype html><html lang="en"><meta charset="utf-8"><title>Geodesia EOS</title><link rel="stylesheet" href="ui/app.css">'
             f'<body class="solo"><main><h1>{t}</h1><p>Go back to the chat and press <b>Regenerate</b> under the last answer, or ask your next question.</p></main></body></html>')
        self.manda(200, b.encode(), "text/html; charset=utf-8", dict(sicurezza.INTESTAZIONI))

    def modelli(self) -> list:
        try: r = httpx.get(self.imp.llm_url + "/models", headers={"Authorization": "Bearer " + self.imp.llm_key} if self.imp.llm_key else {}, timeout=20, trust_env=False); nomi = [x["id"] for x in r.json()["data"]]
        except Exception: nomi = []                                                 # noqa: BLE001 - il nome si può sempre scrivere a mano
        return [{"id": n + s, "object": "model", "owned_by": "geodesia-eos"} for n in nomi for s in ("", "@deep", "@off", "@online", "@deep-online")]

    def do_POST(self):
        via = self.path.split("?")[0]
        try:
            n = int(self.headers.get("Content-Length") or -1)
            if not 0 <= n <= MAX_CORPO: self.close_connection = True; return self.errore(413, "request too large")
            grezzo = self.rfile.read(n)
            if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json": return self.errore(415, "application/json is required")
            try: d = json.loads(grezzo)
            except (ValueError, RecursionError): return self.errore(400, "invalid JSON")
            if not isinstance(d, dict): return self.errore(400, "invalid JSON")
            if via == "/api/chat": return self.pagina_chat(d)
            if via.startswith("/api/"): return self.manda(200, pagine.api(self.imp, via[5:], d), intestazioni=dict(sicurezza.INTESTAZIONI))
            if not self.autorizzato(): return self.errore(401, "wrong API key")
            if via == "/v1/chat/completions": return self.chat(d)
            if via == "/mcp": return self.mcp(d)
            if via.startswith("/tools/") and via[7:] in strumenti.STRUMENTI: return self.manda(200, strumenti.chiama(self.imp, via[7:], d))
            self.errore(404, "not found")
        except pagine.Rifiuto as x: self.errore(x.stato, x.messaggio)
        except (DocumentiNonValidi, ErroreIndirizzo) as x: self.errore(400, str(x))
        except (BrokenPipeError, ConnectionResetError): self.close_connection = True
        except Exception as x:                                                       # noqa: BLE001 - mai il testo dell'eccezione: può contenere dati
            log.exception("request failed"); self.errore(500, f"internal error ({type(x).__name__})")

    def chat(self, d: dict):
        if not isinstance(d.get("messages"), list) or not d.get("model"): return self.errore(400, "model and messages are required")
        uso: dict = {}; llm = chiama_modello(self.imp, d, uso)
        base = {"id": "chatcmpl-" + uuid.uuid4().hex, "created": int(time.time()), "model": d["model"]}
        if not d.get("stream"):
            try: m = rispondi(self.imp, d, llm)
            except ErroreModello as x: return self.errore(x.stato, x.messaggio)
            return self.manda(200, {**base, "object": "chat.completion", "choices": [{"index": 0, "message": m, "finish_reason": "tool_calls" if m.get("tool_calls") else "stop"}], "usage": uso})
        esito: dict = {}

        def lavora():
            try: esito["m"] = rispondi(self.imp, d, llm)
            except ErroreModello as x: esito["e"] = x.messaggio
            except Exception as x: log.exception("chat failed"); esito["e"] = f"internal error ({type(x).__name__})"       # noqa: BLE001

        t = threading.Thread(target=lavora, daemon=True); t.start()
        self.send_response(200); self.send_header("Content-Type", "text/event-stream; charset=utf-8"); self.send_header("Cache-Control", "no-store"); self.send_header("Connection", "close"); self.end_headers(); self.close_connection = True

        def riga(x: str): self.wfile.write(x.encode("utf-8", "replace")); self.wfile.flush()
        def pezzo(delta: dict, fine=None, **k): riga("data: " + json.dumps({**base, "object": "chat.completion.chunk", "choices": [{"index": 0, "delta": delta, "finish_reason": fine}], **k}, ensure_ascii=False) + "\n\n")
        while t.is_alive():
            riga(": checking\n\n"); t.join(5)
        if "e" in esito: riga("data: " + json.dumps({"error": {"message": esito["e"], "type": "eos_plugin_error"}}) + "\n\n"); return
        m = esito["m"]; delta = {"role": "assistant", "content": m.get("content") or ""}
        if m.get("tool_calls"): delta["tool_calls"] = [{"index": i, **x} for i, x in enumerate(m["tool_calls"])]
        pezzo(delta); pezzo({}, "tool_calls" if m.get("tool_calls") else "stop", usage=uso); riga("data: [DONE]\n\n")

    def pagina_chat(self, d: dict):
        """La pagina Chat: la domanda va alla chat di RAGFlow; agli eventi della pagina si passa la risposta e il pannello."""
        if not pagine.LIMITI["chat"].passa(): return self.errore(429, "too many requests")
        q = pagine._t(d, "domanda", 4000).strip()
        if not q: return self.errore(400, "empty question")
        self.send_response(200); self.send_header("Content-Type", "text/event-stream; charset=utf-8"); self.send_header("Connection", "close"); self.close_connection = True
        for k, v in sicurezza.INTESTAZIONI.items(): self.send_header(k, v)
        self.end_headers()
        for x in chat.flusso(self.imp, q, d.get("eos") != "no", pagine._t(d, "conversazione", 64)):
            self.wfile.write(x.encode("utf-8", "replace")); self.wfile.flush()

    def mcp(self, d: dict):
        """MCP «streamable HTTP», il minimo: initialize, tools/list, tools/call; risposte in JSON semplice."""
        i, metodo, p = d.get("id"), d.get("method"), d.get("params") if isinstance(d.get("params"), dict) else {}
        if i is None: return self.manda(202, b"")                                    # notifiche
        if metodo == "initialize": r = {"protocolVersion": p.get("protocolVersion") or "2025-03-26", "capabilities": {"tools": {}}, "serverInfo": {"name": "geodesia-eos", "version": "0.1.0"}}
        elif metodo == "ping": r = {}
        elif metodo == "tools/list": r = {"tools": [{"name": n, "description": x, "inputSchema": {"type": "object", "properties": pr, "required": rq}} for n, (_, x, pr, rq) in strumenti.STRUMENTI.items()]}
        elif metodo == "tools/call" and p.get("name") in strumenti.STRUMENTI:
            out = strumenti.chiama(self.imp, p["name"], p.get("arguments") if isinstance(p.get("arguments"), dict) else {})
            r = {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}], "isError": False}
        else: return self.manda(200, {"jsonrpc": "2.0", "id": i, "error": {"code": -32601, "message": "method not found"}})
        self.manda(200, {"jsonrpc": "2.0", "id": i, "result": r})


def crea(imp: Impostazioni, host: str = "0.0.0.0", porta: int = 8780) -> ThreadingHTTPServer:
    s = ThreadingHTTPServer((host, porta), type("G", (Gestore,), {"imp": imp})); s.daemon_threads = True; return s


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"); logging.getLogger("httpx").setLevel(logging.WARNING)
    try: imp = Impostazioni()
    except ValueError as x: sys.exit(f"Wrong settings: {x}")
    mancano = [n for n, v in (("EOS_URL", imp.eos_url), ("EOS_KEY", imp.eos_key), ("LLM_URL", imp.llm_url), ("PLUGIN_KEY", imp.chiave)) if not v]
    if mancano: sys.exit("Missing settings: " + ", ".join(mancano))

    def avvio():                                                                     # il grafo comincia subito, non alla prima domanda
        for p in prova(imp): log.warning("check the settings - %s", p)
        try:
            if imp.rf_key: imp.lavoro(imp.eos())
        except ValueError as x: log.warning("graph not started: %s", x)
    threading.Thread(target=avvio, daemon=True).start()
    log.info("Geodesia EOS plugin for RAGFlow on port 8780")
    crea(imp).serve_forever()


if __name__ == "__main__": main()
