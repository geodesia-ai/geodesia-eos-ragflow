"""HTTP client of EOS. It never raises because of the network or the service: it returns an Outcome. One rule: if anything goes wrong the outcome is
"not verified", never "verified". The key never appears in errors, repr or logs."""
from __future__ import annotations
import json, time, uuid
from dataclasses import dataclass, field
from typing import Any, Optional
from urllib.parse import quote, urlencode, urlsplit
import httpx

MAX_ANSWER = 16 * 1024 * 1024
RETRYABLE = {429, 503}


@dataclass
class Outcome:
    ok: bool
    state: int = 0                  # codice HTTP; 0 = nessuna risposta
    payload: Any = None
    code: str = ""                # error code of EOS, or: eos_unreachable, eos_timeout, eos_malformed
    message: str = ""
    ms: int = 0
    param: str = ""


class AddressError(ValueError):
    pass


def check_address(url: str) -> str:
    u = (url or "").strip().rstrip("/"); u = u if not u or "://" in u else "http://" + u; p = urlsplit(u)              # "192.168.1.20:8791" is enough
    if p.scheme not in ("http", "https") or not p.hostname: raise AddressError("the address must start with http:// or https://")
    if p.username or p.password or p.query or p.fragment: raise AddressError("the address must not contain credentials, ? or #")
    return u


class EosClient:
    def __init__(self, url: str, key: str, timeout: float = 180.0, attempts: int = 3, transport: Optional[httpx.BaseTransport] = None):
        self.url, self._key, self.timeout, self.attempts, self._t = check_address(url), (key or "").strip(), timeout, max(1, attempts), transport

    def __repr__(self): return f"EosClient({self.url!r})"

    def _clean_up(self, s: Any) -> str:
        s = str(s)[:300]
        return s.replace(self._key, "***") if self._key else s

    def call(self, method: str, via: str, body: Any = None, params: Optional[dict] = None, timeout: Optional[float] = None) -> Outcome:
        t0 = time.monotonic(); limit = timeout or self.timeout; last = Outcome(False, code="eos_unreachable", message="EOS is not responding")
        q = "?" + urlencode({k: v for k, v in (params or {}).items() if v not in (None, "")}) if params else ""
        h = {"Accept": "application/json", "X-Request-Id": "ragflow-" + uuid.uuid4().hex}
        if self._key: h["Authorization"] = "Bearer " + self._key
        for n in range(self.attempts):
            stays = limit - (time.monotonic() - t0)
            if stays <= 0.05: break
            last = self._a_(method, self.url + via + q, body, h, stays); last.ms = int((time.monotonic() - t0) * 1000)
            if last.ok or last.state not in RETRYABLE: return last
            pause = min(2.0 * (n + 1), max(0.0, limit - (time.monotonic() - t0)))
            if n + 1 < self.attempts: time.sleep(pause)
        return last

    def _a_(self, method, url, body, h, stays) -> Outcome:
        end = time.monotonic() + stays
        try:
            with httpx.Client(timeout=httpx.Timeout(stays, connect=min(8.0, stays)), follow_redirects=False, trust_env=False, transport=self._t) as c:
                with c.stream(method, url, headers=h, **({} if body is None else {"json": body})) as r:
                    parts, n = [], 0
                    for b in r.iter_bytes():
                        n += len(b); parts.append(b)
                        if n > MAX_ANSWER: return Outcome(False, r.status_code, code="eos_malformed", message="EOS reply too large")
                        if time.monotonic() > end: return Outcome(False, 0, code="eos_timeout", message="EOS did not finish in time")   # even if it sends one byte now and then
                    state = r.status_code
        except httpx.TimeoutException: return Outcome(False, 0, code="eos_timeout", message="EOS did not reply in time")
        except (httpx.HTTPError, httpx.InvalidURL, OSError) as e: return Outcome(False, 0, code="eos_unreachable", message=self._clean_up(f"EOS unreachable ({type(e).__name__})"))
        try: d = json.loads(b"".join(parts))
        except (ValueError, RecursionError): d = None
        if state != 200:
            er = d.get("error") if isinstance(d, dict) else None; er = er if isinstance(er, dict) else {}
            return Outcome(False, state, code=self._clean_up(er.get("code") or f"http_{state}"), message=self._clean_up(er.get("message") or f"EOS replied with code {state}"), param=self._clean_up(er.get("param") or ""))
        if not isinstance(d, dict): return Outcome(False, state, code="eos_malformed", message="EOS replied with unreadable content")
        return Outcome(True, state, d)

    # --- routes (names of the contract eos_v2.openapi.yaml)
    def evaluate(self, body: dict) -> Outcome:
        e = self.call("POST", "/v2/evaluate", body)
        if e.ok:
            r = e.payload.get("recommendation")
            if e.payload.get("object") != "eos.evaluation" or not isinstance(r, dict) or not isinstance(r.get("action"), str) or not isinstance(e.payload.get("evaluation_id"), str):
                return Outcome(False, e.state, code="eos_malformed", message="the EOS evaluation does not have the expected shape", ms=e.ms)
        return e

    def before(self, body: dict) -> Outcome:
        e = self.call("POST", "/v2/before-answer", body)
        if e.ok and (e.payload.get("object") != "before_answer_report" or not isinstance(e.payload.get("decision"), dict) or not isinstance(e.payload.get("properties"), dict)):
            return Outcome(False, e.state, code="eos_malformed", message="the context check does not have the expected shape", ms=e.ms)
        return e

    def correct(self, body: dict) -> Outcome: return self.call("POST", "/v1/correct-prompt", body)
    def ready(self) -> Outcome: return self.call("GET", "/ready", timeout=10)
    def capabilities(self) -> Outcome: return self.call("GET", "/v2/capabilities", timeout=20)
    def knowledge_section(self, what: str, application: str, **p) -> Outcome:
        if what not in ("conflicts", "proposals", "commits", "debt", "recalls"): raise ValueError(what)
        return self.call("GET", f"/v2/knowledge/{what}", params={"application": application, **p}, timeout=30)
    def knowledge(self, application: str, **p) -> Outcome: return self.call("GET", "/v2/knowledge/browse", None, {"application": application, **p}, 60)
    def review(self, proposal: str, body: dict) -> Outcome: return self.call("POST", f"/v2/knowledge/proposals/{quote(proposal, safe='')}/review", body, timeout=30)
    def evaluation_id(self, i: str) -> Outcome: return self.call("GET", f"/v2/evaluations/{quote(i, safe='')}", timeout=30)
    def warranty(self, i: str) -> Outcome: return self.call("GET", f"/v2/assurance/{quote(i, safe='')}", timeout=30)
    def verify_receipt(self, r: dict) -> Outcome: return self.call("POST", "/v2/assurance/verify", r, timeout=30)
