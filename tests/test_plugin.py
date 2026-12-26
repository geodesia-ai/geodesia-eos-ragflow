"""Prove della plugin: EOS vero con motore finto (eos_finto.py, senza GPU), EOS finto per i guasti (finto_eos.py), modello e RAGFlow finti.
    python -m pytest tests -q          (servono httpx e pytest; con EOS_SOURCE, la cartella del codice di EOS, anche il suo ambiente)"""
import json, os, re, socket, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest

QUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(QUI), QUI]
import finto_eos, modello_finto
from app import prompt, scelta, strumenti
from app.impostazioni import Impostazioni
from app.server import crea
from eos_core import registro

CHIAVE = "chiave-finta-della-plugin"
TESTO = "Pump X200 operating manual. The maximum working pressure of the Pump X200 is 6 bar. The warranty of the Pump X200 lasts 24 months from delivery."


def porta() -> int:
    with socket.socket() as s: s.bind(("127.0.0.1", 0)); return s.getsockname()[1]


class Rf(BaseHTTPRequestHandler):
    """RAGFlow finto: le sole rotte che la plugin usa, nella forma vista su RAGFlow 1.1.0."""
    plugin = ""
    def log_message(self, *a): pass
    def manda(self, d):
        b = json.dumps(d).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        u = urlsplit(self.path); p = u.path.removeprefix("/api/v1/"); pagina = int(parse_qs(u.query).get("page", ["1"])[0])
        uno = lambda x: x if pagina == 1 else []
        if p == "datasets": d = uno([{"id": "ds1"}, {"id": "ds2"}])
        elif p == "datasets/ds1/documents": d = {"docs": uno([{"id": "d1", "name": "pump_x200.txt", "ingestion_status": "COMPLETED", "status": "1", "chunk_count": 1, "meta_fields": {"valid_from": "2026-01-01"}}])}
        elif p == "datasets/ds2/documents": d = {"docs": uno([{"id": "d2", "name": "segreto.txt", "ingestion_status": "COMPLETED", "status": "1", "chunk_count": 1, "meta_fields": {}}])}
        elif p == "datasets/ds1/documents/d1/chunks": d = {"chunks": uno([{"content": TESTO}])}
        elif p == "datasets/ds2/documents/d2/chunks": d = {"chunks": uno([{"content": "The maximum working pressure of the secret pump is 99 bar."}])}
        elif p == "chats": d = {"chats": [{"id": "c1", "name": "pumps"}]}
        else: return self.manda({"code": 102, "message": "no"})
        self.manda({"code": 0, "data": d})
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path.endswith("/retrieval"): return self.manda({"code": 0, "data": {"chunks": [{"content": TESTO, "document_keyword": "pump_x200.txt"}]}})
        m = [{"role": "system", "content": sistema()}] + d["messages"]                                  # la chat di RAGFlow: mette i brani e chiama la plugin
        r = httpx.post(Rf.plugin + "/v1/chat/completions", json={"model": "fake-chat", "messages": m}, headers={"Authorization": "Bearer " + CHIAVE}, timeout=60)
        self.manda(r.json())


def sistema(testo=TESTO, nome="pump_x200.txt"):
    return f"Answer from the sources.\n      {{}}\n------\n\nID: 0\n├── Title: {nome}\n└── Content:\n{testo}\n      The above is the knowledge base.".replace("{}", "")


def servi(s):
    threading.Thread(target=s.serve_forever, daemon=True).start(); return f"http://127.0.0.1:{s.server_port}"


