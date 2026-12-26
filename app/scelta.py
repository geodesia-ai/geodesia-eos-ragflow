"""I pulsanti «Turn EOS on/off», «Think deeper» e «Online check». In Dify rimandano la domanda; in RAGFlow un collegamento non può scrivere nella chat: registra la scelta,
e la risposta successiva della stessa conversazione (⟳ Rigenera, o la domanda dopo) la usa. Poi la scelta vive nella riga di stato delle risposte."""
from __future__ import annotations
import hashlib, hmac, threading, time
from typing import List

MODI = {"on", "off", "deep", "std", "online", "both"}                 # «online» = Online check, «both» = anche think deeper
DURATA = 120                                    # secondi entro cui usare un clic (rigenera o domanda dopo)
_scelte: dict = {}
_serratura = threading.Lock()


def conversazione(domande: List[str]) -> str: return hashlib.sha256("\x00".join(domande).encode("utf-8", "replace")).hexdigest()[:32]


def firma(chiave: str, c: str, m: str) -> str: return hmac.new(chiave.encode(), f"{c}/{m}".encode(), hashlib.sha256).hexdigest()[:32]


def collegamento(pagine: str, chiave: str, domande: List[str]):
    c = conversazione(domande)
    return lambda m: f"{pagine}/scelta?c={c}&m={m}&s={firma(chiave, c, m)}"


def registra(chiave: str, c: str, m: str, s: str) -> bool:
    if m not in MODI or not hmac.compare_digest(firma(chiave, c, m).encode(), s.encode("utf-8", "replace")): return False
    with _serratura:
        ora = time.time()
        for k in [k for k, v in _scelte.items() if v[1] < ora]: del _scelte[k]
        _scelte[c] = ("on" if m == "std" else m, ora + DURATA)
    return True


def prendi(domande: List[str]) -> str:
    """La scelta fatta col pulsante, una volta sola: per la stessa domanda (rigenera) o per quella dopo."""
    with _serratura:
        for d in (domande, domande[:-1]):
            if d and (x := _scelte.pop(conversazione(d), None)) and x[1] >= time.time(): return x[0]
    return ""
