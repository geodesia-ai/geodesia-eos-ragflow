"""Fake models for the tests, OpenAI-compatible and without libraries: chat (copies a sentence from the sources; with "zebra" in the question it invents the first time) and
embedding (words counted in a vector)."""
import hashlib, json, math, re, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SEEN: list = []
INVENTED = "The pump tolerates forty purple zebras during winter holidays."


def vector(t: str) -> list:
    v = [0.0] * 1024
    for w in re.findall(r"\w{3,}", t.lower()): v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 1024] += 1
    n = math.sqrt(sum(x * x for x in v)) or 1
    return [x / n for x in v] if any(v) else [1.0] + v[1:]


def answer(messages: list) -> str:
    system = next((m["content"] for m in messages if m["role"] == "system"), ""); q = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
    sentences = [f.strip() for f in re.findall(r"[A-Z][^.\n]{10,}\.", system.split("Content:\n", 1)[-1] if "Content:\n" in system else system)]
    if "## Real Data" in system: return re.findall(r"^USER: (.*)$", system, re.M)[-1]                       # RAGFlow asks to rewrite the question
    if "zebra" in q.lower() and "A checker compared" not in q: return INVENTED
    words = set(re.findall(r"\w{4,}", q.split("A checker compared")[0].lower()))
    return (max(sentences, key=lambda f: len(words & set(re.findall(r"\w{4,}", f.lower())))) + " [ID:0]") if sentences else "I do not know."


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, d):
        b = json.dumps(d).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self): self.send({"object": "list", "data": [{"id": "fake-chat", "object": "model"}, {"id": "fake-embed", "object": "model"}]})

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        if self.path.endswith("/embeddings"):
            x = d["input"] if isinstance(d["input"], list) else [d["input"]]
            return self.send({"object": "list", "data": [{"object": "embedding", "index": i, "embedding": vector(str(t))} for i, t in enumerate(x)], "usage": {"prompt_tokens": 1, "total_tokens": 1}})
        SEEN.append(d); t = answer(d["messages"]); usage = {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20}
        if not d.get("stream"): return self.send({"id": "x", "object": "chat.completion", "model": d["model"], "choices": [{"index": 0, "message": {"role": "assistant", "content": t}, "finish_reason": "stop"}], "usage": usage})
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        for delta, end in (({"role": "assistant", "content": t}, None), ({}, "stop")):
            self.wfile.write(("data: " + json.dumps({"id": "x", "object": "chat.completion.chunk", "model": d["model"], "choices": [{"index": 0, "delta": delta, "finish_reason": end}], "usage": usage}) + "\n\n").encode())
        self.wfile.write(b"data: [DONE]\n\n")


def start(port: int = 0, host: str = "127.0.0.1"):
    s = ThreadingHTTPServer((host, port), H); threading.Thread(target=s.serve_forever, daemon=True).start(); return s, f"http://{host}:{s.server_port}/v1"


if __name__ == "__main__":
    import sys, time
    start(int(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "127.0.0.1")
    while True: time.sleep(3600)
