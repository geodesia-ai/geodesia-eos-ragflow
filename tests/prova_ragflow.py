"""Prova con un RAGFlow vero già acceso (vedi README, «Tests»). Legge la password di prova da un file di segreti e non stampa mai chiavi.
Uso: prova_ragflow.py prepara|chiave   (poi le prove stanno in prova_ragflow_chat.py)"""
import json, os, re, sys, time
import httpx

RF = os.environ.get("RF", "http://127.0.0.1:18180")
SEGRETI = os.environ.get("SEGRETI", "ragflow_prova.env")      # TEST_PASSWORD, PLUGIN_KEY
STATO = os.environ.get("STATO", "ragflow_prova.json")
EMAIL = "eos-test@example.org"


def segreto(k): return re.search(rf"(?m)^{k}=(.*)$", open(SEGRETI).read())[1]


def stato():
    try: return json.load(open(STATO))
    except FileNotFoundError: return {}


def salva(**k):
    s = stato() | k
    with os.fdopen(os.open(STATO, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f: json.dump(s, f)


def sessione():
    c = httpx.Client(base_url=RF + "/api/v1", timeout=120, trust_env=False)
    p = segreto("TEST_PASSWORD")
    r = c.post("/users", json={"email": EMAIL, "password": p, "nickname": "eos-test"})
    if not r.headers.get("Authorization"): r = c.post("/auth/login", json={"email": EMAIL, "password": p})
    c.headers["Authorization"] = r.headers["Authorization"]
    return c


def vedi(nome, r):
    d = r.json(); print(nome, r.status_code, d.get("code"), str(d.get("message"))[:200]); return d.get("data")




FORNITORE = "OpenAI-API-Compatible"
TESTO = """Pump X200 operating manual.

The maximum working pressure of the Pump X200 is 6 bar.

The warranty of the Pump X200 lasts 24 months from delivery.

Close the inlet valve of the Pump X200 before cleaning the filter.
"""


def prepara():
    """Come farebbe una persona dall'interfaccia, ma via API: fornitori dei modelli, dataset con un documento, chat."""
    c = sessione()
    vedi("fornitore", c.put("/providers", json={"provider_name": FORNITORE}))
    for nome, base, chiave, modelli in (("finto", "http://eosrf-modello-finto:8000/v1", "x", [("fake-embed", "embedding"), ("fake-chat", "chat")]),
                                        ("eos", "http://eos-plugin:8780/v1", segreto("PLUGIN_KEY"), [("fake-chat", "chat"), ("fake-chat@off", "chat"), ("fake-chat@deep", "chat")])):
        vedi("istanza " + nome, c.post(f"/providers/{FORNITORE}/instances", json={"instance_name": nome, "api_key": chiave, "base_url": base,
             "model_info": [{"model_name": m, "model_type": [t], "max_tokens": 8192} for m, t in modelli]}))
    emb, llm = f"fake-embed@finto@{FORNITORE}", f"fake-chat@eos@{FORNITORE}"
    for t, m, i in (("embedding", "fake-embed", "finto"), ("chat", "fake-chat", "eos")):
        vedi("predefinito " + t, c.patch("/models/default", json={"model_provider": FORNITORE, "model_instance": i, "model_name": m, "model_type": t}))
    for x in c.get("/datasets").json()["data"]: vedi("tolgo il dataset di prima", c.request("DELETE", "/datasets", json={"ids": [x["id"]]}))
    ds = vedi("dataset", c.post("/datasets", json={"name": "pumps", "embedding_model": emb, "parse_type": 1, "parser_id": "naive"}))["id"]
    d = vedi("documento", c.post(f"/datasets/{ds}/documents", files={"file": ("pump_x200.txt", TESTO.encode(), "text/plain")}))[0]["id"]
    vedi("parse", c.post(f"/datasets/{ds}/documents/parse", json={"document_ids": [d]}))
    for _ in range(40):
        x = c.get(f"/datasets/{ds}/documents", params={"page": 1, "page_size": 10}).json()["data"]["docs"][0]
        if x["ingestion_status"] in ("COMPLETED", "FAILED"): break
        time.sleep(3)
    print("documento", x["ingestion_status"])
    chat = vedi("chat", c.post("/chats", json={"name": "pumps with EOS", "dataset_ids": [ds], "llm_id": llm}))
    salva(dataset=ds, documento=d, chat=chat["id"] if chat else "", llm=llm)


if __name__ == "__main__":
    if sys.argv[1:] == ["prepara"]: prepara()
    else:
        c = sessione()
        t = vedi("token", c.post("/system/tokens", json={}, params={"name": "eos"}))
        salva(api_key=t["token"])
        f = os.environ["EOS_ENV"]                                        # il file eos.env della plugin
        s = re.sub(r"(?m)^RAGFLOW_KEY=.*$", "RAGFLOW_KEY=" + t["token"], open(f).read()); open(f, "w").write(s)
        print("chiave scritta in eos.env")