@pytest.fixture(scope="session")
def mondo():
    if "EOS_SOURCE" not in os.environ: pytest.skip("set EOS_SOURCE: folder with the code of the EOS service")
    d = tempfile.mkdtemp(dir=os.environ.get("TMPDIR")); os.chmod(d, 0o700); p = porta()
    eos = subprocess.Popen([sys.executable, "-B", os.path.join(QUI, "eos_finto.py"), str(p), d])
    for _ in range(240):
        try:
            if httpx.get(f"http://127.0.0.1:{p}/ready", timeout=1).status_code == 200: break
        except httpx.HTTPError: time.sleep(.5)
    llm, llm_url = modello_finto.avvia()
    rf = ThreadingHTTPServer(("127.0.0.1", 0), Rf); rf_url = servi(rf)
    yield {"eos": f"http://127.0.0.1:{p}", "llm": llm_url, "rf": rf_url + "/api/v1"}
    eos.terminate(); eos.wait(10)


def plugin(mondo, **altro):
    env = {"EOS_URL": mondo["eos"], "EOS_KEY": "k", "LLM_URL": mondo["llm"], "PLUGIN_KEY": CHIAVE, "RAGFLOW_URL": mondo["rf"], "RAGFLOW_KEY": "rf-finta", "DATA_DIR": tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))} | altro
    imp = Impostazioni(env); s = crea(imp, "127.0.0.1", 0); u = servi(s); imp.pagine = u
    return imp, u


@pytest.fixture(scope="session")
def p(mondo):
    imp, u = plugin(mondo); Rf.plugin = u
    w = imp.lavoro(imp.eos())
    for _ in range(100):
        if w.stato["fase"] == "pronto": break
        time.sleep(.2)
    assert w.stato["fase"] == "pronto" and w.stato["pronti"] == 2, w.stato
    return imp, u


def chiedi(u, q, storia=(), modello="fake-chat", sys_=None, **k):
    m = [{"role": "system", "content": sys_ if sys_ is not None else sistema()}, *storia, {"role": "user", "content": q}]
    r = httpx.post(u + "/v1/chat/completions", json={"model": modello, "messages": m, **k}, headers={"Authorization": "Bearer " + CHIAVE}, timeout=60)
    return r if k.get("stream") else r.json()["choices"][0]["message"]["content"]


Q = "What is the maximum working pressure of the Pump X200?"


def test_formati_dei_brani():
    chat, b = prompt.brani(sistema()); assert chat and b[0]["title"] == "pump_x200.txt" and b[0]["content"] == TESTO
    assert prompt.brani("x\n[ID:ab12] Uno.\n[ID:cd34] Due.\n")[1][1]["content"] == "Due."
    assert prompt.brani("s <sources></sources>") == (True, [])
    assert prompt.brani("Give a title to this conversation.") == (False, [])


def test_risposta_verificata_stesso_ordine_di_dify(p):
    r = chiedi(p[1], Q)
    assert r.startswith("**With EOS** · every sentence checked\n\n[![⏻ Turn EOS off](") and "Think deeper](" in r
    assert "6 bar" in r and "**Was there enough information?**" in r and "sentences confirmed by your documents" in r and "Open the panel with the sources](" in r
    assert r.index("Was there enough") < r.index("sentences confirmed") and ("[ID:0]" in r)           # con un segno RAGFlow non infila citazioni nel rapporto


def test_frase_inventata_riscritta(p):
    r = chiedi(p[1], Q + " zebra")
    assert "**What EOS corrected in the first draft**" in r and "**✕ The pump tolerates forty purple zebras" in r and "What EOS told the model" in r
    assert "zebras" not in r.split("**Was there enough")[0]


def test_brani_del_grafo_solo_dagli_stessi_dataset(p):
    chiedi(p[1], Q + " zebra"); visto = json.dumps(modello_finto.VISTE[-3:]); assert "99 bar" not in visto


@pytest.mark.parametrize("q,modello", [("without eos: " + Q, "fake-chat"), (Q + " ○", "fake-chat"), (Q, "fake-chat@off")])
def test_eos_spento(p, q, modello):
    r = chiedi(p[1], q, modello=modello); assert r.startswith("**Without EOS** · nobody checked this answer") and "Turn EOS on](" in r and "confirmed" not in r
    assert "○" not in modello_finto.VISTE[-1]["messages"][-1]["content"]


