"""I pulsanti di Dify dentro la chat di RAGFlow. RAGFlow toglie <button> (e le immagini «data:»): ogni pulsante è un'immagine con lo stesso aspetto,
disegnata dalla plugin, dentro un collegamento."""
from __future__ import annotations
import html
from urllib.parse import quote


def _corto(testo: str) -> str:
    t = " ".join(testo.split()); return t if len(t) <= 90 else t[:89] + "…"


def svg(testo: str, primario: bool = False) -> bytes:
    t = _corto(testo); w = int(sum(14 if ord(c) > 0x2000 else 6.7 for c in t)) + 22
    fondo, bordo, colore = ("#155aef", "#155aef", "#ffffff") if primario else ("#ffffff", "#d0d5dd", "#354052")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="28"><rect x=".5" y=".5" width="{w - 1}" height="27" rx="6" fill="{fondo}" stroke="{bordo}"/>'
            f'<text x="{w / 2}" y="18.5" text-anchor="middle" font-family="system-ui,sans-serif" font-size="12.5" font-weight="500" fill="{colore}">{html.escape(t)}</text></svg>').encode("utf-8", "replace")


def bottone(testo: str, url: str, pagine: str, primario: bool = False) -> str:
    t = _corto(testo); alt = t.replace("[", "(").replace("]", ")")
    return f"[![{alt}]({pagine}/pulsante.svg?p={int(primario)}&t={quote(t, safe='')})]({url})"
