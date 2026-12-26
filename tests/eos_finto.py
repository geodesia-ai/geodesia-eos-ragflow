"""EOS vero (rotte, grafo, memoria) con il motore finto, senza GPU, su una porta HTTP. Uso: eos_finto.py <porta> <cartella-memoria> [host]. Chiave: k"""
import os, sys
sys.dont_write_bytecode = True
S = os.environ["EOS_SOURCE"]; sys.path[:0] = [S, S + "/prove"]      # la cartella con il codice del servizio EOS
import finto_grafo, uvicorn

if __name__ == "__main__":
    import re, rag_verify as RV              # il motore finto conta le parole: della lettura insieme alla domanda («This statement is about «...»: frase») guarda solo la frase
    vera = RV.FakeEngine.read_p; RV.FakeEngine.read_p = lambda self, items: vera(self, [(x[0], re.sub(r"^This statement is about «.*?»: ", "", x[1], flags=re.S), *x[2:]) for x in items])
    a, _ = finto_grafo.app(sys.argv[2])
    if os.environ.get("FINTO_WEB"):              # la rotta vera di /v2/online/check con il web finto: nessuna ricerca esce davvero
        os.environ["EOS_ONLINE_SEARCH_URL"] = "http://rete-finta.invalid"
        from eos import online as ON
        ON.gather.__kwdefaults__.update(search=lambda q, lingua="": [{"url": "https://example.org/pump-x200", "title": "Pump X200 data sheet", "site": "example.org", "snippet": q}],
            open_page=lambda u: ("Pump X200 data sheet", []), look=lambda r: {"text": r, "outcome": "not_found", "match": None, "differs": []})
    uvicorn.run(a, host=sys.argv[3] if len(sys.argv) > 3 else "127.0.0.1", port=int(sys.argv[1]), log_level="warning")
