"""Tests of the plugin: real EOS with a fake engine (real_eos_fake_engine.py, no GPU), fake EOS for the faults (fake_eos.py), fake model and RAGFlow.
    python -m pytest tests -q          (needs httpx and pytest; with EOS_SOURCE, the folder of the EOS code, its environment too)"""
import json, os, re, socket, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE]
import fake_eos, fake_model
from app import prompt, choice, tools
from app.settings import Settings
from app.server import create
from eos_core import registry

KEY = "fake-plugin-key"
TEXT = "Pump X200 operating manual. The maximum working pressure of the Pump X200 is 6 bar. The warranty of the Pump X200 lasts 24 months from delivery."


def port() -> int:
    with socket.socket() as s: s.bind(("127.0.0.1", 0)); return s.getsockname()[1]


class Rf(BaseHTTPRequestHandler):
    """A fake RAGFlow: only the routes the plugin uses, in the form seen on RAGFlow 1.1.0."""
    plugin = ""
    def log_message(self, *a): pass
    def send(self, d):
        b = json.dumps(d).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        u = urlsplit(self.path); p = u.path.removeprefix("/api/v1/"); page = int(parse_qs(u.query).get("page", ["1"])[0])
        one = lambda x: x if page == 1 else []
        if p == "datasets": d = one([{"id": "ds1"}, {"id": "ds2"}])
        elif p == "datasets/ds1/documents": d = {"docs": one([{"id": "d1", "name": "pump_x200.txt", "ingestion_status": "COMPLETED", "status": "1", "chunk_count": 1, "meta_fields": {"valid_from": "2026-01-01"}}])}
        elif p == "datasets/ds2/documents": d = {"docs": one([{"id": "d2", "name": "secret.txt", "ingestion_status": "COMPLETED", "status": "1", "chunk_count": 1, "meta_fields": {}}])}
        elif p == "datasets/ds1/documents/d1/chunks": d = {"chunks": one([{"content": TEXT}])}
        elif p == "datasets/ds2/documents/d2/chunks": d = {"chunks": one([{"content": "The maximum working pressure of the secret pump is 99 bar."}])}
        elif p == "chats": d = {"chats": [{"id": "c1", "name": "pumps"}]}
        else: return self.send({"code": 102, "message": "no"})
        self.send({"code": 0, "data": d})
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path.endswith("/retrieval"): return self.send({"code": 0, "data": {"chunks": [{"content": TEXT, "document_keyword": "pump_x200.txt"}]}})
        m = [{"role": "system", "content": system()}] + d["messages"]                                  # the RAGFlow chat: it puts the passages in and calls the plugin
        r = httpx.post(Rf.plugin + "/v1/chat/completions", json={"model": "fake-chat", "messages": m}, headers={"Authorization": "Bearer " + KEY}, timeout=60)
        self.send(r.json())


def system(text=TEXT, name="pump_x200.txt"):
    return f"Answer from the sources.\n      {{}}\n------\n\nID: 0\n├── Title: {name}\n└── Content:\n{text}\n      The above is the knowledge base.".replace("{}", "")


def serve(s):
    threading.Thread(target=s.serve_forever, daemon=True).start(); return f"http://127.0.0.1:{s.server_port}"


@pytest.fixture(scope="session")
def world():
    if "EOS_SOURCE" not in os.environ: pytest.skip("set EOS_SOURCE: folder with the code of the EOS service")
    d = tempfile.mkdtemp(dir=os.environ.get("TMPDIR")); os.chmod(d, 0o700); p = port()
    eos = subprocess.Popen([sys.executable, "-B", os.path.join(HERE, "real_eos_fake_engine.py"), str(p), d])
    for _ in range(240):
        try:
            if httpx.get(f"http://127.0.0.1:{p}/ready", timeout=1).status_code == 200: break
        except httpx.HTTPError: time.sleep(.5)
    llm, llm_url = fake_model.start()
    rf = ThreadingHTTPServer(("127.0.0.1", 0), Rf); rf_url = serve(rf)
    yield {"eos": f"http://127.0.0.1:{p}", "llm": llm_url, "rf": rf_url + "/api/v1"}
    eos.terminate(); eos.wait(10)


