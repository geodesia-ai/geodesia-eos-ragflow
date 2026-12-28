"""Reads the request that RAGFlow sends to the model: the passages retrieved, the question, the commands written in the chat. No judgement here.
Formats of the passages (RAGFlow 1.1.0): chat = "ID: n / ├── Title: … / └── Content: …" (chat_pipeline.go, kbPrompt); agent = "[ID:x] text" (retrieval.go, renderChunks)."""
from __future__ import annotations
import re
from typing import List, Optional, Tuple

TAG = re.compile(r"<sources>(.*?)</sources>", re.S)
BLOCK = re.compile(r"(?:^|\n)ID: \d+\n(?=[├└]── )")
AGENT = re.compile(r"(?:^|\n)\[ID:[^\]\s]+\] ")
# where the last passage ends if the prompt has no <sources> tags: the default RAGFlow prompt and the citation rules added at the end
END = ("\n      The above is the knowledge base.", "Based on the provided document or chat history, add citations")
CITATION = re.compile(r"[ \t]*\[ID:\s*[^\]]{1,64}\]|[ \t]*##\d+\$\$")
COMMAND = re.compile(r"^\s*(without eos|with eos|think deeper|online check)\s*:\s*(?=\S)", re.I)
MODES = {"without eos": "off", "with eos": "on", "think deeper": "deep", "online check": "online"}
CODA = re.compile(r"(.*\S)\s*([●○◉◍◈])\s*", re.S)                  # the Dify marks at the end of the question (the Chat page puts them): without words, the search finds the same passages
MARKS = {"●": "on", "○": "off", "◉": "deep", "◍": "online", "◈": "both"}


def _together(a: str, b: str) -> str:
    """Two commands written before the same question: think deeper and online check add up, "off" wins."""
    return "off" if "off" in (a, b) else "both" if "both" in (a, b) or {a, b} == {"deep", "online"} else b if a in ("", "on") else a
# the message written by the plugin: status line (with the buttons), answer, then the sections. Only the answer goes back into the history, and the line tells the choice.
STATE = re.compile(r"\A\s*\*\*(With EOS|Without EOS)\*\*([^\n]*)\n*(?:\[!\[[^\n]*\n*)?")
REPORT = re.compile(r"(?:\A|\n)---\s*\n+(?=\*\*Was there enough|\*\*What EOS corrected|#### )")
INVISIBLE = re.compile(r"\s*<!--.*?-->", re.S)


def text(m: dict) -> str:
    c = m.get("content")
    if isinstance(c, list): return "\n".join(str(p.get("text") or "") for p in c if isinstance(p, dict) and p.get("type") == "text")
    return c if isinstance(c, str) else ""


def _cut(s: str) -> str:
    for f in END: s = s.split(f, 1)[0]
    return re.sub(r"(\n+------\s*)+$", "", s.rstrip()).rstrip()


def _block(b: str) -> Optional[dict]:
    head, sep, body = b.partition("└── Content:\n")
    if not sep: return None
    fields = dict(re.findall(r"^[├└]── ([^:\n]+): (.*)$", head, re.M))
    t = _cut(body)
    if not t: return None
    d: dict = {"content": t, "title": fields.pop("Title", ""), "metadata": {"doc_metadata": fields}}
    return d


def passages(system: str) -> Tuple[bool, List[dict]]:
    """(is it the request of a chat with sources?, the passages). With the <sources> tags it is "yes" even if there is no passage."""
    m = TAG.search(system); zone = m[1] if m else system
    if BLOCK.search(zone): out = [d for d in map(_block, BLOCK.split(zone)[1:]) if d]
    elif AGENT.search(zone): out = [{"content": t, "title": ""} for t in map(_cut, AGENT.split(zone)[1:]) if t]
    else: out = [{"content": zone.strip(), "title": ""}] if m and zone.strip() else []
    return bool(m or out), out


