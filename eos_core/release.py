"""Is there a newer release of this plugin?"""
import re

import httpx

from . import VERSION


def newer_release(plugin, have=VERSION):
    """The number of a newer release of the plugin, or "". Only "EOS status" asks: one request to the public page of the releases, with nothing about you in it. Offline it says nothing."""
    try: at = httpx.head(f"https://github.com/geodesia-ai/geodesia-eos-{plugin}/releases/latest", timeout=3, follow_redirects=False).headers.get("location", "")
    except Exception: return ""                                              # noqa: BLE001 - a notice never stops anything
    m, n = re.search(r"/releases/tag/v(\d+\.\d+\.\d+)$", at), lambda v: tuple(map(int, v.split(".")))
    return m[1] if m and n(m[1]) > n(have) else ""


def update_line(plugin, new): return f"\n\nVersion {new} of this plugin is available: https://github.com/geodesia-ai/geodesia-eos-{plugin}/releases/latest" if new else ""