def plugin(world, **other):
    env = {"EOS_URL": world["eos"], "EOS_KEY": "k", "LLM_URL": world["llm"], "PLUGIN_KEY": KEY, "RAGFLOW_URL": world["rf"], "RAGFLOW_KEY": "fake-ragflow-key", "DATA_DIR": tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))} | other
    cfg = Settings(env); s = create(cfg, "127.0.0.1", 0); u = serve(s); cfg.pages = u
    return cfg, u


@pytest.fixture(scope="session")
def p(world):
    cfg, u = plugin(world); Rf.plugin = u
    w = cfg.job(cfg.eos())
    for _ in range(100):
        if w.state["phase"] == "ready": break
        time.sleep(.2)
    assert w.state["phase"] == "ready" and w.state["ready_count"] == 2, w.state
    return cfg, u


def ask(u, q, history=(), model="fake-chat", sys_=None, **k):
    m = [{"role": "system", "content": sys_ if sys_ is not None else system()}, *history, {"role": "user", "content": q}]
    r = httpx.post(u + "/v1/chat/completions", json={"model": model, "messages": m, **k}, headers={"Authorization": "Bearer " + KEY}, timeout=60)
    return r if k.get("stream") else r.json()["choices"][0]["message"]["content"]


Q = "What is the maximum working pressure of the Pump X200?"


def test_passage_formats():
    chat, b = prompt.passages(system()); assert chat and b[0]["title"] == "pump_x200.txt" and b[0]["content"] == TEXT
    assert prompt.passages("x\n[ID:ab12] One.\n[ID:cd34] Two.\n")[1][1]["content"] == "Two."
    assert prompt.passages("s <sources></sources>") == (True, [])
    assert prompt.passages("Give a title to this conversation.") == (False, [])


def test_answer_verified_same_order_of_dify(p):
    r = ask(p[1], Q)
    assert r.startswith("**With EOS** · every sentence checked\n\n[![⏻ Turn EOS off](") and "Think deeper](" in r
    assert "6 bar" in r and "**Was there enough information?**" in r and "sentences confirmed by your documents" in r and "Open the panel with the sources](" in r
    assert r.index("Was there enough") < r.index("sentences confirmed") and ("[ID:0]" in r)           # with a mark RAGFlow does not insert citations in the report


def test_sentence_invented_rewritten(p):
    r = ask(p[1], Q + " zebra")
    assert "**What EOS corrected in the first draft**" in r and "**✕ The pump tolerates forty purple zebras" in r and "What EOS told the model" in r
    assert "zebras" not in r.split("**Was there enough")[0]


@pytest.mark.parametrize("q, written, judged", [(Q, 0, 1), (Q + " MISSING", 1, 2), (Q + " FLAGGED", 0, 1), (Q + " FIVE_HUNDRED", 0, 1)])
def test_new_searches_only_when_the_draft_does_not_hold(world, q, written, judged):
    """EOS writes them once, RAGFlow runs them, and the answer is written again. For an answer that holds nobody asks for them."""
    s, url = fake_eos.start(); _, u = plugin(world, EOS_URL=url, EOS_KEY=fake_eos.KEY); ask(u, q); E = [b for _, r, b in s.views if r == "/v2/evaluate"]
    assert sum("queries" not in (b.get("modules") or {}) for b in E) == written and len({b["answer"] + str(b["round"]) for b in E if b.get("answer")}) == judged


def test_passages_of_the_graph_only_from_the_same_dataset(p):
    ask(p[1], Q + " zebra"); seen = json.dumps(fake_model.SEEN[-3:]); assert "99 bar" not in seen


@pytest.mark.parametrize("q,model", [("without eos: " + Q, "fake-chat"), (Q + " ○", "fake-chat"), (Q, "fake-chat@off")])
def test_eos_off(p, q, model):
    r = ask(p[1], q, model=model); assert r.startswith("**Without EOS** · nobody checked this answer") and "Turn EOS on](" in r and "confirmed" not in r
    assert "○" not in fake_model.SEEN[-1]["messages"][-1]["content"]


