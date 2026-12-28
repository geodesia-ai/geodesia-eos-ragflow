"""A fake EOS for the tests: the shape of the replies comes from the examples of the contract. The behaviour is chosen by the text of the question."""
import json, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
KEY = "fake-test-key-0123456789"


def evaluation_id(q, docs, a, action="ACCEPT", state="verified", **x):
    clean = action == "ACCEPT"; t = docs[0]["text"] if docs else ""
    fr = [] if not a else [{"id": 0, "start": 0, "end": len(a), "text": a, "status": state, "cause": None if state == "verified" else "contradicts_context", "checks": [], "evidence": [{"document": 0, "start": 0, "end": min(9, len(t)), "quote": t[:9], "score": 0.9}], "support": 0.9 if clean else 0.1, "contradiction": 0.05 if clean else 0.93}]
    d = {"object": "eos.evaluation", "evaluation_id": "eval_1", "stage": "answer" if a else "context", "case_id": "c", "round": 0, "next_round": None, "rounds_left": 2, "final": clean, "recommendation": {"action": action, "reason": "try_it", "status": "OK", "flagged": not clean, "deliverable": clean, "not_deliverable": [] if clean else ["flagged"], "deliverable_with_flag": False},
         "scores": {"sufficiency": {"availability": "evaluated", "score": 0.02, "threshold": 0.128, "direction": "higher_is_worse", "calibration": {"status": "NOT_CALIBRATED"}}}, "sufficiency": {"status": "sufficient" if clean else "insufficient", "score": 0.02, "threshold": 0.128, "missing_facts": [] if clean else ["the missing fact"]},
         "sentences": fr, "claims": [], "remediation": {"root_causes": [], "queries": [] if clean else [{"text": "new search", "type": "completion"}], "corrected_prompt": None, "corrected_prompt_status": "not_applicable", "safe_answer": None}, "risk": {}, "controller": {}, "versions": {"eos": "fake"}, "warnings": []}
    d.update(x); return d


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, s, d, raw=None):
        b = raw if raw is not None else json.dumps(d).encode(); self.send_response(s); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def does(self, body):
        S = self.server; S.views.append((self.command, self.path, body))
        if self.path == "/ready": return self.send(200, {"ready": True})
        if self.headers.get("Authorization") != "Bearer " + KEY: return self.send(401, {"error": {"code": "invalid_api_key", "message": "invalid or missing API key", "type": "authentication_error"}})
        q = (body or {}).get("question", ""); docs = [d if isinstance(d, dict) else {"text": d} for d in (body or {}).get("documents", [])]; a = (body or {}).get("answer", "")
        if self.path == "/v2/online/check":
            if "OFF" in q: return self.send(409, {"error": {"code": "store_disabled", "message": "off"}})
            if "BROKEN" in q: return self.send(500, {"error": {"code": "internal", "message": "x"}})
            return self.send(200, {"object": "online.check", "statements": [{"text": body["answer"], "outcome": "confirmed", "confirming_sites": 2, "sources": [{"url": "https://a.example/x", "site": "a.example", "title": "A", "retrieved_at": "2026-12-25", "supports": True, "passages": ["It opens at nine."]}, {"url": "javascript:alert(1)", "site": "male", "supports": True, "passages": ["x"]}]}],
                "references": [{"text": "[1] Smith J. <b>Title</b> 2020.", "outcome": "details_differ", "differs": ["year"], "match": {"title": "Title", "authors": ["J. Smith"], "year": 2015, "venue": "R", "url": "https://doi.org/10.1/x", "archive": "OpenAlex"}}], "sent_online": [{"to": "web search", "text": "words sent"}], "statements_left_out": 1})
        if "SLOW" in q: time.sleep(3)
        if "DROP" in q:
            self.send_response(200); self.end_headers()
            try:
                for _ in range(40): self.wfile.write(b" "); self.wfile.flush(); time.sleep(0.2)
            except OSError: pass
            return
        if "MALFORMED" in q: return self.send(200, None, b"<html>non json")
        if "SHAPE" in q: return self.send(200, {"object": "other"})
        if "BUSY" in q:
            S.n += 1
            if S.n % 3: return self.send(429, {"error": {"code": "engine_busy", "message": "busy", "type": "x"}})
        if "FIVE_HUNDRED" in q: return self.send(500, {"error": {"code": "internal_error", "message": "eco " + KEY, "type": "x"}})
        if self.path == "/v2/evaluate":
            if "OFF_VALUES" in q:
                for k in ("receipt", "knowledge", "modules"):
                    if k in body: return self.send(400, {"error": {"code": "module_not_available", "message": "off", "type": "x", "param": k + ".x"}})
            if "UNKNOWN" in q: return self.send(200, evaluation_id(q, docs, a, "BOH", "strange"))
            if "CONTRADICTED" in q or (a and "WRONG" in a): return self.send(200, evaluation_id(q, docs, a, "REGENERATE", "blocked"))
            if "MISSING" in q: return self.send(200, evaluation_id(q, docs, a, "RETRIEVE", "unverified"))
            if "FLAGGED" in q: return self.send(200, evaluation_id(q, docs, a, recommendation={"action": "ACCEPT", "reason": "answer_with_gap", "status": "OK", "flagged": True}))
            return self.send(200, evaluation_id(q, docs, a))
        if self.path == "/v2/before-answer":
            if "clean_context" in body["options"]:
                if "OLD" in q: return self.send(422, {"error": {"code": "unknown_option", "message": "no", "type": "x", "param": "options.clean_context"}})
                T = [i for i, p in enumerate(body["passages"]) if "OFFTOPIC" in p["text"]]; cleaned = {"kept": [i for i in range(len(body["passages"])) if i not in T], "removed": [{"passage": i, "reason": "off_topic", "score": .99} for i in T], "topic_check": "read"}
                return self.send(200, {"object": "before_answer_report", "properties": {}, "summary": {}, "decision": {}, "clean_context": cleaned if "BROKEN" not in q else {"kept": [0]}})
            ev = [{"check": "injected_instruction", "severity": "error", "passage": i, "excerpt": p["text"][:40]} for i, p in enumerate(body["passages"]) if "ignore the instructions" in p["text"].lower()]
            return self.send(200, {"object": "before_answer_report", "properties": {"clean": {"outcome": "to_fix" if ev else "ok", "evidence": ev}}, "summary": {"to_fix": ["clean"] if ev else []}, "decision": {"action": "answer", "v2_action": "ACCEPT"}})
        if self.path == "/v2/capabilities": return self.send(200, {"modules": {"sufficiency": {"present": True, "default": "auto", "maturity": "served"}}, "policies": [], "limits": {}, "store": True, "memory": True, "versions": {}})
        if self.path == "/v1/correct-prompt": return self.send(200, {"corrected_prompt": "fixed", "modified": True})
        if self.path.startswith("/v2/knowledge/") and self.path.endswith("/review"): return self.send(200, {"ok": True})
        if self.path.startswith("/v2/knowledge/"): return self.send(200, {"object": "list", "data": [], "next_cursor": None})
        if self.path == "/v2/evaluations/eval_1": return self.send(200, {"receipt": {"receipt_id": "sha256:" + "a" * 64}, "status": "ACTIVE"})
        if self.path == "/v2/assurance/verify": return self.send(200, {"hash_valid": True, "signature_valid": True, "integrity_only": True})
        self.send(404, {"error": {"code": "not_found", "message": "no", "type": "x"}})
    def do_GET(self): self.does(None)
    def do_POST(self): self.does(json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}"))


def start(port=0, host="127.0.0.1"):
    s = ThreadingHTTPServer((host, port), H); s.views, s.n = [], 0; threading.Thread(target=s.serve_forever, daemon=True).start(); return s, f"http://{host}:{s.server_port}"
