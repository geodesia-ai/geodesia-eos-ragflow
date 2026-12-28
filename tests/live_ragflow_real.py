"""Real RAGFlow + real EOS + real model. Questions with: EOS, Think deeper, Online check, EOS off. Usage: live_ragflow_real.py OUTCOME.json"""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from live_ragflow import PROVIDER, secret, session_, state, see
c, s = session_(), state(); M = ["qwen3-4b", "qwen3-4b@deep", "qwen3-4b@off"]
see("instance", c.post(f"/providers/{PROVIDER}/instances", json={"instance_name": "eosvero", "api_key": secret("PLUGIN_KEY"), "base_url": "http://eos-plugin:8780/v1", "model_info": [{"model_name": m, "model_type": ["chat"], "max_tokens": 8192} for m in M]}))
ch = next((x["id"] for x in c.get("/chats").json()["data"]["chats"] if x["name"] == "pumps real"), None) or see("chat", c.post("/chats", json={"name": "pumps real", "dataset_ids": [s["dataset"]], "llm_id": f"qwen3-4b@eosvero@{PROVIDER}"}))["id"]
Q = "What is the maximum working pressure of the Pump X200, and how long does its warranty last?"; out = []
for name, q in (("eos", Q + " ●"), ("deeper", Q + " ◉"), ("online", Q + " ◍"), ("off", Q + " ○")):
    t = time.time(); r = c.post(f"/openai/{ch}/chat/completions", json={"model": "model", "messages": [{"role": "user", "content": q}], "stream": False}, timeout=100).json()
    x = (r.get("choices") or [{}])[0].get("message", {}).get("content") or json.dumps(r)[:500]; out.append({"mode": name, "s": round(time.time() - t, 1), "text": x}); print("=====", name, out[-1]["s"], "s\n", x[:1800])
json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