def test_the_choice_stays_in_the_conversation_and_the_history_is_cleaned(p):
    before = ask(p[1], "without eos: " + Q)
    history = [{"role": "user", "content": "without eos: " + Q}, {"role": "assistant", "content": before}]
    assert ask(p[1], "And the warranty of the Pump X200?", history).startswith("**Without EOS**")
    good = ask(p[1], Q + " zebra"); ask(p[1], "And the warranty of the Pump X200?", [{"role": "user", "content": Q}, {"role": "assistant", "content": good}])
    told = fake_model.SEEN[-1]["messages"]; old_version = next(m["content"] for m in told if m["role"] == "assistant")
    assert "Was there enough" not in old_version and "Turn EOS" not in old_version and "6 bar" in old_version and "With EOS" not in old_version


def test_button_then_regenerate(p):
    q = "What is the warranty of the Pump X200, in months?"; r = ask(p[1], q)
    u = re.search(r"Turn EOS off\]\([^)]*\)\]\(([^)]+)\)", r)[1]; assert httpx.get(u).status_code == 200
    assert ask(p[1], q).startswith("**Without EOS**")
    assert ask(p[1], q).startswith("**With EOS**")                                                # a click counts once
    assert httpx.get(u.replace("m=off", "m=on")).status_code == 400                                  # signed link


def test_think_deeper(p):
    r = ask(p[1], Q, model="fake-chat@deep"); assert "Think deeper: the same model" in r and "☑ Think deeper](" in r


def online(u): return [c for c in u.views if c[1] == "/v2/online/check"]


def test_online_check(world):
    s, eu = fake_eos.start()
    try:
        make = lambda **k: plugin(world, EOS_URL=eu, EOS_KEY=fake_eos.KEY, **k)[1]
        def round(u, q, **k):
            before = len(online(s)); r = ask(u, q, **k); return r, [c for _, _, c in online(s)[before:]]
        u = make()
        r, n = round(u, Q); assert not n and "☐ Online check](" in r and "🌐" not in r
        r, n = round(u, Q + " ◍"); assert len(n) == 1 and set(n[0]) == {"question", "answer", "max_seconds"} and n[0]["question"] == Q and "[ID:" not in n[0]["answer"] and "6 bar" in n[0]["answer"]        # never the documents
        assert "Online check: the web is asked too." in r and "☑ Online check](" in r and "☐ Think deeper](" in r
        x = r.split("**🌐 Online check**")[1]; assert "Confirmed online" in x and "2 sites" in x and "(<https://a.example/x>)" in x and "javascript" not in x and "<b>" not in x and "words sent" in x and "does not mean false" in x
        deep_read = lambda: [c.get("reading", {}).get("depth") for _, p_, c in s.views if p_ == "/v2/evaluate"][-1] == "deep"      # the fake EOS does not declare the reading: look at the request
        r, n = round(u, "think deeper: online check: " + Q); assert n and deep_read() and "☑ Online check](" in r
        for m, deep in (("fake-chat@online", False), ("fake-chat@deep-online", True)):
            r, n = round(u, Q, model=m); assert n and deep_read() == deep and "☑ Online check](" in r
        history = [{"role": "user", "content": Q + " ◍"}, {"role": "assistant", "content": ask(u, Q + " ◍")}]
        r, n = round(u, "And the warranty of the Pump X200?", history=history); assert len(n) == 1 and "☑ Online check](" in r                    # the choice stays in the conversation
        told = next(m["content"] for m in fake_model.SEEN[-1]["messages"] if m["role"] == "assistant"); assert "🌐" not in told and "words sent" not in told
        # the button: it switches on by itself, without touching think deeper
        q = "What is the warranty of the Pump X200?"; r = ask(u, q)
        assert httpx.get(re.search(r"Online check\]\([^)]*\)\]\(([^)]+)\)", r)[1]).status_code == 200
        r, n = round(u, q); assert n and "☑ Online check](" in r and "☐ Think deeper](" in r
        r, n = round(u, "without eos: online check: " + Q); assert not n and "Online check" not in r
        r, n = round(make(ONLINE_CHECK="always"), Q); assert n and "🌐" in r and "☑ Online check](" not in r and "☐ Online check](" not in r
        r, n = round(make(ONLINE_CHECK="never"), Q + " ◈", model="fake-chat@online"); assert not n and deep_read() and "Online check" not in r
        for q, word in (("OFF", "administrator"), ("BROKEN", "did not finish")):
            r, n = round(u, q + " " + Q + " ◍"); assert word in r and "sentences confirmed by your documents" in r and "**With EOS**" in r
    finally: s.shutdown()