def test_la_scelta_resta_nella_conversazione_e_la_storia_si_pulisce(p):
    prima = chiedi(p[1], "without eos: " + Q)
    storia = [{"role": "user", "content": "without eos: " + Q}, {"role": "assistant", "content": prima}]
    assert chiedi(p[1], "And the warranty of the Pump X200?", storia).startswith("**Without EOS**")
    buona = chiedi(p[1], Q + " zebra"); chiedi(p[1], "And the warranty of the Pump X200?", [{"role": "user", "content": Q}, {"role": "assistant", "content": buona}])
    detto = modello_finto.VISTE[-1]["messages"]; vecchia = next(m["content"] for m in detto if m["role"] == "assistant")
    assert "Was there enough" not in vecchia and "Turn EOS" not in vecchia and "6 bar" in vecchia and "With EOS" not in vecchia


def test_pulsante_poi_rigenera(p):
    q = "What is the warranty of the Pump X200, in months?"; r = chiedi(p[1], q)
    u = re.search(r"Turn EOS off\]\([^)]*\)\]\(([^)]+)\)", r)[1]; assert httpx.get(u).status_code == 200
    assert chiedi(p[1], q).startswith("**Without EOS**")
    assert chiedi(p[1], q).startswith("**With EOS**")                                                # un clic vale una volta
    assert httpx.get(u.replace("m=off", "m=on")).status_code == 400                                  # collegamento firmato


def test_think_deeper(p):
    r = chiedi(p[1], Q, modello="fake-chat@deep"); assert "Think deeper: the same model" in r and "☑ Think deeper](" in r


def online(u): return [c for c in u.viste if c[1] == "/v2/online/check"]


def test_controllo_online(mondo):
    s, eu = finto_eos.avvia()
    try:
        fai = lambda **k: plugin(mondo, EOS_URL=eu, EOS_KEY=finto_eos.CHIAVE, **k)[1]
        def giro(u, q, **k):
            prima = len(online(s)); r = chiedi(u, q, **k); return r, [c for _, _, c in online(s)[prima:]]
        u = fai()
        r, n = giro(u, Q); assert not n and "☐ Online check](" in r and "🌐" not in r
        r, n = giro(u, Q + " ◍"); assert len(n) == 1 and set(n[0]) == {"question", "answer", "max_seconds"} and n[0]["question"] == Q and "[ID:" not in n[0]["answer"] and "6 bar" in n[0]["answer"]        # mai i documenti
        assert "Online check: the web is asked too." in r and "☑ Online check](" in r and "☐ Think deeper](" in r
        x = r.split("**🌐 Online check**")[1]; assert "Confirmed online" in x and "2 sites" in x and "(<https://a.example/x>)" in x and "javascript" not in x and "<b>" not in x and "parole inviate" in x and "does not mean false" in x
        a_fondo = lambda: [c.get("reading", {}).get("depth") for _, p_, c in s.viste if p_ == "/v2/evaluate"][-1] == "deep"      # il finto EOS non dichiara la lettura: si guarda la richiesta
        r, n = giro(u, "think deeper: online check: " + Q); assert n and a_fondo() and "☑ Online check](" in r
        for m, deep in (("fake-chat@online", False), ("fake-chat@deep-online", True)):
            r, n = giro(u, Q, modello=m); assert n and a_fondo() == deep and "☑ Online check](" in r
        storia = [{"role": "user", "content": Q + " ◍"}, {"role": "assistant", "content": chiedi(u, Q + " ◍")}]
        r, n = giro(u, "And the warranty of the Pump X200?", storia=storia); assert len(n) == 1 and "☑ Online check](" in r                    # resta scelto nella conversazione
        detto = next(m["content"] for m in modello_finto.VISTE[-1]["messages"] if m["role"] == "assistant"); assert "🌐" not in detto and "parole inviate" not in detto
        # il pulsante: si accende da solo, senza toccare think deeper
        q = "What is the warranty of the Pump X200?"; r = chiedi(u, q)
        assert httpx.get(re.search(r"Online check\]\([^)]*\)\]\(([^)]+)\)", r)[1]).status_code == 200
        r, n = giro(u, q); assert n and "☑ Online check](" in r and "☐ Think deeper](" in r
        r, n = giro(u, "without eos: online check: " + Q); assert not n and "Online check" not in r
        r, n = giro(fai(ONLINE_CHECK="always"), Q); assert n and "🌐" in r and "☑ Online check](" not in r and "☐ Online check](" not in r
        r, n = giro(fai(ONLINE_CHECK="never"), Q + " ◈", modello="fake-chat@online"); assert not n and a_fondo() and "Online check" not in r
        for q, parola in (("SPENTO", "administrator"), ("ROTTO", "did not finish")):
            r, n = giro(u, q + " " + Q + " ◍"); assert parola in r and "sentences confirmed by your documents" in r and "**With EOS**" in r
    finally: s.shutdown()


