"""La pagina Chat di EOS (con, senza, affiancate): la domanda passa dalla chat di RAGFlow indicata; «senza» aggiunge il segno ○ che la plugin riconosce.
Alla pagina arrivano la risposta e l'identificativo del pannello, negli stessi eventi che usa la pagina della plugin di Dify."""
from __future__ import annotations
import json, re, threading, uuid
from typing import Iterator

from .prompt import CITAZIONE, INVISIBILE, STATO

PANNELLO = re.compile(r"/ui/pannello#([A-Za-z0-9_-]{32})\)")
_storie: dict = {}
_serratura = threading.Lock()


def _riga(d: dict) -> str: return "data: " + json.dumps(d, ensure_ascii=False) + "\n\n"


def _chat_id(rf, voluta: str) -> str:
    d = rf.chiedi("GET", "chats", params={"page": 1, "page_size": 100}); C = d.get("chats") if isinstance(d, dict) else d
    x = next((c for c in C or [] if not voluta or voluta in (c.get("id"), c.get("name"))), None)
    if not x: raise LookupError("no chat")
    return x["id"]


def flusso(imp, domanda: str, eos: bool, conversazione: str) -> Iterator[str]:
    yield ": aperto\n\n"
    rf = imp.ragflow()
    if rf is None: yield _riga({"tipo": "errore", "messaggio": "set RAGFLOW_KEY in the plugin settings"}); return
    conv = conversazione if re.fullmatch(r"[0-9a-f]{32}", conversazione) else uuid.uuid4().hex
    with _serratura: storia = list(_storie.get(conv, []))
    storia.append({"role": "user", "content": domanda + ("" if eos else " ○")})
    try:
        r = rf.c.post(f"openai/{_chat_id(rf, imp.chat)}/chat/completions", json={"model": "model", "messages": storia, "stream": False}, timeout=600); r.raise_for_status()
        testo = r.json()["choices"][0]["message"]["content"]
    except LookupError: yield _riga({"tipo": "errore", "messaggio": "no RAGFlow chat found: create one with the EOS model, or set RAGFLOW_CHAT"}); return
    except Exception as e: yield _riga({"tipo": "errore", "messaggio": f"RAGFlow did not reply ({type(e).__name__})"}); return                        # noqa: BLE001
    with _serratura:
        _storie[conv] = (storia + [{"role": "assistant", "content": testo}])[-20:]
        for k in list(_storie)[:-200]: del _storie[k]
    yield _riga({"tipo": "attesa"})
    m = STATO.match(testo); visibile = testo[m.end():] if m else testo                # la riga di stato e i pulsanti la pagina li disegna da sé
    yield _riga({"tipo": "testo", "testo": INVISIBILE.sub("", CITAZIONE.sub("", visibile.split("\n---\n", 1)[0])).strip() + ("\n---\n" + visibile.split("\n---\n", 1)[1] if "\n---\n" in visibile else "")})
    if x := PANNELLO.search(testo): yield _riga({"tipo": "verifica", "id": x[1]})
    yield _riga({"tipo": "fine", "conversazione": conv})
