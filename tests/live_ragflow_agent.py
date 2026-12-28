"""Imports examples/agent.json into a real RAGFlow (after live_ragflow.py prepare) and asks it two questions: the Agent node uses the "EOS" model."""
import json, os
from live_ragflow import session_, state

c, s = session_(), state()
dsl = json.load(open(os.path.join(os.path.dirname(__file__), "..", "examples", "agent.json")))
for k, v in (("Retrieval:EosSources", {"dataset_ids": [s["dataset"]]}), ("Agent:EosAnswer", {"llm_id": s["llm"]})):
    dsl["components"][k]["obj"]["params"].update(v)
    next(n for n in dsl["graph"]["nodes"] if n["id"] == k)["data"]["form"].update(v)
r = c.post("/agents", json={"title": "EOS test agent", "dsl": dsl, "canvas_category": "agent_canvas"}).json()
if r["code"]:          # already created in an earlier test
    x = next(a for a in c.get("/agents").json()["data"]["canvas"] if a["title"] == "EOS test agent")
    c.delete(f"/agents/{x['id']}")
    r = c.post("/agents", json={"title": "EOS test agent", "dsl": dsl, "canvas_category": "agent_canvas"}).json()
assert r["code"] == 0, r["message"]
aid = r["data"]["id"]
for q in ("What is the maximum working pressure of the Pump X200?", "What is the maximum working pressure? zebra"):
    r = c.post("/agents/chat/completions", json={"agent_id": aid, "openai-compatible": True, "stream": False, "messages": [{"role": "user", "content": q}]}, timeout=300)
    d = r.json()
    print(f"\n===== {q}\n", d["choices"][0]["message"]["content"] if "choices" in d else json.dumps(d)[:1500])
