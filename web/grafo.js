"use strict";
window.EOS_NS = "http://www.w3.org/2000/svg";
// La conoscenza, da sinistra a destra: soggetto -> argomenti -> affermazioni, con la fonte. Con una ricerca: parole -> soggetti che ne parlano -> affermazioni.
window.EOS_GRAFO = function (u) {
  var el = u.el, metti = u.metti, svuota = u.svuota, NS = window.EOS_NS, it = u.lingua === "it", S = [], sog = null, arg = null, gruppi = [], giro = 0;
  var T = it ? {
    titolo: "Conoscenza", sotto: "Che cosa dicono i tuoi documenti, frase per frase. Scegli un soggetto, poi un argomento. Oppure cerca, per confrontare i documenti tra loro.", cerca: "Cerca: per esempio", trova: "Cerca", via: "Torna ai soggetti", soggetti: "Soggetti", argomenti: "Argomenti", dice: "Che cosa dice", ricerca: "Hai cercato", parla: "Chi ne parla",
    anche: "Lo stesso argomento in altri documenti", altri: "anche in", doc: "documenti", un_doc: "documento", aff: "affermazioni", di: "di", apri: "Leggi nel documento", nulla: "Nessun documento lo dice con queste parole. Prova con meno parole.", vuoto: "Non c'è ancora nessuna conoscenza. Si costruisce da sola quando aggiungi documenti in Dify.",
    vecchio: "Questa pagina richiede una versione più recente di EOS (1.7).", nota: "Ogni riga è una frase presa dal documento, non un giudizio di EOS: EOS controlla le risposte quando fai una domanda. Gli argomenti sono scelti da soli, in base a quanto il documento ne parla. Tabelle e frammenti non sono mostrati.", prova: "Prova:"
  } : {
    titolo: "Knowledge", sotto: "What your documents say, sentence by sentence. Pick a subject, then a topic. Or search, to compare the documents with each other.", cerca: "Search, for example", trova: "Search", via: "Back to subjects", soggetti: "Subjects", argomenti: "Topics", dice: "What it says", ricerca: "You searched", parla: "Who talks about it",
    anche: "The same topic in other documents", altri: "also in", doc: "documents", un_doc: "document", aff: "claims", di: "of", apri: "Read it in the document", nulla: "No document says this in these words. Try fewer words.", vuoto: "There is no knowledge yet. It builds itself when you add documents in Dify.",
    vecchio: "This page needs a newer version of EOS (1.7).", nota: "Each line is a sentence taken from the document, not a judgement by EOS: EOS checks answers when you ask a question. Topics are picked automatically, by how much the document talks about them. Tables and fragments are not shown.", prova: "Try:"
  };
  function maiuscola(x) { return x.charAt(0).toUpperCase() + x.slice(1); }
  function guasto(e) { svuota(tela); tela.appendChild(e.stato === 404 ? el("p", { c: "foglio" }, T.vecchio) : u.guasto(e)); }
  // le cifre in grassetto: sono ciò che si cerca con gli occhi. Non i rimandi («see sections 4.5 and 5.2», «Article 6»).
  function risalta(x) {
    return x.split(/((?:sections?|paragraphs?|articles?|tables?|figures?|chapters?|annex|recitals?|points?|paragraf[oi]|articol[oi]|tabell[ae]|figur[ae]|Regulation|Directive)\s(?:\(EU\)\s)?(?:No\s)?[\d.,()/\s]*\d[\d.,()/]*(?:\s(?:and|or|to|e)\s\d[\d.]*)*|\d[\d.,/:]*(?:\s?(?:%|µ?[mk]?g|m?[lL]|[kMG]Hz|[KMG]B|m?V|[mµ]?A|°C|seconds?|minutes?|hours?|days?|weeks?|months?|years?|minuti|ore|giorni|settimane|mesi|anni)(?!\w))?)/i).map(function (p, i) { return i % 2 && /^\d/.test(p) ? el("b", null, p) : p; });
  }
  function affermazione(a) {
    var qui = el("div", { c: "brano" }), d = el("details", { su: { toggle: function () {
      if (!d.open || qui.firstChild) return; qui.textContent = "…";
      u.json("sapere", { brano: a.brano }).then(function (r) { var t = r.testo.split(/\s+/).join(" "), k = t.indexOf(a.testo); svuota(qui); metti(qui, k < 0 ? t : [t.slice(0, k), el("mark", null, a.testo), t.slice(k + a.testo.length)]); }, function (e) { svuota(qui); qui.appendChild(u.guasto(e)); });
    } } }, el("summary", null, T.apri, a.rif ? el("span", { c: "tenue" }, "· " + a.rif) : null), qui);
    return el("li", null, el("p", null, risalta(a.testo)), d);
  }
  function gruppo(g, i) { return el("section", { c: "gruppo", "data-g": i }, el("h3", null, g.nome, el("span", { c: "tenue" }, g.affermazioni.length < g.quante ? g.affermazioni.length + " " + T.di + " " + g.quante : "")), el("ul", null, g.affermazioni.map(affermazione))); }
  function bottone(nome, n, acceso, fa, sotto, dati) { return el("button", Object.assign({ c: "sasso", type: "button", "aria-pressed": acceso ? "true" : "false", su: { click: fa } }, dati || {}), el("span", null, nome, sotto ? el("small", null, sotto) : null), n === null ? null : el("i", null, n)); }
  function colonna(t, c, x) { return el("div", { c: "col " + c }, el("h2", null, t), x); }

  var tela = el("div", { c: "sapere", "aria-live": "polite" }), linee = document.createElementNS(NS, "svg"); linee.setAttribute("aria-hidden", "true");
  function traccia() {
    svuota(linee); if (!linee.isConnected || getComputedStyle(linee).display === "none") return; var b = tela.getBoundingClientRect(); linee.setAttribute("width", b.width); linee.setAttribute("height", b.height);
    function filo(da, a, forte) {
      if (!da || !a) return; var p = da.getBoundingClientRect(), q = a.getBoundingClientRect(), c = a.closest(".scorre"), lim = c && c.getBoundingClientRect(); if (lim && (q.bottom < lim.top || q.top > lim.bottom)) return; var cd = da.closest(".scorre"), ld = cd && cd.getBoundingClientRect(), y1 = p.top + p.height / 2; if (ld) y1 = Math.max(ld.top + 6, Math.min(ld.bottom - 6, y1));
      var x1 = p.right - b.left, x2 = q.left - b.left, y2 = q.top - b.top + (a.classList.contains("gruppo") ? 20 : q.height / 2), m = (x1 + x2) / 2, n = document.createElementNS(NS, "path"); y1 -= b.top; n.setAttribute("d", "M" + x1 + "," + y1 + "C" + m + "," + y1 + " " + m + "," + y2 + " " + x2 + "," + y2); if (forte) n.setAttribute("class", "forte"); linee.appendChild(n);
    }
    var R = tela.querySelector(".col.k1 [aria-pressed=true]"), M = tela.querySelectorAll(".col.k2 .sasso"), acc = tela.querySelector(".col.k2 [aria-pressed=true]"), G = tela.querySelectorAll(".gruppo");
    M.forEach(function (x) { filo(R, x, x === acc); }); if (acc) G.forEach(function (x) { filo(acc, x, true); }); else G.forEach(function (x, i) { filo(M[i], x, true); });
  }
  function disegna(uno, due, tre) { svuota(tela); metti(tela, [linee, uno, due, tre]); tela.querySelectorAll(".scorre").forEach(function (x) { x.addEventListener("scroll", traccia); }); requestAnimationFrame(traccia); }
  if (window.ResizeObserver) new ResizeObserver(traccia).observe(tela);
  function quanti(n) { return n + " " + (n === 1 ? T.un_doc : T.doc); }

  function mostra() {
    var c = document.querySelector(".col.k1 .scorre"), alto = c ? c.scrollTop : 0;
    disegna(colonna(T.soggetti, "k1", el("div", { c: "scorre" }, S.map(function (s) { return bottone(s.nome, s.affermazioni.toLocaleString(), s.id === sog.id, function () { scegli(s); }); }))),
      colonna(T.argomenti, "k2", el("div", null, sog.argomenti.map(function (a) { return bottone(maiuscola(a.nome), a.quante, a === arg, function () { scegli(sog, a); }, a.anche.length ? T.altri + " " + quanti(a.anche.length) : ""); }))),
      colonna(T.dice, "k3", gruppi.length ? [gruppo(gruppi[0], 0), gruppi.length > 1 ? el("h2", { c: "stacco" }, T.anche) : null, gruppi.slice(1).map(function (g, i) { return gruppo(g, i + 1); })] : null));
    var L = tela.querySelector(".col.k1 .scorre"), qui = L.querySelector("[aria-pressed=true]"), su = qui ? qui.offsetTop - L.offsetTop : 0; if (!qui) return; L.scrollTop = su < alto || su > alto + L.clientHeight - qui.offsetHeight ? su - L.clientHeight / 3 : alto;
  }
  function scegli(s, a) {
    var mio = ++giro; sog = s; arg = a || s.argomenti[0] || null; gruppi = []; campo.value = ""; via.hidden = true; mostra(); if (!arg) return;
    return u.json("sapere", { documento: s.id, argomento: arg.chiave }).then(function (r) { if (mio === giro) { gruppi = r.gruppi; mostra(); } }, guasto);
  }
  function cerca(q) {
    var mio = ++giro; q = q.trim(); if (!q) return sog && scegli(sog); campo.value = q; via.hidden = false;
    return u.json("sapere", { cerca: q }).then(function (r) {
      if (mio !== giro) return; var G = r.gruppi;
      disegna(colonna(T.ricerca, "k1", el("div", { c: "sasso domanda", "aria-pressed": "true" }, q)), colonna(T.parla, "k2", el("div", null, G.map(function (g, i) { return bottone(g.nome, null, false, function () { tela.querySelector("[data-g='" + i + "']").scrollIntoView({ behavior: "smooth", block: "center" }); }); }))),
        colonna(T.dice, "k3", G.length ? G.map(gruppo) : el("p", { c: "foglio" }, T.nulla)));
    }, guasto);
  }
  var campo = el("input", { type: "search", maxlength: 200, "aria-label": T.trova }), via = el("button", { c: "b lieve", type: "button", hidden: true, su: { click: function () { scegli(sog); } } }, T.via), idee = el("p", { c: "idee" }), stato = el("div", { c: "costr" });
  svuota(u.M); metti(u.M, [u.titolo(T.titolo, T.sotto), stato, el("form", { c: "ricerca", role: "search", su: { submit: function (e) { e.preventDefault(); cerca(campo.value); } } }, campo, el("button", { c: "b" }, T.trova), via), idee, tela, el("p", { c: "piccolo tenue nota" }, T.nota)]);
  function carica() {
    return u.json("sapere", {}).then(function (r) {
      var prima = S.length; S = r.soggetti.filter(function (s) { return s.affermazioni; }).sort(function (a, b) { return a.nome.localeCompare(b.nome); }); if (!S.length) { svuota(tela); return metti(tela, el("p", { c: "foglio" }, T.vuoto)); }
      if (prima && (campo.value.trim() || S.some(function (x) { return x.id === sog.id; }))) return;       // chi sta leggendo non viene interrotto: i dati nuovi valgono dal prossimo clic
      // i suggerimenti sono argomenti veri che più documenti hanno in comune
      var c = {}; S.forEach(function (s) { s.argomenti.forEach(function (a) { if (a.anche.length > 1 && a.nome.indexOf(" ") > 0) c[a.chiave] = [a.nome, a.anche.length, a.quante, a.anche.concat(s.id)]; }); });
      var L = Object.keys(c).map(function (k) { return c[k]; }).sort(function (a, b) { return b[1] - a[1] || b[2] - a[2] || (a[0] < b[0] ? -1 : 1); }).reduce(function (R, x) { if (R.length < 5 && !R.some(function (y) { return x[3].filter(function (d) { return y[3].indexOf(d) >= 0; }).length > 1 && (R.length < 2 || !/\d/.test(x[0]) && x[3].filter(function (d) { return y[3].indexOf(d) >= 0; }).length > 3); })) R.push(x); return R; }, []); campo.placeholder = T.cerca + (L[0] ? " «" + L[0][0] + "»" : ""); svuota(idee); if (L.length) metti(idee, [T.prova + " ", L.map(function (x) { return el("button", { c: "b lieve", type: "button", su: { click: function () { cerca(x[0]); } } }, x[0]); })]);
      return scegli(S.slice().sort(function (a, b) { return b.argomenti.filter(function (x) { return x.anche.length; }).length - a.argomenti.filter(function (x) { return x.anche.length; }).length; })[0]);
    }, guasto);
  }
  u.costruzione(stato, carica); return carica();
};
