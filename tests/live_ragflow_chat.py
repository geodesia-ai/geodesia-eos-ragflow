"""Questions to the chat of a real RAGFlow that uses the plugin. First: live_ragflow.py and live_ragflow.py prepare."""
import json, sys
from live_ragflow import PROVIDER, session_, state

c, s = session_(), state()


def ask(question, stream=False):
    r = c.post(f"/openai/{s['chat']}/chat/completions", json={"model": "model", "messages": [{"role": "user", "content": question}], "stream": stream, "extra_body": {"reference": True}}, timeout=300)
    if not stream: return r.json()["choices"][0]["message"]["content"]
    out = ""
    for row in r.text.splitlines():
        if row.startswith("data:") and row[5:].strip() != "[DONE]":
            d = json.loads(row[5:]); out += ((d.get("choices") or [{}])[0].get("delta") or {}).get("content") or ""
    return out


def model(name):
    r = c.patch(f"/chats/{s['chat']}", json={"llm_id": f"{name}@eos@{PROVIDER}"}).json(); assert r["code"] == 0, r["message"]


if __name__ == "__main__":
    for name, q, stream in (("fake-chat", "What is the maximum working pressure of the Pump X200?", True), ("fake-chat", "What is the maximum working pressure? zebra", False),
                            ("fake-chat", "without eos: How long does the warranty of the Pump X200 last? zebra", False), ("fake-chat@off", "How long does the warranty of the Pump X200 last?", False),
                            ("fake-chat@deep", "How long does the warranty of the Pump X200 last?", True)):
        model(name); print(f"\n===== {name} | stream={stream} | {q}\n{ask(q, stream)}")
    model("fake-chat")
