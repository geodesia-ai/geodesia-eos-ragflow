"""The Chat page of EOS (with, without, side by side): the question goes through the RAGFlow chat that is set; "without" adds the mark ○ that the plugin recognises.
The page receives the answer and the identifier of the panel, in the same events used by the page of the Dify plugin."""
from __future__ import annotations
import json, re, threading, uuid
from typing import Iterator

from .prompt import CITATION, INVISIBLE, STATE

PANEL = re.compile(r"/ui/panel#([A-Za-z0-9_-]{32})\)")
_histories: dict = {}
_lock = threading.Lock()


def _row(d: dict) -> str: return "data: " + json.dumps(d, ensure_ascii=False) + "\n\n"


def _chat_id(rf, wished: str) -> str:
    d = rf.ask("GET", "chats", params={"page": 1, "page_size": 100}); C = d.get("chats") if isinstance(d, dict) else d
    x = next((c for c in C or [] if not wished or wished in (c.get("id"), c.get("name"))), None)
    if not x: raise LookupError("no chat")
    return x["id"]


def stream(cfg, question: str, eos: bool, conversation: str) -> Iterator[str]:
    yield ": open\n\n"
    rf = cfg.ragflow()
    if rf is None: yield _row({"kind": "error", "message": "set RAGFLOW_KEY in the plugin settings"}); return
    conv = conversation if re.fullmatch(r"[0-9a-f]{32}", conversation) else uuid.uuid4().hex
    with _lock: history = list(_histories.get(conv, []))
    history.append({"role": "user", "content": question + ("" if eos else " ○")})
    try:
        r = rf.c.post(f"openai/{_chat_id(rf, cfg.chat)}/chat/completions", json={"model": "model", "messages": history, "stream": False}, timeout=600); r.raise_for_status()
        text = r.json()["choices"][0]["message"]["content"]
    except LookupError: yield _row({"kind": "error", "message": "no RAGFlow chat found: create one with the EOS model, or set RAGFLOW_CHAT"}); return
    except Exception as e: yield _row({"kind": "error", "message": f"RAGFlow did not reply ({type(e).__name__})"}); return                        # noqa: BLE001
    with _lock:
        _histories[conv] = (history + [{"role": "assistant", "content": text}])[-20:]
        for k in list(_histories)[:-200]: del _histories[k]
    yield _row({"kind": "waiting"})
    m = STATE.match(text); visible = text[m.end():] if m else text                # the page draws the status line and the buttons itself
    yield _row({"kind": "text", "text": INVISIBLE.sub("", CITATION.sub("", visible.split("\n---\n", 1)[0])).strip() + ("\n---\n" + visible.split("\n---\n", 1)[1] if "\n---\n" in visible else "")})
    if x := PANEL.search(text): yield _row({"kind": "verify", "id": x[1]})
    yield _row({"kind": "end", "conversation": conv})