def test_controllo_online_impostazione_sbagliata():
    with pytest.raises(ValueError, match="ONLINE_CHECK"): Impostazioni({"ONLINE_CHECK": "sometimes", "DATA_DIR": tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))})


def test_controllo_online_eos_vero_spento_dall_operatore(p):
    assert "is not available in this EOS" in chiedi(p[1], Q + " ◍")


def test_controllo_online_rotta_vera_con_web_finto(mondo, tmp_path):
    n = porta(); eos = subprocess.Popen([sys.executable, "-B", os.path.join(QUI, "eos_finto.py"), str(n), str(tmp_path)], env=os.environ | {"FINTO_WEB": "1"})
    try:
        for _ in range(240):
            try:
                if httpx.get(f"http://127.0.0.1:{n}/ready", timeout=1).status_code == 200: break
            except httpx.HTTPError: time.sleep(.5)
        u = plugin(mondo, EOS_URL=f"http://127.0.0.1:{n}", RAGFLOW_KEY="")[1]
        r = chiedi(u, Q + " zebra ◍"); assert "What EOS corrected" in r
        x = r.split("**🌐 Online check**")[1]; assert "zebras" not in x and "6 bar" in x                                     # si cerca solo la risposta riscritta
        r = chiedi(u, Q + " ◍"); x = r.split("**🌐 Online check**")[1]
        assert "example.org" in x and "(<https://example.org/pump-x200>)" in x and "What was sent online" in x, x
        i = re.search(r"/ui/pannello#([\w-]{32})", r)[1]; v = httpx.post(u + "/api/pannello", json={"id": i}).json()
        assert v["in_rete"]["stato"] == "fatto" and v["in_rete"]["frasi"][0]["fonti"][0]["url"] == "https://example.org/pump-x200" and v["in_rete"]["inviati"]
        h = {"Authorization": "Bearer " + CHIAVE}; a = {"question": Q, "answer": "The maximum working pressure of the Pump X200 is 6 bar.", "documents": "[ID:a] " + TESTO}
        v = httpx.post(u + "/tools/verify_answer", json=a | {"online_check": True}, headers=h, timeout=60).json()
        assert "🌐" in v["online_check"] and v["online_check"] in v["report"] and v["verified"]
        assert httpx.post(u + "/tools/verify_answer", json=a, headers=h, timeout=60).json()["online_check"] == ""
    finally: eos.terminate(); eos.wait(10)


def test_interruttore_vietato(mondo):
    u = plugin(mondo, EOS_CHAT_SWITCH="false")[1]
    for q in ("without eos: " + Q, Q + " ○"):
        r = chiedi(u, q); assert r.startswith("**With EOS**") and "Turn EOS" not in r
    assert chiedi(u, Q, modello="fake-chat@off").startswith("**Without EOS**")                    # il modello scelto nelle impostazioni della chat vale sempre


