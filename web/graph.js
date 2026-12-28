"use strict";
window.EOS_NS = "http://www.w3.org/2000/svg";
// The knowledge, from left to right: subject -> topics -> claims, with the source. With a search: words -> subjects that talk about it -> claims.
window.EOS_GRAPH = function (u) {
  var el = u.el, put = u.put, empty = u.empty, NS = window.EOS_NS, S = [], subject = null, arg = null, groups = [], round = 0;
  var T = {
    title: "Knowledge", below: "What your documents say, sentence by sentence. Pick a subject, then a topic. Or search, to compare the documents with each other.", search: "Search, for example", find: "Search", via: "Back to subjects", subjects: "Subjects", topics: "Topics", says: "What it says", searched: "You searched", talks: "Who talks about it",
    also: "The same topic in other documents", others: "also in", doc: "documents", one_doc: "document", aff: "claims", di: "of", open_it: "Read it in the document", no_results: "No document says this in these words. Try fewer words.", blank: "There is no knowledge yet. It builds itself when you add documents in Dify.",
    old: "This page needs a newer version of EOS (1.7).", note: "Each line is a sentence taken from the document, not a judgement by EOS: EOS checks answers when you ask a question. Topics are picked automatically, by how much the document talks about them. Tables and fragments are not shown.", try_it: "Try:"
  };
  function capital(x) { return x.charAt(0).toUpperCase() + x.slice(1); }
  function fault(e) { empty(canvas); canvas.appendChild(e.state === 404 ? el("p", { c: "sheet" }, T.old) : u.fault(e)); }
  // the figures in bold: they are what the eyes look for. Not the references ("see sections 4.5 and 5.2", "Article 6").
  function highlight(x) {
    return x.split(/((?:sections?|paragraphs?|articles?|tables?|figures?|chapters?|annex|recitals?|points?|paragraf[oi]|articol[oi]|tabell[ae]|figur[ae]|Regulation|Directive)\s(?:\(EU\)\s)?(?:No\s)?[\d.,()/\s]*\d[\d.,()/]*(?:\s(?:and|or|to|e)\s\d[\d.]*)*|\d[\d.,/:]*(?:\s?(?:%|µ?[mk]?g|m?[lL]|[kMG]Hz|[KMG]B|m?V|[mµ]?A|°C|seconds?|minutes?|hours?|days?|weeks?|months?|years?|minutes|ore|days|weeks|months|years)(?!\w))?)/i).map(function (p, i) { return i % 2 && /^\d/.test(p) ? el("b", null, p) : p; });
  }
  function claim(a) {
    var here = el("div", { c: "passage" }), d = el("details", { on: { toggle: function () {
      if (!d.open || here.firstChild) return; here.textContent = "…";
      u.json("knowledge", { passage: a.passage }).then(function (r) { var t = r.text.split(/\s+/).join(" "), k = t.indexOf(a.text); empty(here); put(here, k < 0 ? t : [t.slice(0, k), el("mark", null, a.text), t.slice(k + a.text.length)]); }, function (e) { empty(here); here.appendChild(u.fault(e)); });
    } } }, el("summary", null, T.open_it, a.ref ? el("span", { c: "faint" }, "· " + a.ref) : null), here);
    return el("li", null, el("p", null, highlight(a.text)), d);
  }
  function group(g, i) { return el("section", { c: "group", "data-g": i }, el("h3", null, g.name, el("span", { c: "faint" }, g.claims.length < g.count ? g.claims.length + " " + T.di + " " + g.count : "")), el("ul", null, g.claims.map(claim))); }
  function button(name, n, on, does, below, payload) { return el("button", Object.assign({ c: "stone", type: "button", "aria-pressed": on ? "true" : "false", on: { click: does } }, payload || {}), el("span", null, name, below ? el("small", null, below) : null), n === null ? null : el("i", null, n)); }
  function column(t, c, x) { return el("div", { c: "col " + c }, el("h2", null, t), x); }

  var canvas = el("div", { c: "knowledge", "aria-live": "polite" }), edges = document.createElementNS(NS, "svg"); edges.setAttribute("aria-hidden", "true");
  function trace() {
    empty(edges); if (!edges.isConnected || getComputedStyle(edges).display === "none") return; var b = canvas.getBoundingClientRect(); edges.setAttribute("width", b.width); edges.setAttribute("height", b.height);
    function thread(start, a, forte) {
      if (!start || !a) return; var p = start.getBoundingClientRect(), q = a.getBoundingClientRect(), c = a.closest(".scrolls"), lim = c && c.getBoundingClientRect(); if (lim && (q.bottom < lim.top || q.top > lim.bottom)) return; var cd = start.closest(".scrolls"), ld = cd && cd.getBoundingClientRect(), y1 = p.top + p.height / 2; if (ld) y1 = Math.max(ld.top + 6, Math.min(ld.bottom - 6, y1));
      var x1 = p.right - b.left, x2 = q.left - b.left, y2 = q.top - b.top + (a.classList.contains("group") ? 20 : q.height / 2), m = (x1 + x2) / 2, n = document.createElementNS(NS, "path"); y1 -= b.top; n.setAttribute("d", "M" + x1 + "," + y1 + "C" + m + "," + y1 + " " + m + "," + y2 + " " + x2 + "," + y2); if (forte) n.setAttribute("class", "forte"); edges.appendChild(n);
    }
    var R = canvas.querySelector(".col.k1 [aria-pressed=true]"), M = canvas.querySelectorAll(".col.k2 .stone"), acc = canvas.querySelector(".col.k2 [aria-pressed=true]"), G = canvas.querySelectorAll(".group");
    M.forEach(function (x) { thread(R, x, x === acc); }); if (acc) G.forEach(function (x) { thread(acc, x, true); }); else G.forEach(function (x, i) { thread(M[i], x, true); });
  }
  function draw(one, two, three) { empty(canvas); put(canvas, [edges, one, two, three]); canvas.querySelectorAll(".scrolls").forEach(function (x) { x.addEventListener("scroll", trace); }); requestAnimationFrame(trace); }
  if (window.ResizeObserver) new ResizeObserver(trace).observe(canvas);
  function how_many(n) { return n + " " + (n === 1 ? T.one_doc : T.doc); }

  function show() {
    var c = document.querySelector(".col.k1 .scrolls"), high = c ? c.scrollTop : 0;
    draw(column(T.subjects, "k1", el("div", { c: "scrolls" }, S.map(function (s) { return button(s.name, s.claims.toLocaleString(), s.id === subject.id, function () { choose(s); }); }))),
      column(T.topics, "k2", el("div", null, subject.topics.map(function (a) { return button(capital(a.name), a.count, a === arg, function () { choose(subject, a); }, a.also.length ? T.others + " " + how_many(a.also.length) : ""); }))),
      column(T.says, "k3", groups.length ? [group(groups[0], 0), groups.length > 1 ? el("h2", { c: "gap" }, T.also) : null, groups.slice(1).map(function (g, i) { return group(g, i + 1); })] : null));
    var L = canvas.querySelector(".col.k1 .scrolls"), here = L.querySelector("[aria-pressed=true]"), spot = here ? here.offsetTop - L.offsetTop : 0; if (!here) return; L.scrollTop = spot < high || spot > high + L.clientHeight - here.offsetHeight ? spot - L.clientHeight / 3 : high;
  }
  function choose(s, a) {
    var mine = ++round; subject = s; arg = a || s.topics[0] || null; groups = []; field.value = ""; via.hidden = true; show(); if (!arg) return;
    return u.json("knowledge", { document: s.id, topic: arg.key }).then(function (r) { if (mine === round) { groups = r.groups; show(); } }, fault);
  }
  function search(q) {
    var mine = ++round; q = q.trim(); if (!q) return subject && choose(subject); field.value = q; via.hidden = false;
    return u.json("knowledge", { search: q }).then(function (r) {
      if (mine !== round) return; var G = r.groups;
      draw(column(T.searched, "k1", el("div", { c: "stone question", "aria-pressed": "true" }, q)), column(T.talks, "k2", el("div", null, G.map(function (g, i) { return button(g.name, null, false, function () { canvas.querySelector("[data-g='" + i + "']").scrollIntoView({ behavior: "smooth", block: "center" }); }); }))),
        column(T.says, "k3", G.length ? G.map(group) : el("p", { c: "sheet" }, T.no_results)));
    }, fault);
  }
  var field = el("input", { type: "search", maxlength: 200, "aria-label": T.find }), via = el("button", { c: "b soft", type: "button", hidden: true, on: { click: function () { choose(subject); } } }, T.via), ideas = el("p", { c: "ideas" }), state = el("div", { c: "building_t" });
  empty(u.M); put(u.M, [u.title(T.title, T.below), state, el("form", { c: "searched", role: "search", on: { submit: function (e) { e.preventDefault(); search(field.value); } } }, field, el("button", { c: "b" }, T.find), via), ideas, canvas, el("p", { c: "small faint note" }, T.note)]);
  function load() {
    return u.json("knowledge", {}).then(function (r) {
      var before = S.length; S = r.subjects.filter(function (s) { return s.claims; }).sort(function (a, b) { return a.name.localeCompare(b.name); }); if (!S.length) { empty(canvas); return put(canvas, el("p", { c: "sheet" }, T.blank)); }
      if (before && (field.value.trim() || S.some(function (x) { return x.id === subject.id; }))) return;       // the person reading is not interrupted: new data applies from the next click
      // the suggestions are real topics that several documents have in common
      var c = {}; S.forEach(function (s) { s.topics.forEach(function (a) { if (a.also.length > 1 && a.name.indexOf(" ") > 0) c[a.key] = [a.name, a.also.length, a.count, a.also.concat(s.id)]; }); });
      var L = Object.keys(c).map(function (k) { return c[k]; }).sort(function (a, b) { return b[1] - a[1] || b[2] - a[2] || (a[0] < b[0] ? -1 : 1); }).reduce(function (R, x) { if (R.length < 5 && !R.some(function (y) { return x[3].filter(function (d) { return y[3].indexOf(d) >= 0; }).length > 1 && (R.length < 2 || !/\d/.test(x[0]) && x[3].filter(function (d) { return y[3].indexOf(d) >= 0; }).length > 3); })) R.push(x); return R; }, []); field.placeholder = T.search + (L[0] ? " «" + L[0][0] + "»" : ""); empty(ideas); if (L.length) put(ideas, [T.try_it + " ", L.map(function (x) { return el("button", { c: "b soft", type: "button", on: { click: function () { search(x[0]); } } }, x[0]); })]);
      return choose(S.slice().sort(function (a, b) { return b.topics.filter(function (x) { return x.also.length; }).length - a.topics.filter(function (x) { return x.also.length; }).length; })[0]);
    }, fault);
  }
  u.building(state, load); return load();
};
