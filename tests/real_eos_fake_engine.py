"""A real EOS (routes, graph, memory) with a fake engine, without a GPU, on an HTTP port. Usage: real_eos_fake_engine.py <port> <memory-folder> [host]. Key: k"""
import os, sys
sys.dont_write_bytecode = True
S = os.environ["EOS_SOURCE"]; sys.path[:0] = [S, S + "/prove"]      # the folder with the code of the EOS service
import finto_grafo, uvicorn

if __name__ == "__main__":
    import re, rag_verify as RV              # the fake engine counts words: of the reading together with the question ("This statement is about «...»: sentence") it looks only at the sentence
    true_case = RV.FakeEngine.read_p; RV.FakeEngine.read_p = lambda self, items: true_case(self, [(x[0], re.sub(r"^This statement is about «.*?»: ", "", x[1], flags=re.S), *x[2:]) for x in items])
    a, _ = finto_grafo.app(sys.argv[2])
    if os.environ.get("FAKE_WEB"):              # the real route of /v2/online/check with a fake web: no search really goes out
        os.environ["EOS_ONLINE_SEARCH_URL"] = "http://rete-finta.invalid"
        from eos import online as ON
        ON.gather.__kwdefaults__.update(search=lambda q, lingua="": [{"url": "https://example.org/pump-x200", "title": "Pump X200 data sheet", "site": "example.org", "snippet": q}],
            open_page=lambda u: ("Pump X200 data sheet", []), look=lambda r: {"text": r, "outcome": "not_found", "match": None, "differs": []})
    uvicorn.run(a, host=sys.argv[3] if len(sys.argv) > 3 else "127.0.0.1", port=int(sys.argv[1]), log_level="warning")
