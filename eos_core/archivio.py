"""Pannelli e cruscotto nella memoria del plugin (session.storage: solo byte, nessun elenco di chiavi, nessuna operazione atomica, get su chiave assente solleva).
Un indice (`indice`) tiene le ultime righe per il cruscotto e sa che cosa cancellare; ogni pannello sta in pezzi compressi `p/<id>/<n>`."""
from __future__ import annotations
import json, threading, time, zlib
from typing import Any, List, Optional

PEZZO, MASSIMO, MAX_RIGHE = 700_000, 8_000_000, 400
_serratura = threading.RLock()                                                            # il plugin gira in un processo: basta contro gli aggiornamenti persi


class Archivio:
    def __init__(self, storage: Any): self.s = storage

    def _leggi(self, k: str) -> Optional[bytes]:
        return self.s.get(k) if self.s.exist(k) else None

    def _togli(self, k: str) -> None:
        try:
            if self.s.exist(k): self.s.delete(k)
        except Exception: pass

    def indice(self) -> List[dict]:
        b = self._leggi("indice")
        if not b: return []
        try: x = json.loads(zlib.decompress(b))
        except (ValueError, zlib.error): return []
        return [r for r in x if isinstance(r, dict) and isinstance(r.get("id"), str)] if isinstance(x, list) else []

    def salva(self, i: str, vista: dict, scade: int, origine: str) -> None:
        b = zlib.compress(json.dumps({"scade": scade, "vista": vista}, ensure_ascii=False).encode("utf-8", "replace"), 6)
        if len(b) > MASSIMO: raise ValueError("panel too large")
        pezzi = [b[k:k + PEZZO] for k in range(0, len(b), PEZZO)]
        for n, x in enumerate(pezzi): self.s.set(f"p/{i}/{n}", x)
        with _serratura:
            ora = time.time(); righe = self.indice(); tieni = [r for r in righe if r.get("scade", 0) > ora][-(MAX_RIGHE - 1):]; vivi = {r["id"] for r in tieni}
            tieni.append({"id": i, "n": len(pezzi), "scade": scade, "t": int(ora), "azione": vista["azione"], "pulita": vista["pulita"], "ms": vista["ms"], "domanda": vista["domanda"][:200],
                          "sufficienza": vista["sufficienza"]["stato"], "conteggi": vista["conteggi"], "motivo": vista["motivo"], "con_risposta": bool(vista["risposta"]), "origine": origine})
            self.s.set("indice", zlib.compress(json.dumps(tieni, ensure_ascii=False).encode("utf-8", "replace")))
            for r in righe:
                if r["id"] not in vivi: [self._togli(f"p/{r['id']}/{n}") for n in range(int(r.get("n", 1)))]

    def carica(self, i: str) -> Optional[dict]:
        parti, n = [], 0
        while n * PEZZO <= MASSIMO:
            b = self._leggi(f"p/{i}/{n}")
            if b is None: break
            parti.append(b); n += 1
            if len(b) < PEZZO: break
        if not parti: return None
        try: d = json.loads(zlib.decompress(b"".join(parti)))
        except (ValueError, zlib.error): return None
        return d["vista"] if d.get("scade", 0) > time.time() else None


def cruscotto(righe: List[dict]) -> dict:
    """Solo conteggi e tempi misurati: nessuna stima. I tempi sono quelli visti dal plugin."""
    r = [x for x in righe if x.get("con_risposta")]; ms = sorted(x["ms"] for x in righe if isinstance(x.get("ms"), int) and x["ms"] > 0 and x.get("azione") != "NOT_VERIFIED")
    q = lambda f: ms[min(len(ms) - 1, int(f * len(ms)))] if ms else None
    per: dict = {}
    for x in righe: per[x.get("azione", "REVIEW")] = per.get(x.get("azione", "REVIEW"), 0) + 1
    return {"totale": len(righe), "risposte": len(r), "accettate": sum(1 for x in r if x.get("pulita")), "fermate": sum(1 for x in r if x.get("azione") in ("REGENERATE", "ABSTAIN", "RETRIEVE")),
            "da_rivedere": sum(1 for x in r if x.get("azione") in ("REVIEW", "VERIFY") or (x.get("azione") == "ACCEPT" and not x.get("pulita"))), "non_verificate": sum(1 for x in r if x.get("azione") == "NOT_VERIFIED"),
            "per_azione": per, "ms_mediana": q(0.5), "ms_p95": q(0.95), "righe": list(reversed(righe))[:100],
            "senza_fonti": [{"domanda": x["domanda"], "t": x["t"], "id": x["id"]} for x in {y["domanda"]: y for y in righe if "INSUFF" in str(y.get("sufficienza", "")).upper()}.values()][::-1][:20]}
