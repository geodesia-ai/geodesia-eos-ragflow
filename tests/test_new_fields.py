"""New fields of EOS: what the answer does not cover, a suggestion, an exception, a required check that did not run. Same outcomes as the other plugins."""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R]
from eos_core import service, view
from eos_core.client import Outcome
D = [{"text": "The treatment lasts 10 to 14 days.", "title": "Leaflet"}]; OK = {"text": "It lasts 10 to 14 days.", "start": 0, "end": 23, "status": "verified", "cause": None, "support": .9}
def make(sentences, action="ACCEPT", why=(), **k):
    return view.build(Outcome(True, 200, {"recommendation": {"action": action, "flagged": action != "ACCEPT", "status": "OK", "deliverable": not why, "not_deliverable": list(why)}, "sentences": sentences, **k}), "How long, and what does it cost?", D, "It lasts 10 to 14 days.")
def test_half_question():
    v = make([OK], why=["question_part_unanswered"], question_parts={"parts": [{"text": "How long?", "state": "answered"}, {"text": "what does it cost?", "state": "unanswered"}]}); t = service.deliver(v)
    assert not v["clean"] and v["unanswered"] == ["what does it cost?"] and "It lasts 10 to 14 days." in t and "only a part" in t and "what does it cost?" in t and "does not cover the whole question" in view.report(v)
def test_part_the_documents_do_not_have():
    """EOS says that a part of the question is not in the documents: the person reads it also when the answer is accepted."""
    m = "The sources do not answer this part: «what does it cost?»."
    for part in ({"text": "what does it cost?", "state": "not_in_sources", "message": m}, {"text": "what does it cost?", "state": "not_in_sources"}):
        v = make([OK], sufficiency={"status": "sufficient", "score": .1, "threshold": .5}, question_parts={"parts": [{"text": "How long?", "state": "answered"}, part]}); t = service.deliver(v)
        assert v["clean"] and v["not_in_sources"] == [m] and t.startswith(v["answer"]) and m in t and "Not in your documents" in view.report(v) and "only for a part" in view.sufficiency_line(v)
    v = make([{**OK, "status": "blocked", "cause": "contradicts_context"}], "REGENERATE", ["action_regenerate"], question_parts={"parts": [part]}); assert m in service.deliver(v)
    v = make([OK]); assert service.deliver(v) == v["answer"] and "Not in your documents" not in view.report(v)
def test_check_that_did_not_run(): v = make([OK], why=["required_check_unavailable"]); assert not v["clean"] and "could not run" in view.report(v) and service.deliver(v) != v["answer"]
def test_exception_note_and_suggestion():
    v = make([{**OK, "exception": {"message": "The source adds: not for children."}}]); assert v["clean"] and "not for children" in view.report(v)
    v = make([{**OK, "status": "blocked", "cause": "contradicts_context", "suggestion": {"message": "The document gives 14 days."}}], "REGENERATE", ["action_regenerate"]); assert "gives 14 days" in view.report(v) and "gives 14 days" in service.corrections(v)
def test_exception_note_left_out(): v = make([{**OK, "exception": {"message": "The source adds: not for children."}}], why=["exception_left_out"]); t = service.deliver(v); assert not v["clean"] and "leaves out an exception" in t and "It lasts 10 to 14 days." in t and "not for children" in t
def test_new_reasons():
    for c, k in (("condition_count_not_confirmed", "conditions"), ("absence_not_proven", "text_check"), ("unit_not_in_source", "text_check"), ("value_of_another_cell", "table_check"), ("row_of_another_value", "limit_check"), ("row_not_unique", "limit_check"), ("another_version_differs", "version_check")): assert make([{**OK, "status": "unverified", "cause": c, k: {"message": "why"}}], "REVIEW", ["x"])["sentences"][0]["other_source"] == "why"
def test_eos_of_before():                                                             # it does not say «deliverable»: never taken for a yes
    v = view.build(Outcome(True, 200, {"recommendation": {"action": "ACCEPT", "flagged": False, "status": "OK"}, "sentences": [OK]}), "q", D, "It lasts 10 to 14 days."); assert not v["clean"] and v["limited"] and service.deliver(v).startswith("⚠️ This version of EOS") and v["unanswered"] == []


def _r(r, sentences=(OK,)):
    return view.build(Outcome(True, 200, {"recommendation": {"action": "ACCEPT", "flagged": False, "status": "OK", **r}, "sentences": list(sentences)}), "q", D, "It lasts 10 to 14 days.")
def test_only_exact_values_deliver():
    assert _r({"deliverable": True, "not_deliverable": []})["clean"] and _r({"deliverable": True})["clean"]
    for r in ({"deliverable": None}, {"deliverable": "true"}, {"deliverable": 1}, {"deliverable": False}, {"deliverable": True, "not_deliverable": ["x"]}, {"deliverable": True, "not_deliverable": None}, {"not_deliverable": []}): assert not _r(r)["clean"], r
def test_old_eos_is_limited():
    v = _r({}); assert not v["clean"] and v["limited"] and "update EOS" in view.report(v)
    assert not _r({}, [OK, {**OK, "status": "unverified"}])["clean"] and not _r({}, [])["clean"] and not _r({"deliverable": True})["limited"]
def test_new_reasons():
    v = _r({"deliverable": False, "not_deliverable": ["question_not_fully_checked", "table_check_unavailable"]}); t = view.report(v); assert not v["clean"] and "more things than EOS could check" in t and "tables of your documents could not be read" in t