def test_check_online_setting_wrong():
    with pytest.raises(ValueError, match="ONLINE_CHECK"): Settings({"ONLINE_CHECK": "sometimes", "DATA_DIR": tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))})


def test_check_online_eos_real_off_from_the_operator(p):
    assert "is not available in this EOS" in ask(p[1], Q + " ◍")


def test_check_online_route_true_with_web_fake(world, tmp_path):
    n = port(); eos = subprocess.Popen([sys.executable, "-B", os.path.join(HERE, "real_eos_fake_engine.py"), str(n), str(tmp_path)], env=os.environ | {"FAKE_WEB": "1"})
    try:
        for _ in range(240):
            try:
                if httpx.get(f"http://127.0.0.1:{n}/ready", timeout=1).status_code == 200: break
            except httpx.HTTPError: time.sleep(.5)
        u = plugin(world, EOS_URL=f"http://127.0.0.1:{n}", RAGFLOW_KEY="")[1]
        r = ask(u, Q + " zebra ◍"); assert "What EOS corrected" in r
        x = r.split("**🌐 Online check**")[1]; assert "zebras" not in x and "6 bar" in x                                     # only the rewritten answer is searched
        r = ask(u, Q + " ◍"); x = r.split("**🌐 Online check**")[1]
        assert "example.org" in x and "(<https://example.org/pump-x200>)" in x and "What was sent online" in x, x
        i = re.search(r"/ui/panel#([\w-]{32})", r)[1]; v = httpx.post(u + "/api/panel", json={"id": i}).json()
        assert v["online_result"]["state"] == "done" and v["online_result"]["sentences"][0]["sources"][0]["url"] == "https://example.org/pump-x200" and v["online_result"]["sent"]
        h = {"Authorization": "Bearer " + KEY}; a = {"question": Q, "answer": "The maximum working pressure of the Pump X200 is 6 bar.", "documents": "[ID:a] " + TEXT}
        v = httpx.post(u + "/tools/verify_answer", json=a | {"online_check": True}, headers=h, timeout=60).json()
        assert "🌐" in v["online_check"] and v["online_check"] in v["report"] and v["verified"]
        assert httpx.post(u + "/tools/verify_answer", json=a, headers=h, timeout=60).json()["online_check"] == ""
    finally: eos.terminate(); eos.wait(10)


def test_switch_forbidden(world):
    u = plugin(world, EOS_CHAT_SWITCH="false")[1]
    for q in ("without eos: " + Q, Q + " ○"):
        r = ask(u, q); assert r.startswith("**With EOS**") and "Turn EOS" not in r
    assert ask(u, Q, model="fake-chat@off").startswith("**Without EOS**")                    # the model chosen in the settings of the chat always applies


def test_eos_does_not_reply(world):
    r = ask(plugin(world, EOS_URL="http://127.0.0.1:1")[1], Q)
    assert "not verified" in r and "not verified" in r.split("\n")[0] and "Confirmed" not in r and "Answer supported" not in r


@pytest.mark.parametrize("q", ["UNKNOWN", "MALFORMED", "FIVE_HUNDRED", "SHAPE"])
def test_faults_never_verified(world, q):
    s, u = fake_eos.start()
    try: r = ask(plugin(world, EOS_URL=u, EOS_KEY=fake_eos.KEY)[1], q + " " + Q)
    finally: s.shutdown()
    assert "✅" not in r and "Confirmed" not in r


def test_without_sources_and_requests_of_service(p):
    assert "not verified" in ask(p[1], Q, sys_="<sources></sources>").split("\n")[0].lower()
    assert "With EOS" not in ask(p[1], "Say hello", sys_="Give a title.")


def test_agents_cite_does_not_rewrite(p):
    text = "**With EOS** · every sentence checked\n\nThe pressure is 6 bar.\n\n---\n\n#### report"
    assert ask(p[1], text, sys_="You are an agent for adding correct citations to the given text by user.\n[ID:x] y") == text


