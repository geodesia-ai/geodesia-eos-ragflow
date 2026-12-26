"""Difese delle pagine. Si aprono senza segreto: le vede chi raggiunge l'indirizzo dell'endpoint, quindi va tenuto nella rete dell'azienda."""
from __future__ import annotations
import re, secrets, threading, time

RE_ID = re.compile(r"^[A-Za-z0-9_-]{32}$")
INTESTAZIONI = {
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; font-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store", "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin", "Permissions-Policy": "camera=(), microphone=(), geolocation=()", "X-Robots-Tag": "noindex, nofollow",
}


def nuovo_id() -> str: return secrets.token_urlsafe(24)                                   # 192 bit


class Limite:
    """Secchiello di gettoni, per processo: `n` richieste ogni `secondi`. Il limite per indirizzo lo fa nginx (qui l'indirizzo non arriva)."""
    def __init__(self, n: int, secondi: float): self.n, self.v, self.g, self.t, self.l = n, n / secondi, float(n), time.monotonic(), threading.Lock()
    def passa(self) -> bool:
        with self.l:
            o = time.monotonic(); self.g = min(self.n, self.g + (o - self.t) * self.v); self.t = o
            if self.g < 1: return False
            self.g -= 1; return True