def clean_up(messages: List[dict]) -> Tuple[List[dict], str, str, str, List[str]]:
    """(messages for the model, question, mode written in the question, mode of the last answer, questions of the user).
    Commands and marks are removed; of the earlier answers only the words of the answer stay."""
    out, written, state, questions = [], "", "", []
    for m in messages:
        m = dict(m); t = text(m)
        if m.get("role") == "user":
            written = ""
            while x := COMMAND.match(t): written, t = _together(written, MODES[x[1].lower()]), t[x.end():]
            if x := CODA.fullmatch(t): written, t = MARKS[x[2]], x[1]
            questions.append(t.strip())
        elif m.get("role") == "assistant" and (x := STATE.match(t)):
            ground, network = "Think deeper" in x[2], "Online check" in x[2]
            state = "off" if x[1] in ("Without EOS", "Senza EOS") else "both" if ground and network else "deep" if ground else "online" if network else "on"
            t = INVISIBLE.sub("", REPORT.split(t[x.end():], 1)[0]).strip()
        else: out.append(m); continue
        if isinstance(m.get("content"), str): m["content"] = t
        out.append(m)
    return out, questions[-1] if questions else "", written, state, questions


# the service prompts of RAGFlow (rewriting the question, suggestions) copy the conversation, reports included
CITED = re.compile(r"\n---\s*\n+(?=\*\*Was there enough|\*\*What EOS corrected|#### ).*?(?=\nUSER: |\nASSISTANT: |\n## |\Z)", re.S)
BUTTONS = re.compile(r"\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\) ?")


def without_reports(messages: List[dict]) -> List[dict]:
    return [{**m, "content": BUTTONS.sub("", CITED.sub("", m["content"]))} if isinstance(m.get("content"), str) and "[![" in m["content"] else m for m in messages]


def without_citations(s: str) -> str: return CITATION.sub("", s).strip()


def with_citations(answer: str, v: dict, ragflow_passages: List[dict]) -> str:
    """If the answer has no citations, RAGFlow inserts some after every sentence of the message that looks like a passage, even inside the report and the links
    (citation.go, InsertCitations). One mark in the text is enough to prevent it: the real ones from the evidence of EOS, otherwise an invisible one."""
    if re.search(r"\[(?:ID:\s*)?\d+\]", answer): return answer
    place = {d["content"].strip(): i for i, d in enumerate(ragflow_passages)}
    messi = 0
    for f in v["sentences"]:
        c = next((c for c in f["citations"] if c["text"]), None)
        if f["state"] != "verified" or not c: continue
        i = place.get(v["documents"][c["document"]]["text"].strip()); t = f["text"].rstrip()
        if i is not None and t and t in answer:
            end = t[-1] if t[-1] in ".!?" else ""; answer = answer.replace(t, f"{t[:len(t) - len(end)]} [ID:{i}]{end}", 1); messi += 1
    return answer if messi else answer + " <!-- [ID:0] -->"


def without_passages(messages: List[dict], via: set) -> List[dict]:
    """Removes from the system message the passages with these numbers (the order of `passages`). The others stay as RAGFlow wrote them, with their ID: citations do not move."""
    if not via: return messages
    out = [dict(m) for m in messages]
    for m in out:
        if m.get("role") != "system" or not isinstance(m.get("content"), str): continue
        c = m["content"]; x = TAG.search(c); a, b = x.span(1) if x else (0, len(c)); z = c[a:b]; rx = BLOCK if BLOCK.search(z) else AGENT if AGENT.search(z) else None
        if rx is None: m["content"] = c[:a] + c[b:] if x and 0 in via else c; break
        I = [y.start() for y in rx.finditer(z)] + [len(z)]; n, chunks = 0, [z[:I[0]]]
        for i, j in zip(I, I[1:]):
            p = z[i:j]; real = _block(p.split("\n", 1)[1] if rx is BLOCK and not p.startswith("ID: ") else p) if rx is BLOCK else _cut(rx.sub("", p, count=1))
            if not real: chunks.append(p); continue                           # without text: `passages` does not count it
            if n in via:
                k = min((y for f in END if (y := p.find(f)) >= 0), default=-1); chunks.append(p[k:] if k >= 0 else "")            # after the last passage come the instructions of RAGFlow
            else: chunks.append(p)
            n += 1
        m["content"] = c[:a] + "".join(chunks) + c[b:]; break
    return out


def with_passages(messages: List[dict], extra: str) -> List[dict]:
    """Adds passages to the system message, inside <sources> if it is there."""
    if not extra: return messages
    out = [dict(m) for m in messages]
    for m in out:
        if m.get("role") == "system" and isinstance(m.get("content"), str):
            c = m["content"]; k = c.find("</sources>")
            m["content"] = c[:k] + "\n\n" + extra + "\n" + c[k:] if k >= 0 else c + "\n\n" + extra
            break
    return out
