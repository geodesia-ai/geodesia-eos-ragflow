"""The original file of a RAGFlow document reaches EOS together with the passages; one that EOS cannot read does not stop the loading. Fake RAGFlow and EOS, no network."""
import json, os, sys

import httpx

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from eos_core import registry as RG
from eos_core.client import EosClient


def world(file, name="a.pdf", reject=None, n=120):
    put = []

    def rf(r):
        p = r.url.path.split("/api/v1/")[1]; d = r.url.params.get("page") != "1"
        if p == "datasets": x = [] if d else [{"id": "b"}]
        elif p == "datasets/b/documents": x = {"docs": [] if d else [{"id": "d", "name": name, "ingestion_status": "COMPLETED", "status": "1", "chunk_count": n}]}
        elif p.endswith("/chunks"): k = int(r.url.params["page"]); s = int(r.url.params["page_size"]); x = {"chunks": [{"content": f"Fact {i}."} for i in range(n)][(k - 1) * s:k * s]}
        elif p == "datasets/b/documents/d": return httpx.Response(200, content=file) if file else httpx.Response(200, json={"code": 102, "message": "no file"})
        return httpx.Response(200, json={"code": 0, "data": x})

    def eos(r):
        if r.method == "GET": return httpx.Response(409, json={"error": {"code": "store_disabled"}})
        d = json.loads(r.content)["documents"][0]
        if "original" in d and reject: return httpx.Response(400, json={"error": reject})
        put.append(d); return httpx.Response(200, json={"registered": 1})
    w = RG.Job(EosClient("http://eos", "x", transport=httpx.MockTransport(eos), attempts=1), "a", RG.RagflowDocuments("http://rf/api/v1/", "k", httpx.MockTransport(rf))); w.round(); return w, put


def test_file_with_the_passages():
    w, put = world(b"%PDF-1.7 x"); assert w.state["phase"] == "ready" and len(put) == 1 and put[0]["original"]["kind"] == "pdf" and len(put[0]["passages"]) == 120 and put[0]["revision"]


def test_without_file_or_not_read():
    for file, name, no in ((b"", "a.pdf", None), (b"PK", "a.docx", None), (b"%PDF-1.7 x", "a.pdf", {"code": "invalid_request", "message": "pdf_too_long"}), (b"%PDF-1.7 x", "a.pdf", {"code": "unknown_field", "param": "documents[0].original"})):
        w, put = world(file, name, no); assert w.state["phase"] == "ready" and [(len(d["passages"]), "original" in d, "revision" in d) for d in put] == [(50, False, False), (50, False, False), (20, False, True)], (file, no)
