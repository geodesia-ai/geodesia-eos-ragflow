"""Modelli finti per le prove, OpenAI-compatibili e senza librerie: chat (copia una frase dalle fonti; con «zebra» nella domanda la prima volta inventa) ed
embedding (parole contate in un vettore)."""
import hashlib, json, math, re, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VISTE: list = []
INVENTATA = "The pump tolerates forty purple zebras during winter holidays."


def vettore(t: str) -> list:
    v = [0.0] * 1024
    for w in re.findall(r"\w{3,}", t.lower()): v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 1024] += 1
    n = math.sqrt(sum(x * x for x in v)) or 1
    return [x / n for x in v] if any(v) else [1.0] + v[1:]


def risposta(messaggi: list) -> str:
    sistema = next((m["content"] for m in messaggi if m["role"] == "system"), ""); q = next((m["content"] for m in reversed(messaggi) if m["role"] == "user"), "")
    frasi = [f.strip() for f in re.findall(r"[A-Z][^.\n]{10,}\.", sistema.split("Content:\n", 1)[-1] if "Content:\n" in sistema else sistema)]
    if "## Real Data" in sistema: return re.findall(r"^USER: (.*)$", sistema, re.M)[-1]                       # RAGFlow chiede di riscrivere la domanda
    if "zebra" in q.lower() and "A checker compared" not in q: return INVENTATA
    parole = set(re.findall(r"\w{4,}", q.split("A checker compared")[0].lower()))
    return (max(frasi, key=lambda f: len(parole & set(re.findall(r"\w{4,}", f.lower())))) + " [ID:0]") if frasi else "I do not know."


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def manda(self, d):
        b = json.dumps(d).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self): self.manda({"object": "list", "data": [{"id": "fake-chat", "object": "model"}, {"id": "fake-embed", "object": "model"}]})

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        if self.path.endswith("/embeddings"):
            x = d["input"] if isinstance(d["input"], list) else [d["input"]]
            return self.manda({"object": "list", "data": [{"object": "embedding", "index": i, "embedding": vettore(str(t))} for i, t in enumerate(x)], "usage": {"prompt_tokens": 1, "total_tokens": 1}})
        VISTE.append(d); t = risposta(d["messages"]); uso = {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20}
        if not d.get("stream"): return self.manda({"id": "x", "object": "chat.completion", "model": d["model"], "choices": [{"index": 0, "message": {"role": "assistant", "content": t}, "finish_reason": "stop"}], "usage": uso})
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        for delta, fine in (({"role": "assistant", "content": t}, None), ({}, "stop")):
            self.wfile.write(("data: " + json.dumps({"id": "x", "object": "chat.completion.chunk", "model": d["model"], "choices": [{"index": 0, "delta": delta, "finish_reason": fine}], "usage": uso}) + "\n\n").encode())
        self.wfile.write(b"data: [DONE]\n\n")


def avvia(porta: int = 0, host: str = "127.0.0.1"):
    s = ThreadingHTTPServer((host, porta), H); threading.Thread(target=s.serve_forever, daemon=True).start(); return s, f"http://{host}:{s.server_port}/v1"


if __name__ == "__main__":
    import sys, time
    avvia(int(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "127.0.0.1")
    while True: time.sleep(3600)