def test_stream_and_key(p):
    r = ask(p[1], Q, stream=True); assert r.text.startswith(": checking") and "data: [DONE]" in r.text and "With EOS" in r.text
    assert httpx.post(p[1] + "/v1/chat/completions", json={"model": "x", "messages": []}).status_code == 401
    assert httpx.post(p[1] + "/mcp", json={"id": 1, "method": "tools/list"}, headers={"Authorization": "Bearer no"}).status_code == 401


def test_tools_and_mcp(p):
    H = {"Authorization": "Bearer " + KEY}
    def mcp(m, pa=None): return httpx.post(p[1] + "/mcp", json={"jsonrpc": "2.0", "id": 1, "method": m, "params": pa or {}}, headers=H, timeout=60).json()["result"]
    assert mcp("initialize")["serverInfo"]["name"] == "geodesia-eos" and {t["name"] for t in mcp("tools/list")["tools"]} == set(tools.TOOLS)
    v = json.loads(mcp("tools/call", {"name": "verify_answer", "arguments": {"question": Q, "answer": "The maximum working pressure of the Pump X200 is 6 bar.", "documents": "[ID:a] " + TEXT}})["content"][0]["text"])
    assert v["verified"] and v["supported"] == 1 and v["receipt_id"] and v["evaluation_id"]
    t = lambda n, **a: httpx.post(f"{p[1]}/tools/{n}", json=a, headers=H, timeout=60).json()
    x = t("memory_and_receipts", what="receipt", evaluation_id=v["evaluation_id"]); assert x.get("intact") is True or x["error"] == "store_disabled", x            # the fake engine has no archive of evaluations
    assert t("check_context", question=Q, documents=[{"content": TEXT, "document_name": "pump_x200.txt"}])["verified"]
    assert t("eos_status")["ready"] and t("memory_and_receipts", what="conflicts")["verified"]
    assert t("correct_prompt", prompt_template="no placeholder", documents=[TEXT])["error"] == "invalid_template"


def test_pages(p):
    u = p[1]; api = lambda a, **d: httpx.post(f"{u}/api/{a}", json=d, timeout=60)
    for n in ("chat", "graph", "lab", "memory", "dashboard", "panel"): assert "Geodesia EOS" in httpx.get(f"{u}/ui/{n}").text
    assert httpx.get(u + "/ui/app.js").status_code == 200 and httpx.get(u + "/ui/../app/server.py").status_code == 404
    b = httpx.get(u + "/button.svg", params={"t": "<script>", "p": "1"}); assert b.headers["content-type"] == "image/svg+xml" and "<script>" not in b.text
    r = ask(u, Q); i = re.search(r"/ui/panel#([\w-]{32})", r)[1]
    assert api("panel", id=i).json()["question"] == Q and api("dashboard").json()["total"] > 0
    g = api("building").json(); assert g["total"] == 2 and g["ready_count"] == 2 and len(g["documents"]) == 2
    assert api("knowledge").status_code in (200, 404)                                                  # /v2/knowledge/browse exists only in the Docker image of EOS
    assert api("lab", question=Q, answer="It is 6 bar.", documents=[{"text": TEXT}]).json()["action"]
    assert httpx.post(u + "/api/dashboard", content=b"{}", headers={"Content-Type": "text/plain"}).status_code == 415
    ev = [json.loads(x[6:]) for x in api("chat", question=Q, eos="yes").text.splitlines() if x.startswith("data: ")]
    assert [e["kind"] for e in ev] == ["waiting", "text", "verify", "end"] and "Turn EOS" not in ev[1]["text"]
    without = api("chat", question=Q, eos="no").text; assert '"verify"' not in without and "6 bar" in without


def test_answer_stopped_whole_and_date_wrong():
    from eos_core import service, view; from eos_core.client import Outcome
    v = {"object": "eos.evaluation", "recommendation": {"action": "REGENERATE", "flagged": True, "status": "OK", "reason": "not_localized"}, "sentences": [{"id": 0, "start": 0, "end": 2, "text": "Ab", "status": "unverified", "cause": "not_localized"}]}
    assert "does not hold as a whole" in view.report(view.build(Outcome(True, 200, v), "q", [{"text": "t"}], "Ab"))
    assert service.evaluation_body("q", [], "a", as_of="31/02/2026")["as_of"] == "31/02/2026" and service.evaluation_body("q", [], "a", as_of="31/12/2025")["as_of"] == "2025-12-31"      # EOS rejects the first: never "today" in silence


