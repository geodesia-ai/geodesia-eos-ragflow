"""Client HTTP di EOS. Non solleva mai per colpa della rete o del servizio: torna un Esito. Regola unica: se qualcosa va storto l'esito è
«non verificato», mai «verificato». La chiave non compare mai in errori, repr o registri."""
from __future__ import annotations
import json, time, uuid
from dataclasses import dataclass, field
from typing import Any, Optional
from urllib.parse import quote, urlencode, urlsplit
import httpx

MAX_RISPOSTA = 16 * 1024 * 1024
RIPROVABILI = {429, 503}


@dataclass
class Esito:
    ok: bool
    stato: int = 0                  # codice HTTP; 0 = nessuna risposta
    dati: Any = None
    codice: str = ""                # codice d'errore di EOS, o: eos_unreachable, eos_timeout, eos_malformed
    messaggio: str = ""
    ms: int = 0
    param: str = ""


class ErroreIndirizzo(ValueError):
    pass


def controlla_indirizzo(url: str) -> str:
    u = (url or "").strip().rstrip("/"); u = u if not u or "://" in u else "http://" + u; p = urlsplit(u)              # «192.168.1.20:8791» basta
    if p.scheme not in ("http", "https") or not p.hostname: raise ErroreIndirizzo("the address must start with http:// or https://")
    if p.username or p.password or p.query or p.fragment: raise ErroreIndirizzo("the address must not contain credentials, ? or #")
    return u


class EosClient:
    def __init__(self, url: str, chiave: str, timeout: float = 180.0, tentativi: int = 3, transport: Optional[httpx.BaseTransport] = None):
        self.url, self._chiave, self.timeout, self.tentativi, self._t = controlla_indirizzo(url), (chiave or "").strip(), timeout, max(1, tentativi), transport

    def __repr__(self): return f"EosClient({self.url!r})"

    def _pulisci(self, s: Any) -> str:
        s = str(s)[:300]
        return s.replace(self._chiave, "***") if self._chiave else s

    def chiama(self, metodo: str, via: str, corpo: Any = None, parametri: Optional[dict] = None, timeout: Optional[float] = None) -> Esito:
        t0 = time.monotonic(); limite = timeout or self.timeout; ultimo = Esito(False, codice="eos_unreachable", messaggio="EOS is not responding")
        q = "?" + urlencode({k: v for k, v in (parametri or {}).items() if v not in (None, "")}) if parametri else ""
        h = {"Accept": "application/json", "X-Request-Id": "ragflow-" + uuid.uuid4().hex}
        if self._chiave: h["Authorization"] = "Bearer " + self._chiave
        for n in range(self.tentativi):
            resta = limite - (time.monotonic() - t0)
            if resta <= 0.05: break
            ultimo = self._una(metodo, self.url + via + q, corpo, h, resta); ultimo.ms = int((time.monotonic() - t0) * 1000)
            if ultimo.ok or ultimo.stato not in RIPROVABILI: return ultimo
            pausa = min(2.0 * (n + 1), max(0.0, limite - (time.monotonic() - t0)))
            if n + 1 < self.tentativi: time.sleep(pausa)
        return ultimo

    def _una(self, metodo, url, corpo, h, resta) -> Esito:
        fine = time.monotonic() + resta
        try:
            with httpx.Client(timeout=httpx.Timeout(resta, connect=min(8.0, resta)), follow_redirects=False, trust_env=False, transport=self._t) as c:
                with c.stream(metodo, url, headers=h, **({} if corpo is None else {"json": corpo})) as r:
                    parti, n = [], 0
                    for b in r.iter_bytes():
                        n += len(b); parti.append(b)
                        if n > MAX_RISPOSTA: return Esito(False, r.status_code, codice="eos_malformed", messaggio="EOS reply too large")
                        if time.monotonic() > fine: return Esito(False, 0, codice="eos_timeout", messaggio="EOS did not finish in time")   # anche se manda un byte ogni tanto
                    stato = r.status_code
        except httpx.TimeoutException: return Esito(False, 0, codice="eos_timeout", messaggio="EOS did not reply in time")
        except (httpx.HTTPError, httpx.InvalidURL, OSError) as e: return Esito(False, 0, codice="eos_unreachable", messaggio=self._pulisci(f"EOS unreachable ({type(e).__name__})"))
        try: d = json.loads(b"".join(parti))
        except (ValueError, RecursionError): d = None
        if stato != 200:
            er = d.get("error") if isinstance(d, dict) else None; er = er if isinstance(er, dict) else {}
            return Esito(False, stato, codice=self._pulisci(er.get("code") or f"http_{stato}"), messaggio=self._pulisci(er.get("message") or f"EOS replied with code {stato}"), param=self._pulisci(er.get("param") or ""))
        if not isinstance(d, dict): return Esito(False, stato, codice="eos_malformed", messaggio="EOS replied with unreadable content")
        return Esito(True, stato, d)

    # --- rotte (nomi del contratto eos_v2.openapi.yaml)
    def valuta(self, corpo: dict) -> Esito:
        e = self.chiama("POST", "/v2/evaluate", corpo)
        if e.ok:
            r = e.dati.get("recommendation")
            if e.dati.get("object") != "eos.evaluation" or not isinstance(r, dict) or not isinstance(r.get("action"), str) or not isinstance(e.dati.get("evaluation_id"), str):
                return Esito(False, e.stato, codice="eos_malformed", messaggio="the EOS evaluation does not have the expected shape", ms=e.ms)
        return e

    def prima(self, corpo: dict) -> Esito:
        e = self.chiama("POST", "/v2/before-answer", corpo)
        if e.ok and (e.dati.get("object") != "before_answer_report" or not isinstance(e.dati.get("decision"), dict) or not isinstance(e.dati.get("properties"), dict)):
            return Esito(False, e.stato, codice="eos_malformed", messaggio="the context check does not have the expected shape", ms=e.ms)
        return e

    def correggi(self, corpo: dict) -> Esito: return self.chiama("POST", "/v1/correggi-prompt", corpo)
    def pronto(self) -> Esito: return self.chiama("GET", "/ready", timeout=10)
    def capacita(self) -> Esito: return self.chiama("GET", "/v2/capabilities", timeout=20)
    def conoscenza(self, cosa: str, applicazione: str, **p) -> Esito:
        if cosa not in ("conflicts", "proposals", "commits", "debt", "recalls"): raise ValueError(cosa)
        return self.chiama("GET", f"/v2/knowledge/{cosa}", parametri={"application": applicazione, **p}, timeout=30)
    def sapere(self, applicazione: str, **p) -> Esito: return self.chiama("GET", "/sapere", None, {"application": applicazione, **p}, 60)
    def rivedi(self, proposta: str, corpo: dict) -> Esito: return self.chiama("POST", f"/v2/knowledge/proposals/{quote(proposta, safe='')}/review", corpo, timeout=30)
    def valutazione(self, i: str) -> Esito: return self.chiama("GET", f"/v2/evaluations/{quote(i, safe='')}", timeout=30)
    def garanzia(self, i: str) -> Esito: return self.chiama("GET", f"/v2/assurance/{quote(i, safe='')}", timeout=30)
    def verifica_ricevuta(self, r: dict) -> Esito: return self.chiama("POST", "/v2/assurance/verify", r, timeout=30)
