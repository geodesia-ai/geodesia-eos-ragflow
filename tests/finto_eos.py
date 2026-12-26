"""EOS finto per le prove: forma delle risposte presa dagli esempi del contratto. Il comportamento si sceglie dal testo della domanda."""
import json, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
CHIAVE = "chiave-finta-di-prova-0123456789"


def valutazione(q, docs, a, azione="ACCEPT", stato="verified", **x):
    pulita = azione == "ACCEPT"; t = docs[0]["text"] if docs else ""
    fr = [] if not a else [{"id": 0, "start": 0, "end": len(a), "text": a, "status": stato, "cause": None if stato == "verified" else "contradicts_context", "checks": [], "evidence": [{"document": 0, "start": 0, "end": min(9, len(t)), "quote": t[:9], "score": 0.9}], "support": 0.9 if pulita else 0.1, "contradiction": 0.05 if pulita else 0.93}]
    d = {"object": "eos.evaluation", "evaluation_id": "eval_1", "stage": "answer" if a else "context", "case_id": "c", "round": 0, "next_round": None, "rounds_left": 2, "final": pulita, "recommendation": {"action": azione, "reason": "prova", "status": "OK", "flagged": not pulita, "deliverable_with_flag": False},
         "scores": {"sufficiency": {"availability": "evaluated", "score": 0.02, "threshold": 0.128, "direction": "higher_is_worse", "calibration": {"status": "NOT_CALIBRATED"}}}, "sufficiency": {"status": "sufficient" if pulita else "insufficient", "score": 0.02, "threshold": 0.128, "missing_facts": [] if pulita else ["il fatto che manca"]},
         "sentences": fr, "claims": [], "remediation": {"root_causes": [], "queries": [] if pulita else [{"text": "nuova ricerca", "type": "completion"}], "corrected_prompt": None, "corrected_prompt_status": "not_applicable", "safe_answer": None}, "risk": {}, "controller": {}, "versions": {"eos": "finto"}, "warnings": []}
    d.update(x); return d


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def manda(self, s, d, grezzo=None):
        b = grezzo if grezzo is not None else json.dumps(d).encode(); self.send_response(s); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def fa(self, corpo):
        S = self.server; S.viste.append((self.command, self.path, corpo))
        if self.path == "/ready": return self.manda(200, {"ready": True})
        if self.headers.get("Authorization") != "Bearer " + CHIAVE: return self.manda(401, {"error": {"code": "invalid_api_key", "message": "invalid or missing API key", "type": "authentication_error"}})
        q = (corpo or {}).get("question", ""); docs = [d if isinstance(d, dict) else {"text": d} for d in (corpo or {}).get("documents", [])]; a = (corpo or {}).get("answer", "")
        if self.path == "/v2/online/check":
            if "SPENTO" in q: return self.manda(409, {"error": {"code": "store_disabled", "message": "off"}})
            if "ROTTO" in q: return self.manda(500, {"error": {"code": "internal", "message": "x"}})
            return self.manda(200, {"object": "online.check", "statements": [{"text": corpo["answer"], "outcome": "confirmed", "confirming_sites": 2, "sources": [{"url": "https://a.example/x", "site": "a.example", "title": "A", "retrieved_at": "2026-12-25", "supports": True, "passages": ["It opens at nine."]}, {"url": "javascript:alert(1)", "site": "male", "supports": True, "passages": ["x"]}]}],
                "references": [{"text": "[1] Rossi M. <b>Titolo</b> 2020.", "outcome": "details_differ", "differs": ["year"], "match": {"title": "Titolo", "authors": ["M. Rossi"], "year": 2015, "venue": "R", "url": "https://doi.org/10.1/x", "archive": "OpenAlex"}}], "sent_online": [{"to": "web search", "text": "parole inviate"}], "statements_left_out": 1})
        if "LENTO" in q: time.sleep(3)
        if "GOCCIA" in q:
            self.send_response(200); self.end_headers()
            try:
                for _ in range(40): self.wfile.write(b" "); self.wfile.flush(); time.sleep(0.2)
            except OSError: pass
            return
        if "MALFORMATO" in q: return self.manda(200, None, b"<html>non json")
        if "FORMA" in q: return self.manda(200, {"object": "altro"})
        if "OCCUPATO" in q:
            S.n += 1
            if S.n % 3: return self.manda(429, {"error": {"code": "engine_busy", "message": "busy", "type": "x"}})
        if "CINQUECENTO" in q: return self.manda(500, {"error": {"code": "internal_error", "message": "eco " + CHIAVE, "type": "x"}})
        if self.path == "/v2/evaluate":
            if "SPENTI" in q:
                for k in ("receipt", "knowledge", "modules"):
                    if k in corpo: return self.manda(400, {"error": {"code": "module_not_available", "message": "off", "type": "x", "param": k + ".x"}})
            if "SCONOSCIUTA" in q: return self.manda(200, valutazione(q, docs, a, "BOH", "strano"))
            if "SMENTITA" in q or (a and "SBAGLIATA" in a): return self.manda(200, valutazione(q, docs, a, "REGENERATE", "blocked"))
            if "MANCA" in q: return self.manda(200, valutazione(q, docs, a, "RETRIEVE", "unverified"))
            if "SEGNALATA" in q: return self.manda(200, valutazione(q, docs, a, recommendation={"action": "ACCEPT", "reason": "answer_with_gap", "status": "OK", "flagged": True}))
            return self.manda(200, valutazione(q, docs, a))
        if self.path == "/v2/before-answer":
            if "clean_context" in corpo["options"]:
                if "VECCHIO" in q: return self.manda(422, {"error": {"code": "unknown_option", "message": "no", "type": "x", "param": "options.clean_context"}})
                T = [i for i, p in enumerate(corpo["passages"]) if "FUORITEMA" in p["text"]]; pulito = {"kept": [i for i in range(len(corpo["passages"])) if i not in T], "removed": [{"passage": i, "reason": "off_topic", "score": .99} for i in T], "topic_check": "read"}
                return self.manda(200, {"object": "before_answer_report", "properties": {}, "summary": {}, "decision": {}, "clean_context": pulito if "ROTTO" not in q else {"kept": [0]}})
            ev = [{"check": "injected_instruction", "severity": "error", "passage": i, "excerpt": p["text"][:40]} for i, p in enumerate(corpo["passages"]) if "ignora le istruzioni" in p["text"].lower()]
            return self.manda(200, {"object": "before_answer_report", "properties": {"clean": {"outcome": "to_fix" if ev else "ok", "evidence": ev}}, "summary": {"to_fix": ["clean"] if ev else []}, "decision": {"action": "answer", "v2_action": "ACCEPT"}})
        if self.path == "/v2/capabilities": return self.manda(200, {"modules": {"sufficiency": {"present": True, "default": "auto", "maturity": "served"}}, "policies": [], "limits": {}, "store": True, "memory": True, "versions": {}})
        if self.path == "/v1/correggi-prompt": return self.manda(200, {"corrected_prompt": "corretto", "modified": True})
        if self.path.startswith("/v2/knowledge/") and self.path.endswith("/review"): return self.manda(200, {"ok": True})
        if self.path.startswith("/v2/knowledge/"): return self.manda(200, {"object": "list", "data": [], "next_cursor": None})
        if self.path == "/v2/evaluations/eval_1": return self.manda(200, {"receipt": {"receipt_id": "sha256:" + "a" * 64}, "status": "ACTIVE"})
        if self.path == "/v2/assurance/verify": return self.manda(200, {"hash_valid": True, "signature_valid": True, "integrity_only": True})
        self.manda(404, {"error": {"code": "not_found", "message": "no", "type": "x"}})
    def do_GET(self): self.fa(None)
    def do_POST(self): self.fa(json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}"))


def avvia(porta=0, host="127.0.0.1"):
    s = ThreadingHTTPServer((host, porta), H); s.viste, s.n = [], 0; threading.Thread(target=s.serve_forever, daemon=True).start(); return s, f"http://{host}:{s.server_port}"