def test_eos_non_risponde(mondo):
    r = chiedi(plugin(mondo, EOS_URL="http://127.0.0.1:1")[1], Q)
    assert "not verified" in r and "not verified" in r.split("\n")[0] and "Confirmed" not in r and "Answer supported" not in r


@pytest.mark.parametrize("q", ["SCONOSCIUTA", "MALFORMATO", "CINQUECENTO", "FORMA"])
def test_guasti_mai_verificata(mondo, q):
    s, u = finto_eos.avvia()
    try: r = chiedi(plugin(mondo, EOS_URL=u, EOS_KEY=finto_eos.CHIAVE)[1], q + " " + Q)
    finally: s.shutdown()
    assert "✅" not in r and "Confirmed" not in r


def test_senza_fonti_e_richieste_di_servizio(p):
    assert "not verified" in chiedi(p[1], Q, sys_="<sources></sources>").split("\n")[0].lower()
    assert "With EOS" not in chiedi(p[1], "Say hello", sys_="Give a title.")


def test_cite_degli_agenti_non_riscrive(p):
    testo = "**With EOS** · every sentence checked\n\nThe pressure is 6 bar.\n\n---\n\n#### report"
    assert chiedi(p[1], testo, sys_="You are an agent for adding correct citations to the given text by user.\n[ID:x] y") == testo


def test_flusso_e_chiave(p):
    r = chiedi(p[1], Q, stream=True); assert r.text.startswith(": checking") and "data: [DONE]" in r.text and "With EOS" in r.text
    assert httpx.post(p[1] + "/v1/chat/completions", json={"model": "x", "messages": []}).status_code == 401
    assert httpx.post(p[1] + "/mcp", json={"id": 1, "method": "tools/list"}, headers={"Authorization": "Bearer no"}).status_code == 401


def test_strumenti_e_mcp(p):
    H = {"Authorization": "Bearer " + CHIAVE}
    def mcp(m, pa=None): return httpx.post(p[1] + "/mcp", json={"jsonrpc": "2.0", "id": 1, "method": m, "params": pa or {}}, headers=H, timeout=60).json()["result"]
    assert mcp("initialize")["serverInfo"]["name"] == "geodesia-eos" and {t["name"] for t in mcp("tools/list")["tools"]} == set(strumenti.STRUMENTI)
    v = json.loads(mcp("tools/call", {"name": "verify_answer", "arguments": {"question": Q, "answer": "The maximum working pressure of the Pump X200 is 6 bar.", "documents": "[ID:a] " + TESTO}})["content"][0]["text"])
    assert v["verified"] and v["supported"] == 1 and v["receipt_id"] and v["evaluation_id"]
    t = lambda n, **a: httpx.post(f"{p[1]}/tools/{n}", json=a, headers=H, timeout=60).json()
    x = t("memory_and_receipts", what="receipt", evaluation_id=v["evaluation_id"]); assert x.get("intact") is True or x["error"] == "store_disabled", x            # il motore finto non ha l'archivio delle valutazioni
    assert t("check_context", question=Q, documents=[{"content": TESTO, "document_name": "pump_x200.txt"}])["verified"]
    assert t("eos_status")["ready"] and t("memory_and_receipts", what="conflicts")["verified"]
    assert t("correct_prompt", prompt_template="no placeholder", documents=[TESTO])["error"] == "invalid_template"


