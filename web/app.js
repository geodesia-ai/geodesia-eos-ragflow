"use strict";
(function () {
  // Safety rule: every text goes in as a text node. innerHTML and the like are never used here.
  var BASE = location.pathname.split("/ui/")[0], PAGE = (location.pathname.split("/ui/")[1] || "").split("/")[0] || "chat";
  var LS = { get: function (k) { try { return sessionStorage.getItem(k) || localStorage.getItem(k); } catch (e) { return null; } }, set: function (k, v, short) { try { (short ? sessionStorage : localStorage).setItem(k, v); } catch (e) { } }, del: function (k) { try { sessionStorage.removeItem(k); localStorage.removeItem(k); } catch (e) { } } };
  var D = {
    graph: "Knowledge",
    as_without: "Same model, same documents. EOS read it only afterwards.", suff_s: "Are the sources enough?", missing_r: "risk that something is missing",
    chat: "Chat", lab: "Lab", memory: "Memory", dashboard: "Dashboard", nav: "Sections", building_t: "Building the graph", f_waiting: "Waiting", f_reading: "Reading the list of documents", f_building: "Building", f_ready: "Up to date", f_error: "Needs attention", f_not_configured: "Not configured", building_s: "It builds itself and updates every minute when you add, change or remove a document in RAGFlow.", passages: "passages", names_t: "names", two: "Checked twice", two_sources: "Sources found", two_graph: "Graph", g_ok: "confirmed", g_no: "not confirmed", g_says: "The graph says", g_missing: "the graph holds no fact about this", graph_reason: "Not confirmed by the graph", panel: "Answer panel", theme: "Theme",
    ACCEPT: "The answer is supported by the sources.", CTX: "The sources are enough to answer.", FLAG: "Use it with caution: EOS accepts it, with a flag.", RETRIEVE: "Information is missing: another search is needed.", REGENERATE: "The answer needs rewriting: part of it does not hold.", VERIFY: "Verify it before using it.", REVIEW: "A person needs to check this.", ABSTAIN: "With these sources it is better not to answer.", NOT_VERIFIED: "Not verified: EOS gave no judgement.",
    verified: "supported", blocked: "contradicted or stopped", unverified: "not verified", question: "Question", answer: "Answer", sources: "Sources", source: "Source", tap: "Choose a sentence to see the source passage.", no_step: "EOS did not point to a passage for this sentence.", open_doc: "Documents used",
    parts: "The answer does not cover the whole question", gaps: "Not in your documents", enough_part: "Only for a part of the question", lacks: "What is missing", search: "Searches suggested by EOS", safe: "Safe answer", safe_s: "It contains only the verified sentences.", comparison: "Original answer and safe version", original: "Original", prompt: "Corrected prompt", conflicts: "Conflicting sources", discarded: "Documents excluded by date",
    scores: "EOS scores", judgement: "check", score: "score", threshold: "threshold", calibration: "calibration", not_calibrated: "not calibrated", calibrated: "calibrated", state: "status", warnings: "Warnings", technical: "Technical details", reason: "Reason", duration: "Time", receipt_id: "Receipt", evaluation_id: "Evaluation",
    support: "support", contradiction: "contradiction", cause: "cause", version: "version", valid: "in force", published: "published", since: "from", until: "to", waiting: "EOS is reading the sources", writes: "Searching and writing the answer",
    forbidden: "This link is not valid or has expired.", forbidden_s: "Ask for the check again in the chat to get a new link.",
    mode: "How to answer", m_with: "With EOS", m_without: "Without EOS", m_compare: "Side by side", off: "EOS is off: nobody checked this answer.", sentence_by_sentence: "Sentence-by-sentence check", ask: "Ask something about your documents", submit: "Send", fresh: "New conversation", opens_t: "Every sentence checked against your documents", opens_s: "Ask a question. EOS reads the sources, stops what they do not say, and shows you the exact passage.", ex_sentence: "The highest fine is EUR 100 million", ex_ok: "or 4% of total worldwide annual turnover.", ex_note: "Example: the first figure is invented, the second is in the text.", ex_source: "GDPR, Article 83(5)", p_search: "Search the documents", p_write: "Write the answer", p_check: "EOS checks every sentence", eos_did: "What EOS did", passed_plural: "wrong sentences would have reached the reader", passed_singular: "wrong sentence would have reached the reader", none_stopped: "No sentence stopped", says: "The source says", halted: "Stopped", other_doc: "Wrong document", other_case: "True, but for another case", unstable: "The judgement is not stable", enough_yes: "Enough", enough_no: "Not enough", times_over: "times", sentences: "sentences", draft: "Draft, not checked yet", without: "EOS did not check this answer.", see: "Open the full panel",
    lab_s: "Paste a question, documents and an answer: EOS says what holds.", examples: "Ready examples", title: "Title", text: "Text", from_g: "In force from", to_g: "In force to", add: "Add a document", remove: "Remove", evaluate: "Evaluate", asof: "Evaluate as of", word_t: "Change one word", word_s: "Replace a word of the answer and compare the outcome.", word: "Word to change", with_eos: "New word", try_it: "Compare", before: "Before", after: "After", not_there: "This word is not in the answer.", empty_lab: "A question and at least one document are needed.",
    mem_s: "What EOS remembers about the sources seen by this application.", app: "Application", load: "Show", proposals: "Proposals to review", history: "Version history", nothing: "Nothing to show.", superseded: "the newer one is", unknown: "order unknown", approve: "Approve", reject: "Reject", name: "Your name", why: "Reason for the decision", risk: "risk", operation: "operation", done: "Decision recorded.", order: "Version order", weak: "weak order, to be checked", events: "changes", superseded_sources: "Superseded sources",
    dash_s: "Counts of the checks made through this plugin.", accepted: "accepted", stopped: "stopped", review_count: "to review", not_checked: "not verified", total: "checks", median: "median time", p95: "95 in 100 within", nosources: "Questions without enough sources", latest: "Latest checks", when: "when", outcome: "outcome", fault: "Something did not work.", limit: "Too many requests: try again shortly."
  };
  function t(k) { return D[k] || k; }
  function el(tag, attr) {
    var n = document.createElement(tag), i, k, v;
    for (k in attr || {}) { v = attr[k]; if (v === null || v === undefined || v === false) continue; if (k === "on") Object.keys(v).forEach(function (e) { n.addEventListener(e, v[e]); }); else if (k === "c") n.className = v; else if (k === "value") n.value = v; else n.setAttribute(k, v === true ? "" : String(v)); }
    for (i = 2; i < arguments.length; i++) put(n, arguments[i]);
    return n;
  }
  function put(n, x) { if (x === null || x === undefined || x === false) return; if (Array.isArray(x)) x.forEach(function (y) { put(n, y); }); else n.appendChild(x instanceof Node ? x : document.createTextNode(String(x))); }
  function empty(n) { while (n.firstChild) n.removeChild(n.firstChild); return n; }
  function field(name, control) { var id = "c" + Math.random().toString(36).slice(2); control.id = id; return el("div", null, el("label", { "for": id }, name), control); }
  var M = document.getElementById("page"), IC = {
    brand: "M12 3 21 19H3ZM12 3v9.5M12 12.5 3 19M12 12.5 21 19", chat: "M4 5h16v11H10l-4 4v-4H4Z", graph: "M6 7.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5ZM18 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5ZM8 21.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5ZM8.3 5.9l7.3 3.2M6.3 7.5l1.4 9M16.3 11.9l-6.5 5.3", lab: "M9 3h6M10 3v6l-5.5 9.5A1.7 1.7 0 0 0 6 21h12a1.7 1.7 0 0 0 1.5-2.5L14 9V3M7.5 15h9", memory: "M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3ZM4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3", dashboard: "M4 20V11M10 20V4M16 20v-6M21 20H3",
    theme: "M12 3a9 9 0 1 0 0 18ZM12 3a9 9 0 0 1 0 18", ok: "M5 12.5l4.5 4.5L19 7.5", no: "M7 7l10 10M17 7 7 17", boh: "M12 6v7.5M12 17.5v.1", va: "M5 12h14M13 6l6 6-6 6", search: "M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13ZM15.5 15.5 20 20", more: "M12 5v14M5 12h14" };
  function icon(n, c) { var N = window.EOS_NS, s = document.createElementNS(N, "svg"), p = document.createElementNS(N, "path"); s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("class", "ic" + (c ? " " + c : "")); s.setAttribute("aria-hidden", "true"); p.setAttribute("d", IC[n]); s.appendChild(p); return s; }
  function title(a, b) { document.title = a + " · Geodesia EOS"; return el("div", { c: "head" }, el("h1", null, a), b && el("p", null, b)); }
  function fault(e) { return el("div", { c: "sheet error", role: "alert" }, el("strong", null, e && e.state === 429 ? t("limit") : t("fault")), e && e.message ? el("p", { c: "faint small" }, e.message) : null); }
  function digit(x) { return typeof x === "number" ? x.toFixed(3) : "–"; }

  function call(action, body) {
    return fetch(BASE + "/api/" + action, { method: "POST", credentials: "omit", cache: "no-store", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) }).then(function (r) {
      if (r.ok) return r;
      return r.json().catch(function () { return {}; }).then(function (j) { var e = new Error(j.message || ""); e.state = r.status; throw e; });
    });
  }
  function json(a, b) { return call(a, b).then(function (r) { return r.json(); }); }

  function dark() { var x = document.documentElement.getAttribute("data-theme"); return x ? x === "dark" : window.matchMedia("(prefers-color-scheme:dark)").matches; }
  function header() {
    var h = empty(document.getElementById("header")); document.documentElement.lang = "en";
    function entry(ic, k, does, other) { return el("button", Object.assign({ c: "entry", type: "button", "aria-label": t(k), on: { click: does } }, other || {}), icon(ic), el("span", null, t(k))); }
    h.appendChild(el("div", { c: "brand" }, icon("brand"), "Geodesia EOS"));
    h.appendChild(el("nav", { "aria-label": t("nav") }, ["chat", "graph", "lab", "memory", "dashboard"].map(function (p) { return el("a", { href: BASE + "/ui/" + p, "aria-current": p === PAGE ? "page" : null }, icon(p), el("span", null, t(p))); })));
    h.appendChild(el("div", { c: "foot" }, entry("theme", "theme", function () { theme(dark() ? "light" : "dark"); })));
  }
  function theme(x) { document.documentElement.setAttribute("data-theme", x); LS.set("eos_theme", x); }
  if (LS.get("eos_theme")) theme(LS.get("eos_theme"));


  // ---------------------------------------------------------------- view of an evaluation
  var CL = { ACCEPT: "ok", REGENERATE: "no", ABSTAIN: "no" };
  function plain_sentences(v) { return v.action === "ACCEPT" ? (v.clean ? (v.answer ? t("ACCEPT") : t("CTX")) : t("FLAG")) : t(v.action); }
  function css_class(v) { return v.action === "ACCEPT" && !v.clean ? "boh" : CL[v.action] || "boh"; }
  function sentence_counter(v) { return v.sentences.length ? [el("div", { c: "meter", "aria-hidden": "true" }, v.sentences.map(function (f) { return el("i", { c: f.state }); })), el("div", { c: "counter" }, ["verified", "blocked", "unverified"].map(function (s) { return v.counts[s] ? el("span", null, v.counts[s] + " " + t(s)) : null; }), v.graph && v.graph.checked ? el("span", null, t("two_graph") + " " + v.graph.confirmed_count + "/" + v.graph.checked) : null, v.ms ? el("span", null, (v.ms / 1000).toFixed(1) + " s") : null)] : null; }
  function decision(v, h) { var c = css_class(v); return el("section", { c: "sheet decision " + c, "data-action": v.action }, el("span", { c: "badge", "aria-hidden": "true" }, icon(c)), el(h || "h1", null, plain_sentences(v)), v.question && el("p", null, v.question), v.message && el("p", null, v.message), sentence_counter(v)); }
  // The sentences stopped or attributed to the wrong document, each with what the source says.
  function wrong_list(v) { return v.sentences.filter(function (f) { return f.state === "blocked" || f.other_source; }); }
  function errors(v) {
    var S = wrong_list(v); if (!S.length) return null;
    return el("ul", { c: "errors" }, S.map(function (f) {
      var a = f.other_source && f.state !== "blocked", c = (f.citations || []).filter(function (x) { return x.text; })[0], d = c && v.documents[c.document];
      return el("li", { c: a ? "another" : null }, el("strong", null, t(a ? reason(f) : "halted")), el("p", null, f.text.trim()), a ? el("div", { c: "try_it" }, el("strong", null, f.other_source), f.graph && f.graph.facts[0] ? el("p", null, t("g_says") + ": «" + f.graph.facts[0].text.slice(0, 420) + "»") : null) : c ? el("div", { c: "try_it" }, el("strong", null, t("says") + (d && d.title ? " · " + d.title : "")), el("p", null, "«" + c.text.slice(0, 420) + (c.text.length > 420 ? "…" : "") + "»")) : null);
    }));
  }
  // The two checks of a sentence: G1V on the sources found, then G1V on the facts of the graph.
  function double(f) {
    var g = f.graph; if (!g) return null; function r(ok, k, x) { return el("li", { c: ok ? "ok" : "no" }, icon(ok ? "ok" : "no"), el("strong", null, t(k)), el("span", null, t(ok ? "g_ok" : "g_no") + (typeof x === "number" ? " · " + x.toFixed(2) : ""))); }
    return el("div", { c: "double" }, el("ul", null, r(true, "two_sources", f.support), r(g.outcome === "confirmed", "two_graph", g.support)), g.facts.length ? el("p", { c: "small" }, el("strong", null, t("g_says") + ": "), "«" + g.facts[0].text.slice(0, 300) + "»", el("span", { c: "faint" }, " " + g.facts[0].title)) : el("p", { c: "small faint" }, t("g_missing")));
  }
  function reason(f) { return f.cause === "question_scope_not_confirmed" ? "other_case" : f.cause === "source_order_not_confirmed" ? "unstable" : f.graph && !(f.graph.named || []).length ? "graph_reason" : "other_doc"; }
  function sentence_place(f) { return f.other_source && f.state !== "blocked" ? "another" : f.state; }
  function doc_details(d) {
    var r = []; function a(k, x) { if (x) r.push(el("dt", null, k), el("dd", null, x)); }
    a(t("source"), d.source !== d.title ? d.source : ""); a(t("version"), d.version); a(t("valid"), [d.valid_from && t("since") + " " + d.valid_from, d.valid_to && t("until") + " " + d.valid_to].filter(Boolean).join(" ")); a(t("published"), d.published);
    return r.length ? el("dl", { c: "payload" }, r) : null;
  }
  function step(d, c) {
    // the positions of EOS count Unicode characters: Array.from avoids shifts with emoji and the like
    var u = Array.from(d.text), box = el("div", { c: "step", tabindex: 0 }), m = null;
    if (c && c.start !== null) { m = el("mark", null, u.slice(c.start, c.a).join("")); put(box, [u.slice(0, c.start).join(""), m, u.slice(c.a).join("")]); } else put(box, d.text);
    if (m) requestAnimationFrame(function () { box.scrollTop = Math.max(0, m.offsetTop - box.offsetTop - 60); });
    return box;
  }
  function view(v, brief) {
    var source = el("aside", { c: "sheet source", "aria-live": "polite" }), buttons = [], body = el("div", { c: "reading" }), u = Array.from(v.answer), here = 0;
    function show(f, b) {
      buttons.forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); }); empty(source);
      put(source, [el("h2", null, el("span", { c: "state " + f.state }, { verified: "✓ ", blocked: "✕ ", unverified: "? " }[f.state] + t(f.state))), el("p", { c: "small faint" }, [f.cause && t("cause") + ": " + f.cause, f.support !== null && t("support") + " " + digit(f.support), f.contradiction !== null && t("contradiction") + " " + digit(f.contradiction)].filter(Boolean).join(" · ")),
        double(f), [f.other_source, f.exception, f.suggestion].filter(Boolean).map(function (x) { return el("p", null, x); }), f.words && f.words.length ? el("p", null, f.words.map(function (w) { return [el("mark", null, w), " "]; })) : null]);
      if (!f.citations.length) put(source, el("p", null, t("no_step")));
      f.citations.slice(0, 4).forEach(function (c) { var d = v.documents[c.document]; put(source, el("section", null, el("strong", null, d.title || t("source") + " " + (c.document + 1)), doc_details(d), step(d, c))); });
      if (b && window.matchMedia("(max-width:860px)").matches) source.scrollIntoView({ block: "nearest" });
    }
    v.sentences.forEach(function (f) {
      if (f.start !== null && f.start >= here) { put(body, u.slice(here, f.start).join("")); here = f.a; }
      var b = el("button", { c: "sentence " + sentence_place(f), type: "button", "aria-pressed": "false", "data-state": f.state, title: t(f.state), on: { click: function () { show(f, b); } } }, f.text); buttons.push(b); put(body, b); if (f.start === null) put(body, " ");
    });
    put(body, u.slice(here).join(""));
    var before = v.sentences.findIndex(function (f) { return f.state === "blocked"; }); if (before < 0) before = v.sentences.findIndex(function (f) { return f.citations.length; });
    if (before >= 0) show(v.sentences[before], buttons[before]); else put(source, [el("h2", null, t("sources")), el("p", { c: "faint" }, v.sentences.length ? t("tap") : ""), v.documents.map(function (d, i) { return el("details", null, el("summary", null, d.title || t("source") + " " + (i + 1)), doc_details(d), step(d, null)); })]);
    var chunks = [];
    if (v.answer) chunks.push(el("div", { c: "two" }, el("section", { c: "sheet" }, el("h2", null, t("answer")), body, v.sentences.length ? el("div", { c: "legenda" }, ["verified", "blocked", "unverified"].map(function (s) { return el("span", null, el("span", { c: "state " + s }, { verified: "✓", blocked: "✕", unverified: "?" }[s] + " " + v.counts[s]), " " + t(s)); })) : null), source)); else chunks.push(source);
    function listed(k, x) { return x && x.length ? el("section", { c: "sheet" }, el("h2", null, t(k)), el("ul", { c: "plan" }, x.map(function (y) { return el("li", null, y); }))) : null; }
    var sf = !brief && sufficiency(v); if (sf) { sf.className += " sheet"; chunks.push(sf); }
    if (v.online_result && !brief) chunks.push(online_result(v.online_result));
    if ((v.unanswered || []).length) chunks.push(listed("parts", v.unanswered));
    if ((v.not_in_sources || []).length) chunks.push(listed("gaps", v.not_in_sources));
    if (v.missing.length || v.searches.length) chunks.push(el("div", { c: "two" }, listed("lacks", v.missing), listed("search", v.searches)));
    if (v.conflicts.length) chunks.push(el("section", { c: "sheet" }, el("h2", null, t("conflicts")), v.conflicts.map(function (c) { return el("div", { c: "two" }, [c.a, c.b].map(function (x) { return x && el("div", null, el("strong", null, v.documents[x.document].title || t("source") + " " + (x.document + 1)), doc_details(v.documents[x.document]), el("p", { c: "reading" }, "«" + x.text + "»")); })); })));
    if (v.excluded_dates.length) chunks.push(listed("discarded", v.excluded_dates.map(function (x) { var d = v.documents[x.document]; return ((d && d.title) || t("source") + " " + (Number(x.document) + 1)) + (d && d.version ? " (" + d.version + ")" : "") + ": " + x.reason; })));
    if (v.safe_answer) chunks.push(el("section", { c: "sheet" }, el("h2", null, t("comparison")), el("p", { c: "faint small" }, t("safe_s")), el("div", { c: "two" }, el("div", null, el("strong", null, t("original")), el("p", { c: "reading" }, v.answer)), el("div", { "data-safe": true }, el("strong", null, t("safe")), el("p", { c: "reading" }, v.safe_answer)))));
    if (brief) return el("div", null, chunks);
    if (v.corrected_prompt) chunks.push(el("details", { c: "sheet" }, el("summary", null, t("prompt")), el("div", { c: "step" }, v.corrected_prompt)));
    var val = v.scores.filter(function (p) { return p.available; });
    if (val.length) chunks.push(el("details", { c: "sheet", open: true }, el("summary", null, t("scores")), el("div", { c: "scroll" }, el("table", null, el("tr", null, [t("judgement"), t("score"), t("threshold"), t("calibration")].map(function (x) { return el("th", null, x); })), val.map(function (p) { return el("tr", null, el("td", null, p.name, p.direction && el("span", { c: "faint small" }, " (" + p.direction + ")")), el("td", { c: "n" }, digit(p.value)), el("td", { c: "n" }, digit(p.threshold)), el("td", null, p.calibration === "CALIBRATED" ? t("calibrated") : t("not_calibrated"))); })))));
    chunks.push(el("details", { c: "sheet" }, el("summary", null, t("technical")), el("dl", { c: "payload" }, [[t("reason"), v.reason], [t("state"), v.risk_state], [t("duration"), v.ms + " ms"], [t("evaluation_id"), v.evaluation_id], [t("receipt_id"), v.receipt_id], [t("warnings"), v.warnings.join(", ")]].concat(Object.keys(v.versions).map(function (k) { return [k, v.versions[k]]; })).map(function (r) { return r[1] ? [el("dt", null, r[0]), el("dd", null, r[1])] : null; }))));
    return el("div", null, chunks);
  }

  // ---------------------------------------------------------------- pages
  function p_panel() {
    var h = location.hash.slice(1), k = h.indexOf("."); empty(M).appendChild(el("p", { c: "waiting" }, t("panel"))); document.title = t("panel") + " · Geodesia EOS";
    json("panel", { id: k < 0 ? h : h.slice(0, k) }).then(function (v) { empty(M); put(M, [decision(v), view(v)]); }, function (e) { empty(M).appendChild(e.state === 400 || e.state === 404 ? el("div", { c: "sheet error", role: "alert" }, el("h1", null, t("forbidden")), el("p", null, t("forbidden_s"))) : fault(e)); });
  }

  var conversations = { yes: "", no: "" }, mode = LS.get("eos_mode") || "with_eos";
  function p_chat() {
    var choice = el("fieldset", { c: "modes" }, el("legend", null, t("mode")), ["with_eos", "without", "comparison"].map(function (m) { var i = el("input", { type: "radio", name: "mode", value: m, on: { change: function () { mode = m; LS.set("eos_mode", m); } } }); i.checked = m === mode; return el("label", null, i, t("m_" + m)); }));
    var opens = el("section", { c: "opens" }, el("div", null, el("h1", null, t("opens_t")), el("p", null, t("opens_s"))), el("figure", { c: "show" }, el("div", { c: "reading" }, el("span", { c: "sentence blocked" }, t("ex_sentence")), " ", el("span", { c: "sentence verified" }, t("ex_ok"))), el("div", { c: "paper" }, el("strong", null, t("ex_source")), el("p", { c: "reading" }, "«administrative fines up to ", el("mark", null, "20 000 000 EUR"), ", or in the case of an undertaking, up to 4 % of the total worldwide annual turnover»")), el("figcaption", null, t("ex_note"))));
    var history = el("div"), ideas = el("div", { c: "ideas" }), area = el("textarea", { rows: 1, "aria-label": t("ask"), placeholder: t("ask"), maxlength: 4000 }), b = el("button", { c: "b", "aria-label": t("submit") }, el("span", null, t("submit")), icon("va"));
    var fresh = el("button", { c: "b soft", type: "button", on: { click: function () { conversations = { yes: "", no: "" }; empty(history); open_it(true); area.focus(); } } }, icon("more"), t("fresh")), high = el("div", { c: "row_line" }, fresh);
    function open_it(x) { opens.hidden = ideas.hidden = !x; high.style.display = x ? "none" : ""; high.style.marginBottom = "1.6rem"; }
    var f = el("form", { c: "write_out", on: { submit: function (e) { e.preventDefault(); var q = area.value.trim(); if (!q || b.disabled) return; area.value = ""; b.disabled = true; open_it(false); turn(q, history, mode).then(function () { b.disabled = false; area.focus({ preventScroll: true }); }); } } }, area, el("div", { c: "row_line" }, choice, b));
    area.addEventListener("keydown", function (e) { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); f.requestSubmit(); } });
    area.addEventListener("input", function () { area.style.height = "auto"; area.style.height = area.scrollHeight + "px"; });
    empty(M); document.title = t("chat") + " · Geodesia EOS"; put(M, [high, opens, ideas, history, f]); open_it(true);
    rilancia = function (q) { area.value = q; f.requestSubmit(); };
    var asked = new URLSearchParams(location.search).get("q"); if (asked) { area.value = asked.slice(0, 4000); area.focus(); }
    json("questions", {}).then(function (r) { put(ideas, r.questions.map(function (q) { return el("button", { c: "b soft idea", type: "button", on: { click: function () { rilancia(q); } } }, el("span", null, q), icon("va")); })); }, function () { });
  }
  // eos=true: the answer goes through the checks; eos=false: same model and same sources, without any check.
  function answer(q, eos, place) {
    var text = el("div", { c: "reading" }), note = el("ul", { c: "left_over", role: "status" }), sheet = el("div", { c: "sheet" }, text, note), pann = null; place.appendChild(sheet);
    function left_over(n) { empty(note); put(note, (eos === "no" ? ["p_search", "p_write"] : ["p_search", "p_write", "p_check"]).map(function (k, i) { return el("li", { c: i < n ? "done" : i === n ? "now_at" : null }, t(k)); })); } left_over(0);
    function final(k) { var p = el("p", { c: "small state unverified" }, "? " + t(k)); note.replaceWith(p); }
    function ev(m) {
      if (m.kind === "text") { if (!text.firstChild) left_over(1); put(text, m.text); } else if (m.kind === "substitute") { text.textContent = m.text; } else if (m.kind === "waiting") left_over(2); else if (m.kind === "verify") pann = m; else if (m.kind === "end") conversations[eos] = m.conversation || conversations[eos]; else if (m.kind === "error") throw new Error(m.message);
    }
    return call("chat", { question: q, conversation: conversations[eos], eos: eos }).then(function (r) {
      var l = r.body.getReader(), dec = new TextDecoder(), rest = "";
      return (function round() { return l.read().then(function (x) { rest += dec.decode(x.value || new Uint8Array(), { stream: !x.done }); var p = rest.split("\n\n"); rest = p.pop(); p.forEach(function (b) { b.split("\n").forEach(function (r) { if (r.indexOf("data: ") === 0) ev(JSON.parse(r.slice(6))); }); }); return x.done ? null : round(); }); })();
    }).then(function () {
      if (eos === "no") return final("off");
      if (!pann) return final("without");
      return json("panel", { id: pann.id }).then(function (v) {
        note.remove();
        var full = text.textContent, k = full.indexOf("\n---\n"); if (k >= 0) { text.textContent = full.slice(0, k).trim(); sheet.appendChild(rich(full.slice(k + 5).split("**🌐 ")[0])); }
        if (v.online_result) sheet.appendChild(online_result(v.online_result));
        place.insertBefore(decision(Object.assign({}, v, { question: "" }), "h2"), sheet); put(place, [el("details", { c: "after" }, el("summary", null, t("sentence_by_sentence")), view(v, true)), el("a", { c: "b", href: BASE + "/ui/panel#" + pann.id, target: "_blank", rel: "noopener" }, t("see"), icon("va"))]); });
    }).catch(function (e) { note.remove(); place.appendChild(fault(e)); if (text.textContent) place.appendChild(el("p", { c: "state unverified" }, "? " + t("without"))); });
  }
  // The text that the plugin prepares for the RAGFlow chat, drawn again with text nodes only: a few forms are recognised, the rest stays text. Links do not open from here.
  var rilancia = null;
  function light(x) { return x.replace(/&#(\d{2,4});/g, function (_, n) { return String.fromCharCode(+n); }).replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&amp;/g, "&"); }
  function row(x) {
    var re = /\*\*([✕❓] [\s\S]*?)\*\*|\*\*([\s\S]*?)\*\*|\[!\[🔎 ([^\]]*)\]\([^)]*\)\]\([^)]*\)|\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)/g, out = [], here = 0, m;
    while ((m = re.exec(x))) { out.push(light(x.slice(here, m.index))); here = re.lastIndex; if (m[1] !== undefined) out.push(el("mark", null, light(m[1]))); else if (m[2] !== undefined) out.push(el("strong", null, light(m[2]))); else if (m[3] !== undefined) out.push(looked_for(light(m[3]))); }
    out.push(light(x.slice(here))); return out.filter(function (y) { return y !== ""; });
  }
  function looked_for(q) { return el("button", { c: "b soft idea", type: "button", on: { click: function () { if (rilancia) rilancia(q); } } }, icon("search"), el("span", null, q)); }
  function rich(x) {
    var outside = el("div", { c: "rich" }, el("h2", null, t("eos_did"))), milestone = outside, spot = outside;
    x.split(/\n{2,}/).forEach(function (b) {
      b = b.trim(); var d = b.match(/^<details><summary>([\s\S]*?)<\/summary>$/); if (!b || b === "---") return;
      if (d) { spot = el("details", null, el("summary", null, light(d[1]))); milestone.appendChild(spot); return; } if (b === "</details>") { spot = milestone; return; }
      var g = b.match(/^\*\*(\d)\. ([^*]*)\*\*$/); if (g) { spot = milestone = el("section", { c: "milestone", "data-n": g[1] }, el("h3", null, light(g[2]))); outside.appendChild(milestone); return; }
      var r = b.split("\n"), v = r.filter(function (y) { return /^- /.test(y); }), p = r.filter(function (y) { return !/^- /.test(y); });
      if (p.length) { var n = row(p.join("\n")); if (n.length) spot.appendChild(el("p", null, n)); }
      if (v.length) spot.appendChild(el("ul", { c: "plan" }, v.map(function (y) { return el("li", null, row(y.slice(2))); })));
    });
    return outside;
  }
  function marked(v) {
    var u = Array.from(v.answer), here = 0, p = el("div", { c: "reading", "data-marked": "yes" });
    v.sentences.forEach(function (f) { if (f.start === null || f.start < here) return; put(p, [u.slice(here, f.start).join(""), el("span", { c: "sentence " + sentence_place(f), title: sentence_place(f) === "another" ? t(reason(f)) : t(f.state) }, u.slice(f.start, f.a).join(""))]); here = f.a; });
    put(p, u.slice(here).join("")); return p;
  }
  // The measure of EOS is a risk: the higher it is, the more is missing. The notch is the threshold used.
  // The online check: a second look, which does not change the outcome on the documents.
  function online_result(r) {
    var T = ONLINE_TEXT, S = { confirmed: "ok", found: "ok", retracted: "no", doi_of_another_work: "no" };
    function outcome(k) { return el("span", { c: "pill " + (S[k] || "boh") }, T[k] || k); }
    function via(s, u) { return /^https?:\/\//.test(u || "") ? el("a", { href: u, target: "_blank", rel: "noopener noreferrer nofollow" }, s) : el("span", null, s); }
    return el("section", { c: "sheet in-network" }, el("h2", null, T.t), el("p", { c: "faint" }, r.state === "done" ? T.note : T[r.state] || T.error),
      r.citations.map(function (c) { var m = c.found; return el("div", { c: "entry" }, outcome(c.outcome), el("p", null, c.text), m ? el("p", { c: "faint" }, via(m.title, m.url), " · " + m.authors.join(", ") + " · " + (m.year || "?") + (m.archive ? " · " + m.archive : "")) : null, c.different.length ? el("p", null, T.different + ": " + c.different.map(function (k) { return T[k]; }).join(", ")) : null, c.other ? el("p", null, T.port + ": " + c.other) : null); }),
      r.sentences.map(function (f) { return el("div", { c: "entry" }, outcome(f.outcome), el("p", null, f.text), f.sources.map(function (s) { return el("details", null, el("summary", null, (s.supports ? "✓ " : "") + s.site + (s.title ? " — " + s.title : "")), el("p", null, s.passage), el("p", { c: "faint" }, via(s.url, s.url), s.data ? " · " + s.data : "")); })); }),
      (r.silent || []).length && r.sentences.length ? el("p", null, T.silent + r.silent.join(", ")) : null,
      r.sent.length ? el("details", null, el("summary", null, T.went_out), el("ul", { c: "plan" }, r.sent.map(function (x) { return el("li", null, x); }))) : null);
  }
  var ONLINE_TEXT = { t: "Online check", note: "A second look on the web. It never changes the check on your documents; not found does not mean false.", off: "The online check is not available in this EOS: an administrator has to switch it on.", after: "The online check runs on the rewritten answer.", error: "The online check did not finish. The check on your documents is not affected.", confirmed: "Confirmed online", not_confirmed: "Not confirmed online", no_sources: "No pages found", not_read: "Pages found, not read", search_failed: "The search did not work", search_off: "Web search is off", found: "Reference found", details_differ: "Some details differ", retracted: "Retracted article", doi_of_another_work: "The DOI leads to another work", not_found: "Reference not found", lookup_failed: "Archives not reachable", author: "authors", year: "year", different: "Different in the archive", port: "The DOI leads to", silent: "Fewer pages were read. No answer from: ", went_out: "What was sent online" };
  function sufficiency(v) {
    var x = v.sufficiency || {}, part = x.state === "sufficient" && (v.not_in_sources || []).length > 0, ok = x.state === "sufficient" && !part, no = x.state === "insufficient"; if (!x.state) return null;
    function pos(k) { return Math.max(0, Math.min(1, k)) * 100 + "%"; } function until(n, k) { n.style.left = Math.max(12, Math.min(88, k * 100)) + "%"; return n; }
    var s = null; if (x.value !== null) { var i = el("i"), b = el("b"); i.style.width = pos(x.value); s = el("div", { c: "gauge" }, i, until(el("span", { c: "at" }, t("missing_r") + " " + x.value.toFixed(2)), x.value)); if (x.threshold !== null) { b.style.left = pos(x.threshold); put(s, [b, until(el("span", { c: "limit" }, t("threshold") + " " + x.threshold.toFixed(2)), x.threshold)]); } }
    return el("section", { c: "suff " + (ok ? "ok" : no ? "no" : "boh") }, el("div", { c: "row_line" }, el("strong", null, t("suff_s")), el("span", { c: "pill " + (ok ? "ok" : no ? "no" : "boh") }, ok ? t("enough_yes") : no ? t("enough_no") : part ? t("enough_part") : x.state)), s);
  }
  function turn(q, history, mode) {
    var box = el("section", { c: "turn", "data-mode": mode }, el("p", { c: "asked" }, q)), with_eos = el("div"), without = el("div"), jobs = [];
    if (mode === "comparison") { put(box, el("div", { c: "two equal" }, el("section", { "data-eos": "no" }, el("h2", { c: "side off" }, t("m_without")), without), el("section", { "data-eos": "yes" }, el("h2", { c: "side" }, icon("brand"), t("m_with")), with_eos))); } else put(box, mode === "with_eos" ? with_eos : without);
    history.appendChild(box); box.scrollIntoView({ block: "start" });
    if (mode !== "with_eos") jobs.push(answer(q, "no", without)); if (mode !== "without") jobs.push(answer(q, "yes", with_eos));
    return Promise.all(jobs);
  }

  function p_lab() {
    var q = el("input", { maxlength: 4000 }), a = el("textarea", { maxlength: 60000 }), asof = el("input", { type: "date" }), docs = el("div"), outcome = el("div"), msg = el("p", { role: "alert", c: "state blocked" }), w1 = el("input"), w2 = el("input"), scene = el("div", { c: "scene" }), bt = [];
    function doc(d) { d = d || {}; var ti = el("input", { value: d.title || "" }), te = el("textarea"), start = el("input", { type: "date", value: d.valid_from || "" }), until = el("input", { type: "date", value: d.valid_to || "" }), ve = el("input", { value: d.version || "" }), n = el("fieldset", { c: "sheet" }, field(t("title"), ti), field(t("text"), te), el("div", { c: "griglia" }, field(t("from_g"), start), field(t("to_g"), until), field(t("version"), ve)), el("p"), el("button", { c: "b soft", type: "button", on: { click: function () { n.remove(); } } }, t("remove"))); te.value = d.text || ""; n.read_one = function () { return { title: ti.value, text: te.value, valid_from: start.value, valid_to: until.value, version: ve.value, source: d.source || "" }; }; docs.appendChild(n); }
    function read_one() { return { question: q.value.trim(), answer: a.value, as_of: asof.value, documents: Array.prototype.map.call(docs.children, function (n) { return n.read_one(); }).filter(function (d) { return d.text.trim(); }) }; }
    function blocks(x) { bt.forEach(function (b) { b.disabled = x; }); }
    function run(jobs, show) { empty(msg); var c = read_one(); if (!c.question || !c.documents.length) { put(msg, t("empty_lab")); return; } blocks(true); outcome.className = ""; empty(outcome).appendChild(el("p", { c: "waiting", role: "status" }, t("waiting"))); jobs(c).then(function (r) { empty(outcome); show(r); outcome.scrollIntoView({ block: "start" }); }, function (e) { empty(outcome).appendChild(fault(e)); }).then(function () { blocks(false); }); }
    var b1 = el("button", { c: "b", type: "button", on: { click: function () { run(function (c) { return json("lab", c); }, function (v) { put(outcome, [decision(v, "h2"), view(v)]); }); } } }, t("evaluate"));
    var b2 = el("button", { c: "b soft", type: "button", on: { click: function () { var c = read_one(); if (!w1.value || c.answer.indexOf(w1.value) < 0) { empty(msg); put(msg, t("not_there")); return; } run(function (c) { return json("lab", c).then(function (x) { return json("lab", Object.assign({}, c, { answer: c.answer.split(w1.value).join(w2.value) })).then(function (y) { return [x, y]; }); }); }, function (r) { put(outcome, r.map(function (v, i) { return el("section", null, el("h2", null, t(i ? "after" : "before")), decision(Object.assign({}, v, { question: "" }), "h2"), view(v, true)); })); if (r.length === 2) { outcome.className = "two equal"; } }); } } }, t("try_it")); bt = [b1, b2];
    empty(M); put(M, [title(t("lab"), t("lab_s")), el("section", null, el("h2", null, t("examples")), scene), el("div", { c: "sheet" }, field(t("question"), q), field(t("answer"), a), field(t("asof"), asof)), el("h2", null, t("sources")), docs, el("div", { c: "row_line" }, el("button", { c: "b soft", type: "button", on: { click: function () { doc(); } } }, t("add")), b1), msg, el("section", { c: "sheet" }, el("h2", null, t("word_t")), el("p", { c: "faint small" }, t("word_s")), el("div", { c: "griglia" }, field(t("word"), w1), field(t("with_eos"), w2)), el("p"), b2), outcome]); doc();
    json("examples", {}).then(function (r) { r.examples.forEach(function (x) { put(scene, el("button", { c: "b soft idea", type: "button", on: { click: function () { q.value = x.question; a.value = x.answer || ""; asof.value = x.as_of || ""; empty(docs); x.documents.forEach(doc); w1.value = (x.word || [])[0] || ""; w2.value = (x.word || [])[1] || ""; empty(outcome); } } }, el("span", null, x.name || x.name.it), icon("va"))); }); }, function () { });
  }

  function cit(c) { return c ? el("div", null, el("strong", null, c.source || t("source")), c.version && el("span", { c: "faint" }, " · " + t("version") + " " + c.version), el("p", { c: "reading" }, c.quote ? "«" + c.quote + "»" : "–")) : null; }
  function order(o, x) { if (!o) return null; var s = o.order === "a_newer" ? x.a : o.order === "b_newer" ? x.b : null; return el("p", { c: "small" }, t("order") + ": " + (s ? t("superseded") + " " + (s.version || s.source || (s === x.a ? "A" : "B")) : t("unknown")) + " (" + [o.order_source, o.confidence].filter(Boolean).join(", ") + ")", o.needs_review && el("span", { c: "state unverified" }, " ? " + t("weak"))); }
  function p_memory() {
    var a = el("input", { value: LS.get("eos_app") || "", placeholder: "default", pattern: "[a-z0-9._\\-]{0,64}" }), who = el("input", { value: LS.get("eos_who") || "", maxlength: 60 }), out = el("div");
    function load(e) {
      if (e) e.preventDefault(); LS.set("eos_app", a.value); empty(out).appendChild(el("p", { c: "waiting" }, t("load")));
      json("memory", { application: a.value }).then(function (r) {
        empty(out); function sez(k, block, does) { var d = block.payload || []; put(out, el("section", { c: "sheet", "data-section": k }, el("h2", null, t(k)), block.error ? el("p", { c: "state unverified" }, "? " + block.error) : d.length ? d.map(function (x) { return el("div", { c: "row" }, does(x)); }) : el("p", { c: "faint" }, t("nothing")))); }
        var newer = ((r.proposals || {}).payload || []).concat((r.conflicts || {}).payload || []).filter(function (x) { return x.version_order && /_newer$/.test(x.version_order.order); });
        sez("superseded_sources", { payload: newer, error: (r.conflicts || {}).error }, function (x) { return el("div", null, cit(x.version_order.order === "a_newer" ? x.b : x.a), order(x.version_order, x)); });
        sez("conflicts", r.conflicts, function (x) { return el("div", null, el("p", { c: "small faint" }, [x.relation, x.status].filter(Boolean).join(" · ")), el("div", { c: "two" }, cit(x.a), cit(x.b)), order(x.version_order, x)); });
        sez("proposals", r.proposals, function (x) {
          var m = el("input", { maxlength: 500 }), s = el("p", { role: "status" });
          function decide(d) { return function () { LS.set("eos_who", who.value); json("review", { id: x.id, decision: d, application: a.value, name: who.value, reason: m.value }).then(function () { load(); }, function (e) { empty(s); put(s, e.message || t("fault")); }); }; }
          return el("div", { "data-proposal": x.id }, el("p", null, el("strong", null, x.operation), " · " + t("risk") + " " + (x.risk || "–") + " · " + x.status), el("div", { c: "two" }, cit(x.a), cit(x.b)), order(x.version_order, x), field(t("why"), m), el("div", { c: "row_line" }, el("button", { c: "b", type: "button", on: { click: decide("APPROVE") } }, t("approve")), el("button", { c: "b soft", type: "button", on: { click: decide("REJECT") } }, t("reject"))), s);
        });
        sez("history", r.history, function (x) { return el("p", { c: "small" }, el("strong", null, x.kind), " · " + x.created_at + " · " + x.events + " " + t("events") + " · " + ((x.author || {}).id || ""), el("br"), el("span", { c: "faint" }, x.id)); });
      }, function (e) { empty(out).appendChild(fault(e)); });
    }
    empty(M); put(M, [title(t("memory"), t("mem_s")), el("form", { c: "sheet", on: { submit: load } }, el("div", { c: "griglia" }, field(t("app"), a), field(t("name"), who)), el("p"), el("button", { c: "b" }, t("load"))), out]); load();
  }

  // How the building of the graph is going (it starts on its own): shown above the graph until it is complete.
  function building(box, ready) {
    var before = null; (function round() {
      if (before !== null && !box.isConnected) return;
      json("building", {}).then(function (r) {
        var f = r.phase, tot = r.total || 0, does = f === "builds" || f === "reads"; empty(box); if (before !== null && before !== r.ready_count) ready(); before = r.ready_count;
        put(box, el("div", { c: "chief" }, el("span", { c: "pill " + ({ ready: "ok", error: "no" }[f] || "boh") }, t("building_t") + ": " + t("f_" + f) + (tot ? " · " + r.ready_count + "/" + tot : "")), el("span", { c: "small faint" }, r.error || r.now_at || t("building_s"))));
        if (does && tot) { var i = el("i"); i.style.width = 100 * r.ready_count / tot + "%"; box.appendChild(el("div", { c: "run_it", role: "progressbar", "aria-valuemin": 0, "aria-valuemax": tot, "aria-valuenow": r.ready_count, "aria-label": t("building_t") }, i)); }
        setTimeout(round, does ? 3000 : 30000);
      }, function () { empty(box); });
    })();
  }

  function p_dashboard() {
    empty(M); put(M, [title(t("dashboard"), t("dash_s")), el("p", { c: "waiting" }, t("load"))]);
    json("dashboard", {}).then(function (r) {
      M.lastChild.remove(); function n(k, x) { return el("div", null, el("dt", null, t(k)), el("dd", null, x)); } function sec(x) { return x === null ? "–" : (x / 1000).toFixed(1) + " s"; } function when(s) { return new Date(s * 1000).toLocaleString("en"); } function link(x) { return x.link ? el("a", { href: BASE + "/ui/panel#" + x.link }, x.question) : x.question; }
      var P = [["accepted", "ok", "accepted"], ["stopped", "no", "stopped"], ["to_review", "boh", "review_count"], ["not_verified", "nd", "not_checked"]], bar = el("div", { c: "bar", "aria-hidden": "true" }), views = {}, groups = [];
      P.forEach(function (p) { if (r[p[0]]) { var i = el("i", { c: p[1] }); i.style.flexGrow = r[p[0]]; bar.appendChild(i); } });
      r.without_sources.forEach(function (x) { if (views[x.question]) views[x.question].n++; else groups.push(views[x.question] = { x: x, n: 1 }); });
      function outcome(x) { var y = { action: x.action, clean: x.clean, answer: x.with_answer }; return el("span", { c: "pill " + css_class(y) }, plain_sentences(y).replace(/\.$/, "")); }
      put(M, [el("dl", { c: "figures" }, n("total", r.total), n("stopped", r.stopped), n("median", sec(r.ms_median)), n("p95", sec(r.ms_p95))), r.answers ? [bar, el("ul", { c: "entries" }, P.map(function (p) { return el("li", { c: p[1] }, el("i"), el("b", null, r[p[0]]), t(p[2])); }))] : null,
        el("section", { c: "sheet" }, el("h2", null, t("latest")), r.rows.length ? el("div", { c: "scroll" }, el("table", { c: "listed" }, el("tr", null, ["question", "outcome", "duration", "when"].map(function (k) { return el("th", null, t(k)); })), r.rows.map(function (x) { return el("tr", null, el("td", null, link(x)), el("td", null, outcome(x)), el("td", { c: "n" }, sec(x.ms)), el("td", { c: "n" }, when(x.t))); }))) : el("p", { c: "faint" }, t("nothing"))),
        el("section", { c: "sheet" }, el("h2", null, t("nosources")), groups.length ? el("ul", { c: "times_over" }, groups.map(function (g) { return el("li", null, el("span", null, link(g.x)), el("b", null, g.n > 1 ? g.n + " " + t("times_over") : "")); })) : el("p", { c: "faint" }, t("nothing")))]);
    }, function (e) { M.lastChild.remove(); if (e.state !== 401) M.appendChild(fault(e)); });
  }

  function p_graph() { window.EOS_GRAPH({ el: el, t: t, put: put, empty: empty, title: title, fault: fault, json: json, M: M, building: building }); }
  function start() { header(); if (PAGE === "panel") return p_panel(); ({ chat: p_chat, lab: p_lab, memory: p_memory, dashboard: p_dashboard, graph: p_graph }[PAGE] || p_chat)(); }
  window.addEventListener("hashchange", function () { if (PAGE === "panel") p_panel(); });
  start();
})();
