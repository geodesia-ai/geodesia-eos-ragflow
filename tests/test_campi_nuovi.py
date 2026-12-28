"""New fields of EOS: what the answer does not cover, a suggestion, an exception, a required check that did not run. Same outcomes as the other plugins."""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R]
from eos_core import servizio, vista
from eos_core.client import Esito
D = [{"text": "The treatment lasts 10 to 14 days.", "title": "Leaflet"}]; OK = {"text": "It lasts 10 to 14 days.", "start": 0, "end": 23, "status": "verified", "cause": None, "support": .9}
def fai(frasi, azione="ACCEPT", perche=(), **k):
    return vista.costruisci(Esito(True, 200, {"recommendation": {"action": azione, "flagged": azione != "ACCEPT", "status": "OK", "deliverable": not perche, "not_deliverable": list(perche)}, "sentences": frasi, **k}), "How long, and what does it cost?", D, "It lasts 10 to 14 days.")
def test_meta_domanda():
    v = fai([OK], perche=["question_part_unanswered"], question_parts={"parts": [{"text": "How long?", "state": "answered"}, {"text": "what does it cost?", "state": "unanswered"}]}); t = servizio.consegna(v, "en")
    assert not v["pulita"] and v["non_risposte"] == ["what does it cost?"] and "It lasts 10 to 14 days." in t and "only a part" in t and "what does it cost?" in t and "does not cover the whole question" in vista.riepilogo(v)
def test_controllo_non_girato(): v = fai([OK], perche=["required_check_unavailable"]); assert not v["pulita"] and "could not run" in vista.riepilogo(v) and servizio.consegna(v, "en") != v["risposta"]
def test_eccezione_e_suggerimento():
    v = fai([{**OK, "exception": {"message": "The source adds: not for children."}}]); assert v["pulita"] and "not for children" in vista.riepilogo(v)
    v = fai([{**OK, "status": "blocked", "cause": "contradicts_context", "suggestion": {"message": "The document gives 14 days."}}], "REGENERATE", ["action_regenerate"]); assert "gives 14 days" in vista.riepilogo(v) and "gives 14 days" in servizio.correzioni(v, "en")
def test_eccezione_taciuta(): v = fai([{**OK, "exception": {"message": "The source adds: not for children."}}], perche=["exception_left_out"]); t = servizio.consegna(v, "en"); assert not v["pulita"] and "leaves out an exception" in t and "It lasts 10 to 14 days." in t and "not for children" in t
def test_motivi_nuovi():
    for c, k in (("condition_count_not_confirmed", "conditions"), ("absence_not_proven", "text_check"), ("unit_not_in_source", "text_check"), ("value_of_another_cell", "table_check"), ("another_version_differs", "version_check")): assert fai([{**OK, "status": "unverified", "cause": c, k: {"message": "why"}}], "REVIEW", ["x"])["frasi"][0]["altra_fonte"] == "why"
def test_eos_di_prima(): v = vista.costruisci(Esito(True, 200, {"recommendation": {"action": "ACCEPT", "flagged": False, "status": "OK"}, "sentences": [OK]}), "q", D, "It lasts 10 to 14 days."); assert v["pulita"] and v["non_risposte"] == []


def _r(r, frasi=(OK,)):
    return vista.costruisci(Esito(True, 200, {"recommendation": {"action": "ACCEPT", "flagged": False, "status": "OK", **r}, "sentences": list(frasi)}), "q", D, "It lasts 10 to 14 days.")
def test_solo_i_valori_esatti_consegnano():
    assert _r({"deliverable": True, "not_deliverable": []})["pulita"] and _r({"deliverable": True})["pulita"]
    for r in ({"deliverable": None}, {"deliverable": "true"}, {"deliverable": 1}, {"deliverable": False}, {"deliverable": True, "not_deliverable": ["x"]}, {"deliverable": True, "not_deliverable": None}, {"not_deliverable": []}): assert not _r(r)["pulita"], r
def test_eos_vecchio_limitato():
    v = _r({}); assert v["pulita"] and v["limitata"] and "Update EOS" in vista.riepilogo(v)
    assert not _r({}, [OK, {**OK, "status": "unverified"}])["pulita"] and not _r({}, [])["pulita"] and not _r({"deliverable": True})["limitata"]
def test_motivi_nuovi():
    v = _r({"deliverable": False, "not_deliverable": ["question_not_fully_checked", "table_check_unavailable"]}); t = vista.riepilogo(v); assert not v["pulita"] and "more things than EOS could check" in t and "tables of your documents could not be read" in t
