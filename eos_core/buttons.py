"""The Dify buttons inside the RAGFlow chat. RAGFlow removes <button> (and "data:" images): each button is an image that looks the same,
drawn by the plugin, inside a link."""
from __future__ import annotations
import html
from urllib.parse import quote


def _short(text: str) -> str:
    t = " ".join(text.split()); return t if len(t) <= 90 else t[:89] + "…"


def svg(text: str, primary: bool = False) -> bytes:
    t = _short(text); w = int(sum(14 if ord(c) > 0x2000 else 6.7 for c in t)) + 22
    ground, border, color = ("#155aef", "#155aef", "#ffffff") if primary else ("#ffffff", "#d0d5dd", "#354052")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="28"><rect x=".5" y=".5" width="{w - 1}" height="27" rx="6" fill="{ground}" stroke="{border}"/>'
            f'<text x="{w / 2}" y="18.5" text-anchor="middle" font-family="system-ui,sans-serif" font-size="12.5" font-weight="500" fill="{color}">{html.escape(t)}</text></svg>').encode("utf-8", "replace")


def button(text: str, url: str, pages: str, primary: bool = False) -> str:
    t = _short(text); alt = t.replace("[", "(").replace("]", ")")
    return f"[![{alt}]({pages}/button.svg?p={int(primary)}&t={quote(t, safe='')})]({url})"
