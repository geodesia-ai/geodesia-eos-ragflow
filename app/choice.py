"""The buttons "Turn EOS on/off", "Think deeper" and "Online check". In Dify they send the question again; in RAGFlow a link cannot write in the chat: it records the choice,
and the next answer of the same conversation (⟳ Regenerate, or the next question) uses it. Then the choice lives in the status line of the answers."""
from __future__ import annotations
import hashlib, hmac, threading, time
from typing import List

MODES = {"on", "off", "deep", "std", "online", "both"}                 # "online" = Online check, "both" = think deeper too
DURATION = 120                                    # seconds within which a click must be used (regenerate or next question)
_choices: dict = {}
_lock = threading.Lock()


def conversation(questions: List[str]) -> str: return hashlib.sha256("\x00".join(questions).encode("utf-8", "replace")).hexdigest()[:32]


def signature(key: str, c: str, m: str) -> str: return hmac.new(key.encode(), f"{c}/{m}".encode(), hashlib.sha256).hexdigest()[:32]


def link(pages: str, key: str, questions: List[str]):
    c = conversation(questions)
    return lambda m: f"{pages}/choice?c={c}&m={m}&s={signature(key, c, m)}"


def register(key: str, c: str, m: str, s: str) -> bool:
    if m not in MODES or not hmac.compare_digest(signature(key, c, m).encode(), s.encode("utf-8", "replace")): return False
    with _lock:
        now_at = time.time()
        for k in [k for k, v in _choices.items() if v[1] < now_at]: del _choices[k]
        _choices[c] = ("on" if m == "std" else m, now_at + DURATION)
    return True


def take(questions: List[str]) -> str:
    """The choice made with the button, once only: for the same question (regenerate) or for the next one."""
    with _lock:
        for d in (questions, questions[:-1]):
            if d and (x := _choices.pop(conversation(d), None)) and x[1] >= time.time(): return x[0]
    return ""