def test_pagine(p):
    u = p[1]; api = lambda a, **d: httpx.post(f"{u}/api/{a}", json=d, timeout=60)
    for n in ("chat", "grafo", "laboratorio", "memoria", "cruscotto", "pannello"): assert "Geodesia EOS" in httpx.get(f"{u}/ui/{n}").text
    assert httpx.get(u + "/ui/app.js").status_code == 200 and httpx.get(u + "/ui/../app/server.py").status_code == 404
    b = httpx.get(u + "/pulsante.svg", params={"t": "<script>", "p": "1"}); assert b.headers["content-type"] == "image/svg+xml" and "<script>" not in b.text
    r = chiedi(u, Q); i = re.search(r"/ui/pannello#([\w-]{32})", r)[1]
    assert api("pannello", id=i).json()["domanda"] == Q and api("cruscotto").json()["totale"] > 0
    g = api("costruzione").json(); assert g["totale"] == 2 and g["pronti"] == 2 and len(g["documenti"]) == 2
    assert api("sapere").status_code in (200, 404)                                                  # /sapere c'è solo nell'immagine Docker di EOS
    assert api("laboratorio", domanda=Q, risposta="It is 6 bar.", documenti=[{"testo": TESTO}]).json()["azione"]
    assert httpx.post(u + "/api/cruscotto", content=b"{}", headers={"Content-Type": "text/plain"}).status_code == 415
    ev = [json.loads(x[6:]) for x in api("chat", domanda=Q, eos="si").text.splitlines() if x.startswith("data: ")]
    assert [e["tipo"] for e in ev] == ["attesa", "testo", "verifica", "fine"] and "Turn EOS" not in ev[1]["testo"]
    senza = api("chat", domanda=Q, eos="no").text; assert '"verifica"' not in senza and "6 bar" in senza


def test_risposta_fermata_intera_e_data_sbagliata():
    from eos_core import servizio, vista; from eos_core.client import Esito
    v = {"object": "eos.evaluation", "recommendation": {"action": "REGENERATE", "flagged": True, "status": "OK", "reason": "not_localized"}, "sentences": [{"id": 0, "start": 0, "end": 2, "text": "Ab", "status": "unverified", "cause": "not_localized"}]}
    assert "does not hold as a whole" in vista.riepilogo(vista.costruisci(Esito(True, 200, v), "q", [{"text": "t"}], "Ab"))
    assert servizio.corpo_valuta("q", [], "a", as_of="31/02/2026")["as_of"] == "31/02/2026" and servizio.corpo_valuta("q", [], "a", as_of="31/12/2025")["as_of"] == "2025-12-31"      # EOS rifiuta la prima: mai «oggi» in silenzio


DUE = "Answer from the sources.\n------\n\nID: 0\n├── Title: parking.txt\n└── Content:\nFUORITEMA Visitor parking is behind the building.\n\n------\n\nID: 1\n├── Title: pump_x200.txt\n└── Content:\n" + TESTO + "\n      The above is the knowledge base."


@pytest.mark.parametrize("q,pulito", [("", True), ("VECCHIO ", False), ("ROTTO ", False)])
def test_al_modello_arrivano_solo_i_brani_in_tema(mondo, q, pulito):
    s, eu = finto_eos.avvia(); modello_finto.VISTE.clear()
    try:
        u = plugin(mondo, EOS_URL=eu, EOS_KEY=finto_eos.CHIAVE)[1]; r = chiedi(u, q + Q, sys_=DUE); letto = modello_finto.VISTE[0]["messages"][0]["content"]
        assert ("FUORITEMA" not in letto) == pulito and "6 bar" in letto and "ID: 1" in letto                      # il numero della citazione non cambia
        assert ("1 of 2 passages out of the context" in r and "off topic: parking.txt" in r) == pulito, r
        d = [b for _, p, b in s.viste if p == "/v2/evaluate"][-1]["documents"] if hasattr(s, "viste") else []
        assert not d or any("FUORITEMA" in x["text"] for x in d) != pulito
        x = httpx.post(f"{u}/tools/check_context", json={"question": q + Q, "documents": [{"content": "FUORITEMA parking", "document_name": "parking.txt"}, {"content": TESTO, "document_name": "pump_x200.txt"}]}, headers={"Authorization": "Bearer " + CHIAVE}, timeout=60).json()
        assert [d["title"] for d in x["documents"]] == (["pump_x200.txt"] if pulito else ["parking.txt", "pump_x200.txt"]) and x["context_cleaned"] == pulito and len(x["removed"]) == pulito
    finally: s.shutdown()
