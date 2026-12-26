"""Domande alla chat di un RAGFlow vero che usa la plugin. Prima: prova_ragflow.py e prova_ragflow.py prepara."""
import json, sys
from prova_ragflow import FORNITORE, sessione, stato

c, s = sessione(), stato()


def chiedi(domanda, flusso=False):
    r = c.post(f"/openai/{s['chat']}/chat/completions", json={"model": "model", "messages": [{"role": "user", "content": domanda}], "stream": flusso, "extra_body": {"reference": True}}, timeout=300)
    if not flusso: return r.json()["choices"][0]["message"]["content"]
    out = ""
    for riga in r.text.splitlines():
        if riga.startswith("data:") and riga[5:].strip() != "[DONE]":
            d = json.loads(riga[5:]); out += ((d.get("choices") or [{}])[0].get("delta") or {}).get("content") or ""
    return out


def modello(nome):
    r = c.patch(f"/chats/{s['chat']}", json={"llm_id": f"{nome}@eos@{FORNITORE}"}).json(); assert r["code"] == 0, r["message"]


if __name__ == "__main__":
    for nome, q, flusso in (("fake-chat", "What is the maximum working pressure of the Pump X200?", True), ("fake-chat", "What is the maximum working pressure? zebra", False),
                            ("fake-chat", "without eos: How long does the warranty of the Pump X200 last? zebra", False), ("fake-chat@off", "How long does the warranty of the Pump X200 last?", False),
                            ("fake-chat@deep", "How long does the warranty of the Pump X200 last?", True)):
        modello(nome); print(f"\n===== {nome} | stream={flusso} | {q}\n{chiedi(q, flusso)}")
    modello("fake-chat")