DUE = "Answer from the sources.\n------\n\nID: 0\n├── Title: parking.txt\n└── Content:\nOFFTOPIC Visitor parking is behind the building.\n\n------\n\nID: 1\n├── Title: pump_x200.txt\n└── Content:\n" + TEXT + "\n      The above is the knowledge base."


@pytest.mark.parametrize("q,cleaned", [("", True), ("OLD ", False), ("BROKEN ", False)])
def test_to_the_model_arrive_only_the_passages_in_topic(world, q, cleaned):
    s, eu = fake_eos.start(); fake_model.SEEN.clear()
    try:
        u = plugin(world, EOS_URL=eu, EOS_KEY=fake_eos.KEY)[1]; r = ask(u, q + Q, sys_=DUE); was_read = fake_model.SEEN[0]["messages"][0]["content"]
        assert ("OFFTOPIC" not in was_read) == cleaned and "6 bar" in was_read and "ID: 1" in was_read                      # the number of the citation does not change
        assert ("1 of 2 passages out of the context" in r and "off topic: parking.txt" in r) == cleaned, r
        d = [b for _, p, b in s.views if p == "/v2/evaluate"][-1]["documents"] if hasattr(s, "views") else []
        assert not d or any("OFFTOPIC" in x["text"] for x in d) != cleaned
        x = httpx.post(f"{u}/tools/check_context", json={"question": q + Q, "documents": [{"content": "OFFTOPIC parking", "document_name": "parking.txt"}, {"content": TEXT, "document_name": "pump_x200.txt"}]}, headers={"Authorization": "Bearer " + KEY}, timeout=60).json()
        assert [d["title"] for d in x["documents"]] == (["pump_x200.txt"] if cleaned else ["parking.txt", "pump_x200.txt"]) and x["context_cleaned"] == cleaned and len(x["removed"]) == cleaned
    finally: s.shutdown()


@pytest.mark.parametrize("at, new", [("https://github.com/x/y/releases/tag/v99.0.10", "99.0.10"), ("https://github.com/x/y/releases/tag/v0.0.9", ""), ("", ""), (None, "")])
def test_a_newer_release_is_said_by_the_status_only(monkeypatch, at, new):
    from types import SimpleNamespace as N
    from eos_core import release
    def head(url, **k):
        assert set(k) == {"timeout", "follow_redirects"}, "no key and nothing else in the request"
        if at is None: raise OSError("offline")
        return N(headers={"location": at})
    monkeypatch.setattr(release, "httpx", N(head=head))
    from eos_core.client import EosClient
    assert tools.eos_status(N(eos=lambda: EosClient("http://127.0.0.1:9", "k", timeout=2)), {})["update"] == new


def test_the_searches_are_written_once():
    """EOS writes them when it reads the question. The judgement of an answer never asks for them again: it takes the ones of the question, when the passages are not enough."""
    from eos_core import service
    D = [{"text": "a", "title": "t"}]; b = service.evaluation_body("q", D, "a"); assert b["modules"] == {"queries": "off"} and "modules" not in service.evaluation_body("q", D) and "modules" not in service.evaluation_body("q", D, "a", memory=False)
    assert service.evaluation_body("q", D, "a", integrita=False)["modules"] == {"queries": "off", "integrity": "off"}
    V = lambda action, state="insufficient": {"action": action, "sufficiency": {"state": state}, "missing": [], "searches": []}; C = {"missing": ["m"], "searches": ["s"]}
    for v, filled in ((V("ACCEPT", "sufficient"), False), (V("ACCEPT"), True), (V("REGENERATE"), True), (V("NOT_VERIFIED"), False)):
        r = service.with_searches(v, C); assert (r["searches"] == ["s"] and r["missing"] == ["m"]) is filled, v
    assert service.with_searches(V("ACCEPT"), None)["searches"] == []
