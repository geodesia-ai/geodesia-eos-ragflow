"""Protection of the pages. They open without a secret: anyone who can reach the address of the endpoint sees them, so keep it inside the company network."""
from __future__ import annotations
import re, secrets, threading, time

RE_ID = re.compile(r"^[A-Za-z0-9_-]{32}$")
HEADERS = {
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; font-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store", "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin", "Permissions-Policy": "camera=(), microphone=(), geolocation=()", "X-Robots-Tag": "noindex, nofollow",
}


def new_id() -> str: return secrets.token_urlsafe(24)                                   # 192 bit


class Limit:
    """Token bucket, per process: `n` requests every `seconds`. The limit per address is up to nginx (the address does not arrive here)."""
    def __init__(self, n: int, seconds: float): self.n, self.v, self.g, self.t, self.l = n, n / seconds, float(n), time.monotonic(), threading.Lock()
    def passes(self) -> bool:
        with self.l:
            o = time.monotonic(); self.g = min(self.n, self.g + (o - self.t) * self.v); self.t = o
            if self.g < 1: return False
            self.g -= 1; return True
