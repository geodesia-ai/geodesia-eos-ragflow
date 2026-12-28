"""Panels and dashboard in the storage of the plugin (session.storage: bytes only, no list of keys, no atomic operation, get on a missing key raises).
An index (`index`) keeps the latest rows for the dashboard and knows what to delete; each panel is kept in compressed chunks `p/<id>/<n>`."""
from __future__ import annotations
import json, threading, time, zlib
from typing import Any, List, Optional

CHUNK, MAXIMUM, MAX_ROWS = 700_000, 8_000_000, 400
_lock = threading.RLock()                                                            # the plugin runs in one process: enough against lost updates


class Archive:
    def __init__(self, storage: Any): self.s = storage

    def _read_(self, k: str) -> Optional[bytes]:
        return self.s.get(k) if self.s.exist(k) else None

    def _remove(self, k: str) -> None:
        try:
            if self.s.exist(k): self.s.delete(k)
        except Exception: pass

    def index(self) -> List[dict]:
        b = self._read_("index")
        if not b: return []
        try: x = json.loads(zlib.decompress(b))
        except (ValueError, zlib.error): return []
        return [r for r in x if isinstance(r, dict) and isinstance(r.get("id"), str)] if isinstance(x, list) else []

    def save(self, i: str, view: dict, expires: int, origin: str) -> None:
        b = zlib.compress(json.dumps({"expires": expires, "view": view}, ensure_ascii=False).encode("utf-8", "replace"), 6)
        if len(b) > MAXIMUM: raise ValueError("panel too large")
        chunks = [b[k:k + CHUNK] for k in range(0, len(b), CHUNK)]
        for n, x in enumerate(chunks): self.s.set(f"p/{i}/{n}", x)
        with _lock:
            now_at = time.time(); rows = self.index(); keep = [r for r in rows if r.get("expires", 0) > now_at][-(MAX_ROWS - 1):]; alive = {r["id"] for r in keep}
            keep.append({"id": i, "n": len(chunks), "expires": expires, "t": int(now_at), "action": view["action"], "clean": view["clean"], "ms": view["ms"], "question": view["question"][:200],
                          "sufficiency": view["sufficiency"]["state"], "counts": view["counts"], "reason": view["reason"], "with_answer": bool(view["answer"]), "origin": origin})
            self.s.set("index", zlib.compress(json.dumps(keep, ensure_ascii=False).encode("utf-8", "replace")))
            for r in rows:
                if r["id"] not in alive: [self._remove(f"p/{r['id']}/{n}") for n in range(int(r.get("n", 1)))]

    def load(self, i: str) -> Optional[dict]:
        parts, n = [], 0
        while n * CHUNK <= MAXIMUM:
            b = self._read_(f"p/{i}/{n}")
            if b is None: break
            parts.append(b); n += 1
            if len(b) < CHUNK: break
        if not parts: return None
        try: d = json.loads(zlib.decompress(b"".join(parts)))
        except (ValueError, zlib.error): return None
        return d["view"] if d.get("expires", 0) > time.time() else None


def dashboard(rows: List[dict]) -> dict:
    """Only counts and measured times: no estimate. The times are those seen by the plugin."""
    r = [x for x in rows if x.get("with_answer")]; ms = sorted(x["ms"] for x in rows if isinstance(x.get("ms"), int) and x["ms"] > 0 and x.get("action") != "NOT_VERIFIED")
    q = lambda f: ms[min(len(ms) - 1, int(f * len(ms)))] if ms else None
    per: dict = {}
    for x in rows: per[x.get("action", "REVIEW")] = per.get(x.get("action", "REVIEW"), 0) + 1
    return {"total": len(rows), "answers": len(r), "accepted": sum(1 for x in r if x.get("clean")), "stopped": sum(1 for x in r if x.get("action") in ("REGENERATE", "ABSTAIN", "RETRIEVE")),
            "to_review": sum(1 for x in r if x.get("action") in ("REVIEW", "VERIFY") or (x.get("action") == "ACCEPT" and not x.get("clean"))), "not_verified": sum(1 for x in r if x.get("action") == "NOT_VERIFIED"),
            "by_action": per, "ms_median": q(0.5), "ms_p95": q(0.95), "rows": list(reversed(rows))[:100],
            "without_sources": [{"question": x["question"], "t": x["t"], "id": x["id"]} for x in {y["question"]: y for y in rows if "INSUFF" in str(y.get("sufficiency", "")).upper()}.values()][::-1][:20]}
