"""A real RAGFlow with ALLOW_ANY_HOST=true: it registers the MCP server of the plugin and calls /tools/eos_status from an Invoke node. It does not print keys."""
import json
from live_ragflow import secret, session_

c = session_(); B = "Bearer " + secret("PLUGIN_KEY")
for x in (c.get("/mcp/servers").json()["data"] or {}).get("mcp_servers", []):
    if x["name"] == "eos": c.delete(f"/mcp/servers/{x['id']}")
r = c.post("/mcp/servers", json={"name": "eos", "url": "http://eos-plugin:8780/mcp", "server_type": "streamable-http", "headers": {"Authorization": B}}).json()
d = r.get("data") or {}
print("MCP", r["code"], r.get("message", "")[:200])
if r["code"] == 0:
    t = c.get(f"/mcp/servers/{d.get('id') or d.get('server_id')}").json()["data"]
    print("MCP tools:", sorted(((t.get("variables") or {}).get("tools") or {}).keys()))

p = {"url": "http://eos-plugin:8780/tools/eos_status", "method": "POST", "headers": json.dumps({"Authorization": B, "Content-Type": "application/json"}), "body": "{}", "timeout": 60, "datatype": "json", "variables": []}
nodes = [("begin", "Begin", {"mode": "conversational", "inputs": {}, "prologue": ""}), ("Invoke:Eos", "Invoke", p), ("Message:Out", "Message", {"content": ["{Invoke:Eos@result}"]})]
comp = {k: {"obj": {"component_name": n, "params": x}, "upstream": [nodes[i - 1][0]] if i else [], "downstream": [nodes[i + 1][0]] if i < 2 else []} for i, (k, n, x) in enumerate(nodes)}
dsl = {"components": comp, "graph": {"nodes": [], "edges": []}, "globals": {"sys.query": "", "sys.user_id": "", "sys.conversation_turns": 0, "sys.files": [], "sys.history": []}, "history": [], "path": [], "retrieval": [], "variables": {}}
for a in c.get("/agents").json()["data"]["canvas"]:
    if a["title"] == "EOS test invoke": c.delete(f"/agents/{a['id']}")
r = c.post("/agents", json={"title": "EOS test invoke", "dsl": dsl, "canvas_category": "agent_canvas"}).json(); assert r["code"] == 0, r["message"]
r = c.post("/agents/chat/completions", json={"agent_id": r["data"]["id"], "query": "status", "stream": False}, timeout=120).json()
print("Invoke:", json.dumps(r.get("data", r))[:500].replace(B, "***"))
