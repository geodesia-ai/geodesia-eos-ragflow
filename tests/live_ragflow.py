"""Test with a real RAGFlow already running (see README, "Tests"). It reads the test password from a secrets file and never prints keys.
Usage: live_ragflow.py prepare|key   (the tests are in live_ragflow_chat.py)"""
import json, os, re, sys, time
import httpx

RF = os.environ.get("RF", "http://127.0.0.1:18180")
SECRETS = os.environ.get("SECRETS", "ragflow_test.env")      # TEST_PASSWORD, PLUGIN_KEY
STATE = os.environ.get("STATE", "ragflow_test.json")
EMAIL = "eos-test@example.org"


def secret(k): return re.search(rf"(?m)^{k}=(.*)$", open(SECRETS).read())[1]


def state():
    try: return json.load(open(STATE))
    except FileNotFoundError: return {}


def save(**k):
    s = state() | k
    with os.fdopen(os.open(STATE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f: json.dump(s, f)


def session_():
    c = httpx.Client(base_url=RF + "/api/v1", timeout=120, trust_env=False)
    p = secret("TEST_PASSWORD")
    r = c.post("/users", json={"email": EMAIL, "password": p, "nickname": "eos-test"})
    if not r.headers.get("Authorization"): r = c.post("/auth/login", json={"email": EMAIL, "password": p})
    c.headers["Authorization"] = r.headers["Authorization"]
    return c


def see(name, r):
    d = r.json(); print(name, r.status_code, d.get("code"), str(d.get("message"))[:200]); return d.get("data")




PROVIDER = "OpenAI-API-Compatible"
TEXT = """Pump X200 operating manual.

The maximum working pressure of the Pump X200 is 6 bar.

The warranty of the Pump X200 lasts 24 months from delivery.

Close the inlet valve of the Pump X200 before cleaning the filter.
"""


def prepare():
    """What a person would do from the interface, but through the API: model providers, a dataset with one document, a chat."""
    c = session_()
    see("provider", c.put("/providers", json={"provider_name": PROVIDER}))
    for name, base, key, models in (("fake", "http://eosrf-fake-model:8000/v1", "x", [("fake-embed", "embedding"), ("fake-chat", "chat")]),
                                        ("eos", "http://eos-plugin:8780/v1", secret("PLUGIN_KEY"), [("fake-chat", "chat"), ("fake-chat@off", "chat"), ("fake-chat@deep", "chat")])):
        see("instance " + name, c.post(f"/providers/{PROVIDER}/instances", json={"instance_name": name, "api_key": key, "base_url": base,
             "model_info": [{"model_name": m, "model_type": [t], "max_tokens": 8192} for m, t in models]}))
    emb, llm = f"fake-embed@fake@{PROVIDER}", f"fake-chat@eos@{PROVIDER}"
    for t, m, i in (("embedding", "fake-embed", "fake"), ("chat", "fake-chat", "eos")):
        see("default " + t, c.patch("/models/default", json={"model_provider": PROVIDER, "model_instance": i, "model_name": m, "model_type": t}))
    for x in c.get("/datasets").json()["data"]: see("removing the previous dataset", c.request("DELETE", "/datasets", json={"ids": [x["id"]]}))
    ds = see("dataset", c.post("/datasets", json={"name": "pumps", "embedding_model": emb, "parse_type": 1, "parser_id": "naive"}))["id"]
    d = see("document", c.post(f"/datasets/{ds}/documents", files={"file": ("pump_x200.txt", TEXT.encode(), "text/plain")}))[0]["id"]
    see("parse", c.post(f"/datasets/{ds}/documents/parse", json={"document_ids": [d]}))
    for _ in range(40):
        x = c.get(f"/datasets/{ds}/documents", params={"page": 1, "page_size": 10}).json()["data"]["docs"][0]
        if x["ingestion_status"] in ("COMPLETED", "FAILED"): break
        time.sleep(3)
    print("document", x["ingestion_status"])
    chat = see("chat", c.post("/chats", json={"name": "pumps with EOS", "dataset_ids": [ds], "llm_id": llm}))
    save(dataset=ds, document=d, chat=chat["id"] if chat else "", llm=llm)


if __name__ == "__main__":
    if sys.argv[1:] == ["prepare"]: prepare()
    else:
        c = session_()
        t = see("token", c.post("/system/tokens", json={}, params={"name": "eos"}))
        save(api_key=t["token"])
        f = os.environ["EOS_ENV"]                                        # the eos.env file of the plugin
        s = re.sub(r"(?m)^RAGFLOW_KEY=.*$", "RAGFLOW_KEY=" + t["token"], open(f).read()); open(f, "w").write(s)
        print("key written in eos.env")
