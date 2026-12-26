"""RAGFlow vero + EOS vero + modello vero . Domande con: EOS, Think deeper, Online check, EOS spento. Uso: prova_ragflow_vero.py ESITO.json"""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from prova_ragflow import FORNITORE, segreto, sessione, stato, vedi
c, s = sessione(), stato(); M = ["qwen3-4b", "qwen3-4b@deep", "qwen3-4b@off"]
vedi("istanza", c.post(f"/providers/{FORNITORE}/instances", json={"instance_name": "eosvero", "api_key": segreto("PLUGIN_KEY"), "base_url": "http://eos-plugin:8780/v1", "model_info": [{"model_name": m, "model_type": ["chat"], "max_tokens": 8192} for m in M]}))
ch = next((x["id"] for x in c.get("/chats").json()["data"]["chats"] if x["name"] == "pumps vero"), None) or vedi("chat", c.post("/chats", json={"name": "pumps vero", "dataset_ids": [s["dataset"]], "llm_id": f"qwen3-4b@eosvero@{FORNITORE}"}))["id"]
Q = "What is the maximum working pressure of the Pump X200, and how long does its warranty last?"; out = []
for nome, q in (("eos", Q + " ●"), ("deeper", Q + " ◉"), ("online", Q + " ◍"), ("off", Q + " ○")):
    t = time.time(); r = c.post(f"/openai/{ch}/chat/completions", json={"model": "model", "messages": [{"role": "user", "content": q}], "stream": False}, timeout=100).json()
    x = (r.get("choices") or [{}])[0].get("message", {}).get("content") or json.dumps(r)[:500]; out.append({"modo": nome, "s": round(time.time() - t, 1), "testo": x}); print("=====", nome, out[-1]["s"], "s\n", x[:1800])
json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
