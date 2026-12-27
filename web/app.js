"use strict";
(function () {
  // Regola di sicurezza: ogni testo entra come nodo di testo. Qui non si usa mai innerHTML né equivalenti.
  var BASE = location.pathname.split("/ui/")[0], PAGINA = (location.pathname.split("/ui/")[1] || "").split("/")[0] || "chat";
  var LS = { get: function (k) { try { return sessionStorage.getItem(k) || localStorage.getItem(k); } catch (e) { return null; } }, set: function (k, v, corto) { try { (corto ? sessionStorage : localStorage).setItem(k, v); } catch (e) { } }, del: function (k) { try { sessionStorage.removeItem(k); localStorage.removeItem(k); } catch (e) { } } };
  var lingua = LS.get("eos_lingua") || "en";
  var D = {
    it: {
      grafo: "Conoscenza", carica: "Carica",
      come_senza: "Risposta dello stesso modello, riletta da EOS solo dopo.", suff_s: "Le fonti bastano?", manca_r: "rischio che manchi qualcosa",
      chat: "Chat", laboratorio: "Laboratorio", memoria: "Memoria", cruscotto: "Cruscotto", nav: "Sezioni", costr: "Costruzione del grafo", f_in_attesa: "In attesa", f_legge: "Leggo l'elenco dei documenti", f_costruisce: "In costruzione", f_pronto: "Aggiornato", f_errore: "Da controllare", f_da_configurare: "Da configurare", costr_s: "Si costruisce da solo e si aggiorna ogni minuto quando aggiungi, cambi o togli un documento in RAGFlow.", brani: "brani", nomi_t: "nomi", due: "Controllata due volte", due_f: "Fonti trovate", due_g: "Grafo", g_ok: "confermata", g_no: "non confermata", g_dice: "Il grafo dice", g_manca: "nel grafo non c'è nessun fatto su questo", grafo_mot: "Il grafo non conferma", pannello: "Pannello della risposta", altra: "English", tema: "Tema",
      ACCEPT: "La risposta è sostenuta dalle fonti.", CTX: "Le fonti bastano per rispondere.", FLAG: "Usala con cautela: EOS la accetta, ma con una segnalazione.", RETRIEVE: "Mancano informazioni: serve un'altra ricerca.", REGENERATE: "La risposta va riscritta: una parte non regge.", VERIFY: "Va verificata prima di usarla.", REVIEW: "Serve il controllo di una persona.", ABSTAIN: "Con queste fonti è meglio non rispondere.", NOT_VERIFIED: "Non verificata: EOS non ha dato un giudizio.",
      verified: "sostenuta", blocked: "smentita o fermata", unverified: "non verificata", domanda: "Domanda", risposta: "Risposta", fonti: "Fonti", fonte: "Fonte", tocca: "Scegli una frase per vedere il passo della fonte.", nopasso: "EOS non ha indicato un passo per questa frase.", apri_doc: "Documenti usati",
      parti: "La risposta non copre tutta la domanda", manca: "Che cosa manca", cerca: "Ricerche proposte da EOS", sicura: "Risposta sicura", sicura_s: "Contiene solo le frasi verificate.", confronto: "Risposta originale e versione sicura", originale: "Originale", prompt: "Prompt corretto", conflitti: "Fonti in conflitto", scartate: "Documenti esclusi per la data",
      punteggi: "Punteggi di EOS", giudizio: "giudizio", punteggio: "punteggio", soglia: "soglia", taratura: "taratura", nontarato: "non tarato", tarato: "tarato", stato: "stato", avvisi: "Avvisi", tecnici: "Dettagli tecnici", motivo: "Motivo", tempo: "Tempo", ricevuta: "Ricevuta", valutazione: "Valutazione",
      sostegno: "sostegno", contraddizione: "contraddizione", causa: "causa", versione: "versione", valido: "in vigore", pubblicato: "pubblicato", dal: "dal", al: "al", attesa: "EOS sta leggendo le fonti", scrive: "Sto cercando e scrivendo la risposta",
      vietato: "Collegamento non valido o scaduto.", vietato_s: "Chiedi di nuovo la verifica nella chat per avere un collegamento nuovo.",
      modo: "Come rispondere", m_con: "Con EOS", m_senza: "Senza EOS", m_confronto: "Confronto affiancato", spento: "EOS spento: nessuno ha controllato questa risposta.", frase_per_frase: "Controllo frase per frase", chiedi: "Chiedi qualcosa sui tuoi documenti", invia: "Invia", nuova: "Nuova conversazione", apre_t: "Ogni frase controllata sui tuoi documenti", apre_s: "Fai una domanda. EOS legge le fonti, ferma ciò che non dicono e ti mostra il passo esatto.", es_frase: "La sanzione massima è di 100 milioni di euro", es_ok: "o il 4% del fatturato mondiale annuo.", es_nota: "Esempio: la prima cifra è inventata, la seconda è nel testo.", es_fonte: "GDPR, articolo 83(5)", p_cerca: "Cerca nei documenti", p_scrive: "Scrive la risposta", p_controlla: "EOS controlla ogni frase", fatto_eos: "Che cosa ha fatto EOS", passate: "frasi sbagliate sarebbero arrivate a chi legge", passata: "frase sbagliata sarebbe arrivata a chi legge", nessuna: "Nessuna frase fermata", dice: "La fonte dice", fermata: "Fermata", altro_doc: "Documento sbagliato", altro_caso: "Vera, ma per un altro caso", instabile: "Giudizio non stabile", basta_si: "Bastano", basta_no: "Non bastano", volte: "volte", frasi: "frasi", bozza: "Bozza, non ancora verificata", senza: "Questa risposta non è stata verificata da EOS.", vedi: "Apri il pannello completo",
      lab_s: "Incolla domanda, documenti e risposta: EOS dice che cosa regge.", esempi: "Esempi pronti", titolo: "Titolo", testo: "Testo", dalg: "In vigore dal", alg: "In vigore al", aggiungi: "Aggiungi un documento", togli: "Togli", valuta: "Valuta", asof: "Valuta alla data", parola_t: "Cambia una parola", parola_s: "Sostituisci una parola della risposta e confronta l'esito.", parola: "Parola da cambiare", con: "Nuova parola", prova: "Confronta", prima: "Prima", dopo: "Dopo", nonce: "Questa parola non è nella risposta.", vuoto_lab: "Servono la domanda e almeno un documento.",
      mem_s: "Che cosa EOS ricorda delle fonti viste da questa applicazione.", app: "Applicazione", carica: "Mostra", proposte: "Proposte da rivedere", storia: "Storia delle versioni", niente: "Niente da mostrare.", superata: "la più recente è", ignoto: "ordine non noto", approva: "Approva", rifiuta: "Rifiuta", nome: "Il tuo nome", perche: "Motivo della decisione", rischio: "rischio", operazione: "operazione", fatto: "Decisione registrata.", ordine: "Ordine delle versioni", debole: "ordine debole, da controllare", eventi: "modifiche", superate: "Fonti superate",
      cru_s: "Conteggi delle verifiche passate da questo plugin.", accettate: "accettate", fermate: "fermate", rivedere: "da rivedere", nonver: "non verificate", totale: "verifiche", mediana: "tempo mediano", p95: "95 su 100 entro", senzafonti: "Domande senza fonti sufficienti", ultime: "Ultime verifiche", quando: "quando", esito: "esito", guasto: "Qualcosa non ha funzionato.", limite: "Troppe richieste: riprova fra poco."
    },
    en: {
      grafo: "Knowledge", carica: "Load",
      come_senza: "Same model, same documents. EOS read it only afterwards.", suff_s: "Are the sources enough?", manca_r: "risk that something is missing",
      chat: "Chat", laboratorio: "Lab", memoria: "Memory", cruscotto: "Dashboard", nav: "Sections", costr: "Building the graph", f_in_attesa: "Waiting", f_legge: "Reading the list of documents", f_costruisce: "Building", f_pronto: "Up to date", f_errore: "Needs attention", f_da_configurare: "Not configured", costr_s: "It builds itself and updates every minute when you add, change or remove a document in RAGFlow.", brani: "passages", nomi_t: "names", due: "Checked twice", due_f: "Sources found", due_g: "Graph", g_ok: "confirmed", g_no: "not confirmed", g_dice: "The graph says", g_manca: "the graph holds no fact about this", grafo_mot: "Not confirmed by the graph", pannello: "Answer panel", altra: "Italiano", tema: "Theme",
      ACCEPT: "The answer is supported by the sources.", CTX: "The sources are enough to answer.", FLAG: "Use it with caution: EOS accepts it, with a flag.", RETRIEVE: "Information is missing: another search is needed.", REGENERATE: "The answer needs rewriting: part of it does not hold.", VERIFY: "Verify it before using it.", REVIEW: "A person needs to check this.", ABSTAIN: "With these sources it is better not to answer.", NOT_VERIFIED: "Not verified: EOS gave no judgement.",
      verified: "supported", blocked: "contradicted or stopped", unverified: "not verified", domanda: "Question", risposta: "Answer", fonti: "Sources", fonte: "Source", tocca: "Choose a sentence to see the source passage.", nopasso: "EOS did not point to a passage for this sentence.", apri_doc: "Documents used",
      parti: "The answer does not cover the whole question", manca: "What is missing", cerca: "Searches suggested by EOS", sicura: "Safe answer", sicura_s: "It contains only the verified sentences.", confronto: "Original answer and safe version", originale: "Original", prompt: "Corrected prompt", conflitti: "Conflicting sources", scartate: "Documents excluded by date",
      punteggi: "EOS scores", giudizio: "check", punteggio: "score", soglia: "threshold", taratura: "calibration", nontarato: "not calibrated", tarato: "calibrated", stato: "status", avvisi: "Warnings", tecnici: "Technical details", motivo: "Reason", tempo: "Time", ricevuta: "Receipt", valutazione: "Evaluation",
      sostegno: "support", contraddizione: "contradiction", causa: "cause", versione: "version", valido: "in force", pubblicato: "published", dal: "from", al: "to", attesa: "EOS is reading the sources", scrive: "Searching and writing the answer",
      vietato: "This link is not valid or has expired.", vietato_s: "Ask for the check again in the chat to get a new link.",
      modo: "How to answer", m_con: "With EOS", m_senza: "Without EOS", m_confronto: "Side by side", spento: "EOS is off: nobody checked this answer.", frase_per_frase: "Sentence-by-sentence check", chiedi: "Ask something about your documents", invia: "Send", nuova: "New conversation", apre_t: "Every sentence checked against your documents", apre_s: "Ask a question. EOS reads the sources, stops what they do not say, and shows you the exact passage.", es_frase: "The highest fine is EUR 100 million", es_ok: "or 4% of total worldwide annual turnover.", es_nota: "Example: the first figure is invented, the second is in the text.", es_fonte: "GDPR, Article 83(5)", p_cerca: "Search the documents", p_scrive: "Write the answer", p_controlla: "EOS checks every sentence", fatto_eos: "What EOS did", passate: "wrong sentences would have reached the reader", passata: "wrong sentence would have reached the reader", nessuna: "No sentence stopped", dice: "The source says", fermata: "Stopped", altro_doc: "Wrong document", altro_caso: "True, but for another case", instabile: "The judgement is not stable", basta_si: "Enough", basta_no: "Not enough", volte: "times", frasi: "sentences", bozza: "Draft, not checked yet", senza: "EOS did not check this answer.", vedi: "Open the full panel",
      lab_s: "Paste a question, documents and an answer: EOS says what holds.", esempi: "Ready examples", titolo: "Title", testo: "Text", dalg: "In force from", alg: "In force to", aggiungi: "Add a document", togli: "Remove", valuta: "Evaluate", asof: "Evaluate as of", parola_t: "Change one word", parola_s: "Replace a word of the answer and compare the outcome.", parola: "Word to change", con: "New word", prova: "Compare", prima: "Before", dopo: "After", nonce: "This word is not in the answer.", vuoto_lab: "A question and at least one document are needed.",
      mem_s: "What EOS remembers about the sources seen by this application.", app: "Application", carica: "Show", proposte: "Proposals to review", storia: "Version history", niente: "Nothing to show.", superata: "the newer one is", ignoto: "order unknown", approva: "Approve", rifiuta: "Reject", nome: "Your name", perche: "Reason for the decision", rischio: "risk", operazione: "operation", fatto: "Decision recorded.", ordine: "Version order", debole: "weak order, to be checked", eventi: "changes", superate: "Superseded sources",
      cru_s: "Counts of the checks made through this plugin.", accettate: "accepted", fermate: "stopped", rivedere: "to review", nonver: "not verified", totale: "checks", mediana: "median time", p95: "95 in 100 within", senzafonti: "Questions without enough sources", ultime: "Latest checks", quando: "when", esito: "outcome", guasto: "Something did not work.", limite: "Too many requests: try again shortly."
    }
  };
  function t(k) { return D[lingua][k] || k; }
  function el(tag, attr) {
    var n = document.createElement(tag), i, k, v;
    for (k in attr || {}) { v = attr[k]; if (v === null || v === undefined || v === false) continue; if (k === "su") Object.keys(v).forEach(function (e) { n.addEventListener(e, v[e]); }); else if (k === "c") n.className = v; else if (k === "valore") n.value = v; else n.setAttribute(k, v === true ? "" : String(v)); }
    for (i = 2; i < arguments.length; i++) metti(n, arguments[i]);
    return n;
  }
  function metti(n, x) { if (x === null || x === undefined || x === false) return; if (Array.isArray(x)) x.forEach(function (y) { metti(n, y); }); else n.appendChild(x instanceof Node ? x : document.createTextNode(String(x))); }
  function svuota(n) { while (n.firstChild) n.removeChild(n.firstChild); return n; }
  function campo(nome, controllo) { var id = "c" + Math.random().toString(36).slice(2); controllo.id = id; return el("div", null, el("label", { "for": id }, nome), controllo); }
  var M = document.getElementById("pagina"), IC = {
    marchio: "M12 3 21 19H3ZM12 3v9.5M12 12.5 3 19M12 12.5 21 19", chat: "M4 5h16v11H10l-4 4v-4H4Z", grafo: "M6 7.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5ZM18 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5ZM8 21.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5ZM8.3 5.9l7.3 3.2M6.3 7.5l1.4 9M16.3 11.9l-6.5 5.3", laboratorio: "M9 3h6M10 3v6l-5.5 9.5A1.7 1.7 0 0 0 6 21h12a1.7 1.7 0 0 0 1.5-2.5L14 9V3M7.5 15h9", memoria: "M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3ZM4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3", cruscotto: "M4 20V11M10 20V4M16 20v-6M21 20H3",
    tema: "M12 3a9 9 0 1 0 0 18ZM12 3a9 9 0 0 1 0 18", altra: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18", ok: "M5 12.5l4.5 4.5L19 7.5", no: "M7 7l10 10M17 7 7 17", boh: "M12 6v7.5M12 17.5v.1", va: "M5 12h14M13 6l6 6-6 6", cerca: "M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13ZM15.5 15.5 20 20", piu: "M12 5v14M5 12h14" };
  function icona(n, c) { var N = window.EOS_NS, s = document.createElementNS(N, "svg"), p = document.createElementNS(N, "path"); s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("class", "ic" + (c ? " " + c : "")); s.setAttribute("aria-hidden", "true"); p.setAttribute("d", IC[n]); s.appendChild(p); return s; }
  function titolo(a, b) { document.title = a + " · Geodesia EOS"; return el("div", { c: "testa" }, el("h1", null, a), b && el("p", null, b)); }
  function guasto(e) { return el("div", { c: "foglio errore", role: "alert" }, el("strong", null, e && e.stato === 429 ? t("limite") : t("guasto")), e && e.message ? el("p", { c: "tenue piccolo" }, e.message) : null); }
  function cifra(x) { return typeof x === "number" ? x.toFixed(3) : "–"; }

  function chiama(azione, corpo) {
    return fetch(BASE + "/api/" + azione, { method: "POST", credentials: "omit", cache: "no-store", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo || {}) }).then(function (r) {
      if (r.ok) return r;
      return r.json().catch(function () { return {}; }).then(function (j) { var e = new Error(j.messaggio || ""); e.stato = r.status; throw e; });
    });
  }
  function json(a, b) { return chiama(a, b).then(function (r) { return r.json(); }); }

  function scuro() { var x = document.documentElement.getAttribute("data-tema"); return x ? x === "scuro" : window.matchMedia("(prefers-color-scheme:dark)").matches; }
  function testata() {
    var h = svuota(document.getElementById("testata")); document.documentElement.lang = lingua;
    function voce(ic, k, fa, altro) { return el("button", Object.assign({ c: "voce", type: "button", "aria-label": t(k), su: { click: fa } }, altro || {}), icona(ic), el("span", null, t(k))); }
    h.appendChild(el("div", { c: "marchio" }, icona("marchio"), "Geodesia EOS"));
    h.appendChild(el("nav", { "aria-label": t("nav") }, ["chat", "grafo", "laboratorio", "memoria", "cruscotto"].map(function (p) { return el("a", { href: BASE + "/ui/" + p, "aria-current": p === PAGINA ? "page" : null }, icona(p), el("span", null, t(p))); })));
    h.appendChild(el("div", { c: "piede" }, voce("tema", "tema", function () { tema(scuro() ? "chiaro" : "scuro"); }), voce("altra", "altra", function () { lingua = lingua === "it" ? "en" : "it"; LS.set("eos_lingua", lingua); avvia(); }, { lang: lingua === "it" ? "en" : "it" })));
  }
  function tema(x) { document.documentElement.setAttribute("data-tema", x); LS.set("eos_tema", x); }
  if (LS.get("eos_tema")) tema(LS.get("eos_tema"));


  // ---------------------------------------------------------------- vista di una valutazione
  var CL = { ACCEPT: "ok", REGENERATE: "no", ABSTAIN: "no" };
  function frasi_semplici(v) { return v.azione === "ACCEPT" ? (v.pulita ? (v.risposta ? t("ACCEPT") : t("CTX")) : t("FLAG")) : t(v.azione); }
  function classe(v) { return v.azione === "ACCEPT" && !v.pulita ? "boh" : CL[v.azione] || "boh"; }
  function conta_frasi(v) { return v.frasi.length ? [el("div", { c: "metro", "aria-hidden": "true" }, v.frasi.map(function (f) { return el("i", { c: f.stato }); })), el("div", { c: "conta" }, ["verified", "blocked", "unverified"].map(function (s) { return v.conteggi[s] ? el("span", null, v.conteggi[s] + " " + t(s)) : null; }), v.grafo && v.grafo.controllate ? el("span", null, t("due_g") + " " + v.grafo.confermate + "/" + v.grafo.controllate) : null, v.ms ? el("span", null, (v.ms / 1000).toFixed(1) + " s") : null)] : null; }
  function decisione(v, h) { var c = classe(v); return el("section", { c: "foglio decisione " + c, "data-azione": v.azione }, el("span", { c: "segno", "aria-hidden": "true" }, icona(c)), el(h || "h1", null, frasi_semplici(v)), v.domanda && el("p", null, v.domanda), v.messaggio && el("p", null, v.messaggio), conta_frasi(v)); }
  // Le frasi fermate o attribuite al documento sbagliato, ciascuna con ciò che dice la fonte.
  function sbagliate(v) { return v.frasi.filter(function (f) { return f.stato === "blocked" || f.altra_fonte; }); }
  function errori(v) {
    var S = sbagliate(v); if (!S.length) return null;
    return el("ul", { c: "errori" }, S.map(function (f) {
      var a = f.altra_fonte && f.stato !== "blocked", c = (f.citazioni || []).filter(function (x) { return x.testo; })[0], d = c && v.documenti[c.documento];
      return el("li", { c: a ? "altra" : null }, el("strong", null, t(a ? motivo(f) : "fermata")), el("p", null, f.testo.trim()), a ? el("div", { c: "prova" }, el("strong", null, f.altra_fonte), f.grafo && f.grafo.fatti[0] ? el("p", null, t("g_dice") + ": «" + f.grafo.fatti[0].testo.slice(0, 420) + "»") : null) : c ? el("div", { c: "prova" }, el("strong", null, t("dice") + (d && d.titolo ? " · " + d.titolo : "")), el("p", null, "«" + c.testo.slice(0, 420) + (c.testo.length > 420 ? "…" : "") + "»")) : null);
    }));
  }
  // I due controlli di una frase: G1V sulle fonti trovate, poi G1V sui fatti del grafo.
  function doppio(f) {
    var g = f.grafo; if (!g) return null; function r(ok, k, x) { return el("li", { c: ok ? "ok" : "no" }, icona(ok ? "ok" : "no"), el("strong", null, t(k)), el("span", null, t(ok ? "g_ok" : "g_no") + (typeof x === "number" ? " · " + x.toFixed(2) : ""))); }
    return el("div", { c: "doppio" }, el("ul", null, r(true, "due_f", f.sostegno), r(g.esito === "confirmed", "due_g", g.sostegno)), g.fatti.length ? el("p", { c: "piccolo" }, el("strong", null, t("g_dice") + ": "), "«" + g.fatti[0].testo.slice(0, 300) + "»", el("span", { c: "tenue" }, " " + g.fatti[0].titolo)) : el("p", { c: "piccolo tenue" }, t("g_manca")));
  }
  function motivo(f) { return f.causa === "question_scope_not_confirmed" ? "altro_caso" : f.causa === "source_order_not_confirmed" ? "instabile" : f.grafo && !(f.grafo.nominato || []).length ? "grafo_mot" : "altro_doc"; }
  function posto_frase(f) { return f.altra_fonte && f.stato !== "blocked" ? "altra" : f.stato; }
  function dati_doc(d) {
    var r = []; function a(k, x) { if (x) r.push(el("dt", null, k), el("dd", null, x)); }
    a(t("fonte"), d.fonte !== d.titolo ? d.fonte : ""); a(t("versione"), d.versione); a(t("valido"), [d.valido_dal && t("dal") + " " + d.valido_dal, d.valido_al && t("al") + " " + d.valido_al].filter(Boolean).join(" ")); a(t("pubblicato"), d.pubblicato);
    return r.length ? el("dl", { c: "dati" }, r) : null;
  }
  function passo(d, c) {
    // le posizioni di EOS contano i caratteri Unicode: Array.from evita sfasamenti con emoji e simili
    var u = Array.from(d.testo), box = el("div", { c: "passo", tabindex: 0 }), m = null;
    if (c && c.da !== null) { m = el("mark", null, u.slice(c.da, c.a).join("")); metti(box, [u.slice(0, c.da).join(""), m, u.slice(c.a).join("")]); } else metti(box, d.testo);
    if (m) requestAnimationFrame(function () { box.scrollTop = Math.max(0, m.offsetTop - box.offsetTop - 60); });
    return box;
  }
  function vista(v, breve) {
    var fonte = el("aside", { c: "foglio fonte", "aria-live": "polite" }), bottoni = [], corpo = el("div", { c: "lettura" }), u = Array.from(v.risposta), qui = 0;
    function mostra(f, b) {
      bottoni.forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); }); svuota(fonte);
      metti(fonte, [el("h2", null, el("span", { c: "stato " + f.stato }, { verified: "✓ ", blocked: "✕ ", unverified: "? " }[f.stato] + t(f.stato))), el("p", { c: "piccolo tenue" }, [f.causa && t("causa") + ": " + f.causa, f.sostegno !== null && t("sostegno") + " " + cifra(f.sostegno), f.contraddizione !== null && t("contraddizione") + " " + cifra(f.contraddizione)].filter(Boolean).join(" · ")),
        doppio(f), [f.altra_fonte, f.eccezione, f.suggerimento].filter(Boolean).map(function (x) { return el("p", null, x); }), f.parole && f.parole.length ? el("p", null, f.parole.map(function (w) { return [el("mark", null, w), " "]; })) : null]);
      if (!f.citazioni.length) metti(fonte, el("p", null, t("nopasso")));
      f.citazioni.slice(0, 4).forEach(function (c) { var d = v.documenti[c.documento]; metti(fonte, el("section", null, el("strong", null, d.titolo || t("fonte") + " " + (c.documento + 1)), dati_doc(d), passo(d, c))); });
      if (b && window.matchMedia("(max-width:860px)").matches) fonte.scrollIntoView({ block: "nearest" });
    }
    v.frasi.forEach(function (f) {
      if (f.da !== null && f.da >= qui) { metti(corpo, u.slice(qui, f.da).join("")); qui = f.a; }
      var b = el("button", { c: "frase " + posto_frase(f), type: "button", "aria-pressed": "false", "data-stato": f.stato, title: t(f.stato), su: { click: function () { mostra(f, b); } } }, f.testo); bottoni.push(b); metti(corpo, b); if (f.da === null) metti(corpo, " ");
    });
    metti(corpo, u.slice(qui).join(""));
    var prima = v.frasi.findIndex(function (f) { return f.stato === "blocked"; }); if (prima < 0) prima = v.frasi.findIndex(function (f) { return f.citazioni.length; });
    if (prima >= 0) mostra(v.frasi[prima], bottoni[prima]); else metti(fonte, [el("h2", null, t("fonti")), el("p", { c: "tenue" }, v.frasi.length ? t("tocca") : ""), v.documenti.map(function (d, i) { return el("details", null, el("summary", null, d.titolo || t("fonte") + " " + (i + 1)), dati_doc(d), passo(d, null)); })]);
    var pezzi = [];
    if (v.risposta) pezzi.push(el("div", { c: "due" }, el("section", { c: "foglio" }, el("h2", null, t("risposta")), corpo, v.frasi.length ? el("div", { c: "legenda" }, ["verified", "blocked", "unverified"].map(function (s) { return el("span", null, el("span", { c: "stato " + s }, { verified: "✓", blocked: "✕", unverified: "?" }[s] + " " + v.conteggi[s]), " " + t(s)); })) : null), fonte)); else pezzi.push(fonte);
    function lista(k, x) { return x && x.length ? el("section", { c: "foglio" }, el("h2", null, t(k)), el("ul", { c: "piano" }, x.map(function (y) { return el("li", null, y); }))) : null; }
    var sf = !breve && sufficienza(v); if (sf) { sf.className += " foglio"; pezzi.push(sf); }
    if (v.in_rete && !breve) pezzi.push(in_rete(v.in_rete));
    if ((v.non_risposte || []).length) pezzi.push(lista("parti", v.non_risposte));
    if (v.mancanti.length || v.ricerche.length) pezzi.push(el("div", { c: "due" }, lista("manca", v.mancanti), lista("cerca", v.ricerche)));
    if (v.conflitti.length) pezzi.push(el("section", { c: "foglio" }, el("h2", null, t("conflitti")), v.conflitti.map(function (c) { return el("div", { c: "due" }, [c.a, c.b].map(function (x) { return x && el("div", null, el("strong", null, v.documenti[x.documento].titolo || t("fonte") + " " + (x.documento + 1)), dati_doc(v.documenti[x.documento]), el("p", { c: "lettura" }, "«" + x.testo + "»")); })); })));
    if (v.date_escluse.length) pezzi.push(lista("scartate", v.date_escluse.map(function (x) { var d = v.documenti[x.documento]; return ((d && d.titolo) || t("fonte") + " " + (Number(x.documento) + 1)) + (d && d.versione ? " (" + d.versione + ")" : "") + ": " + x.motivo; })));
    if (v.risposta_sicura) pezzi.push(el("section", { c: "foglio" }, el("h2", null, t("confronto")), el("p", { c: "tenue piccolo" }, t("sicura_s")), el("div", { c: "due" }, el("div", null, el("strong", null, t("originale")), el("p", { c: "lettura" }, v.risposta)), el("div", { "data-sicura": true }, el("strong", null, t("sicura")), el("p", { c: "lettura" }, v.risposta_sicura)))));
    if (breve) return el("div", null, pezzi);
    if (v.prompt_corretto) pezzi.push(el("details", { c: "foglio" }, el("summary", null, t("prompt")), el("div", { c: "passo" }, v.prompt_corretto)));
    var val = v.punteggi.filter(function (p) { return p.disponibile; });
    if (val.length) pezzi.push(el("details", { c: "foglio", open: true }, el("summary", null, t("punteggi")), el("div", { c: "scorri" }, el("table", null, el("tr", null, [t("giudizio"), t("punteggio"), t("soglia"), t("taratura")].map(function (x) { return el("th", null, x); })), val.map(function (p) { return el("tr", null, el("td", null, p.nome, p.direzione && el("span", { c: "tenue piccolo" }, " (" + p.direzione + ")")), el("td", { c: "n" }, cifra(p.valore)), el("td", { c: "n" }, cifra(p.soglia)), el("td", null, p.taratura === "CALIBRATED" ? t("tarato") : t("nontarato"))); })))));
    pezzi.push(el("details", { c: "foglio" }, el("summary", null, t("tecnici")), el("dl", { c: "dati" }, [[t("motivo"), v.motivo], [t("stato"), v.stato_rischio], [t("tempo"), v.ms + " ms"], [t("valutazione"), v.valutazione], [t("ricevuta"), v.ricevuta], [t("avvisi"), v.avvisi.join(", ")]].concat(Object.keys(v.versioni).map(function (k) { return [k, v.versioni[k]]; })).map(function (r) { return r[1] ? [el("dt", null, r[0]), el("dd", null, r[1])] : null; }))));
    return el("div", null, pezzi);
  }

  // ---------------------------------------------------------------- pagine
  function p_pannello() {
    var h = location.hash.slice(1), k = h.indexOf("."); svuota(M).appendChild(el("p", { c: "attesa" }, t("pannello"))); document.title = t("pannello") + " · Geodesia EOS";
    json("pannello", { id: k < 0 ? h : h.slice(0, k) }).then(function (v) { svuota(M); metti(M, [decisione(v), vista(v)]); }, function (e) { svuota(M).appendChild(e.stato === 400 || e.stato === 404 ? el("div", { c: "foglio errore", role: "alert" }, el("h1", null, t("vietato")), el("p", null, t("vietato_s"))) : guasto(e)); });
  }

  var conversazioni = { si: "", no: "" }, modo = LS.get("eos_modo") || "con";
  function p_chat() {
    var scelta = el("fieldset", { c: "modi" }, el("legend", null, t("modo")), ["con", "senza", "confronto"].map(function (m) { var i = el("input", { type: "radio", name: "modo", value: m, su: { change: function () { modo = m; LS.set("eos_modo", m); } } }); i.checked = m === modo; return el("label", null, i, t("m_" + m)); }));
    var apre = el("section", { c: "apre" }, el("div", null, el("h1", null, t("apre_t")), el("p", null, t("apre_s"))), el("figure", { c: "mostra" }, el("div", { c: "lettura" }, el("span", { c: "frase blocked" }, t("es_frase")), " ", el("span", { c: "frase verified" }, t("es_ok"))), el("div", { c: "carta" }, el("strong", null, t("es_fonte")), el("p", { c: "lettura" }, "«administrative fines up to ", el("mark", null, "20 000 000 EUR"), ", or in the case of an undertaking, up to 4 % of the total worldwide annual turnover»")), el("figcaption", null, t("es_nota"))));
    var storia = el("div"), idee = el("div", { c: "idee" }), area = el("textarea", { rows: 1, "aria-label": t("chiedi"), placeholder: t("chiedi"), maxlength: 4000 }), b = el("button", { c: "b", "aria-label": t("invia") }, el("span", null, t("invia")), icona("va"));
    var nuova = el("button", { c: "b lieve", type: "button", su: { click: function () { conversazioni = { si: "", no: "" }; svuota(storia); apri(true); area.focus(); } } }, icona("piu"), t("nuova")), alto = el("div", { c: "fila" }, nuova);
    function apri(x) { apre.hidden = idee.hidden = !x; alto.style.display = x ? "none" : ""; alto.style.marginBottom = "1.6rem"; }
    var f = el("form", { c: "scrivi", su: { submit: function (e) { e.preventDefault(); var q = area.value.trim(); if (!q || b.disabled) return; area.value = ""; b.disabled = true; apri(false); turno(q, storia, modo).then(function () { b.disabled = false; area.focus({ preventScroll: true }); }); } } }, area, el("div", { c: "fila" }, scelta, b));
    area.addEventListener("keydown", function (e) { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); f.requestSubmit(); } });
    area.addEventListener("input", function () { area.style.height = "auto"; area.style.height = area.scrollHeight + "px"; });
    svuota(M); document.title = t("chat") + " · Geodesia EOS"; metti(M, [alto, apre, idee, storia, f]); apri(true);
    rilancia = function (q) { area.value = q; f.requestSubmit(); };
    var chiesta = new URLSearchParams(location.search).get("q"); if (chiesta) { area.value = chiesta.slice(0, 4000); area.focus(); }
    json("domande", {}).then(function (r) { metti(idee, r.domande.map(function (q) { return el("button", { c: "b lieve idea", type: "button", su: { click: function () { rilancia(q); } } }, el("span", null, q), icona("va")); })); }, function () { });
  }
  // eos=true: la risposta passa dai controlli; eos=false: stesso modello e stesse fonti, senza alcun controllo.
  function risposta(q, eos, posto) {
    var testo = el("div", { c: "lettura" }), nota = el("ul", { c: "avanza", role: "status" }), foglio = el("div", { c: "foglio" }, testo, nota), pann = null; posto.appendChild(foglio);
    function avanza(n) { svuota(nota); metti(nota, (eos === "no" ? ["p_cerca", "p_scrive"] : ["p_cerca", "p_scrive", "p_controlla"]).map(function (k, i) { return el("li", { c: i < n ? "fatto" : i === n ? "ora" : null }, t(k)); })); } avanza(0);
    function finale(k) { var p = el("p", { c: "piccolo stato unverified" }, "? " + t(k)); nota.replaceWith(p); }
    function ev(m) {
      if (m.tipo === "testo") { if (!testo.firstChild) avanza(1); metti(testo, m.testo); } else if (m.tipo === "sostituisci") { testo.textContent = m.testo; } else if (m.tipo === "attesa") avanza(2); else if (m.tipo === "verifica") pann = m; else if (m.tipo === "fine") conversazioni[eos] = m.conversazione || conversazioni[eos]; else if (m.tipo === "errore") throw new Error(m.messaggio);
    }
    return chiama("chat", { domanda: q, conversazione: conversazioni[eos], lingua: lingua, eos: eos }).then(function (r) {
      var l = r.body.getReader(), dec = new TextDecoder(), resto = "";
      return (function giro() { return l.read().then(function (x) { resto += dec.decode(x.value || new Uint8Array(), { stream: !x.done }); var p = resto.split("\n\n"); resto = p.pop(); p.forEach(function (b) { b.split("\n").forEach(function (r) { if (r.indexOf("data: ") === 0) ev(JSON.parse(r.slice(6))); }); }); return x.done ? null : giro(); }); })();
    }).then(function () {
      if (eos === "no") return finale("spento");
      if (!pann) return finale("senza");
      return json("pannello", { id: pann.id }).then(function (v) {
        nota.remove();
        var intero = testo.textContent, k = intero.indexOf("\n---\n"); if (k >= 0) { testo.textContent = intero.slice(0, k).trim(); foglio.appendChild(ricco(intero.slice(k + 5).split("**🌐 ")[0])); }
        if (v.in_rete) foglio.appendChild(in_rete(v.in_rete));
        posto.insertBefore(decisione(Object.assign({}, v, { domanda: "" }), "h2"), foglio); metti(posto, [el("details", { c: "dopo" }, el("summary", null, t("frase_per_frase")), vista(v, true)), el("a", { c: "b", href: BASE + "/ui/pannello#" + pann.id, target: "_blank", rel: "noopener" }, t("vedi"), icona("va"))]); });
    }).catch(function (e) { nota.remove(); posto.appendChild(guasto(e)); if (testo.textContent) posto.appendChild(el("p", { c: "stato unverified" }, "? " + t("senza"))); });
  }
  // Il testo che il plugin prepara per la chat di RAGFlow, ridisegnato con soli nodi di testo: si riconoscono poche forme, il resto resta testo. I collegamenti non si aprono da qui.
  var rilancia = null;
  function chiaro(x) { return x.replace(/&#(\d{2,4});/g, function (_, n) { return String.fromCharCode(+n); }).replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&amp;/g, "&"); }
  function riga(x) {
    var re = /\*\*([✕❓] [\s\S]*?)\*\*|\*\*([\s\S]*?)\*\*|\[!\[🔎 ([^\]]*)\]\([^)]*\)\]\([^)]*\)|\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)/g, out = [], qui = 0, m;
    while ((m = re.exec(x))) { out.push(chiaro(x.slice(qui, m.index))); qui = re.lastIndex; if (m[1] !== undefined) out.push(el("mark", null, chiaro(m[1]))); else if (m[2] !== undefined) out.push(el("strong", null, chiaro(m[2]))); else if (m[3] !== undefined) out.push(cercato(chiaro(m[3]))); }
    out.push(chiaro(x.slice(qui))); return out.filter(function (y) { return y !== ""; });
  }
  function cercato(q) { return el("button", { c: "b lieve idea", type: "button", su: { click: function () { if (rilancia) rilancia(q); } } }, icona("cerca"), el("span", null, q)); }
  function ricco(x) {
    var fuori = el("div", { c: "ricco" }, el("h2", null, t("fatto_eos"))), tappa = fuori, dove = fuori;
    x.split(/\n{2,}/).forEach(function (b) {
      b = b.trim(); var d = b.match(/^<details><summary>([\s\S]*?)<\/summary>$/); if (!b || b === "---") return;
      if (d) { dove = el("details", null, el("summary", null, chiaro(d[1]))); tappa.appendChild(dove); return; } if (b === "</details>") { dove = tappa; return; }
      var g = b.match(/^\*\*(\d)\. ([^*]*)\*\*$/); if (g) { dove = tappa = el("section", { c: "tappa", "data-n": g[1] }, el("h3", null, chiaro(g[2]))); fuori.appendChild(tappa); return; }
      var r = b.split("\n"), v = r.filter(function (y) { return /^- /.test(y); }), p = r.filter(function (y) { return !/^- /.test(y); });
      if (p.length) { var n = riga(p.join("\n")); if (n.length) dove.appendChild(el("p", null, n)); }
      if (v.length) dove.appendChild(el("ul", { c: "piano" }, v.map(function (y) { return el("li", null, riga(y.slice(2))); })));
    });
    return fuori;
  }
  function segnata(v) {
    var u = Array.from(v.risposta), qui = 0, p = el("div", { c: "lettura", "data-segnata": "si" });
    v.frasi.forEach(function (f) { if (f.da === null || f.da < qui) return; metti(p, [u.slice(qui, f.da).join(""), el("span", { c: "frase " + posto_frase(f), title: posto_frase(f) === "altra" ? t(motivo(f)) : t(f.stato) }, u.slice(f.da, f.a).join(""))]); qui = f.a; });
    metti(p, u.slice(qui).join("")); return p;
  }
  // La misura di EOS è un rischio: più è alta, più manca. La tacca è la soglia usata.
  // Il controllo online: un secondo sguardo, che non cambia l'esito sui documenti.
  function in_rete(r) {
    var T = LINGUA_RETE[document.documentElement.lang === "it" ? "it" : "en"], S = { confirmed: "ok", found: "ok", retracted: "no", doi_of_another_work: "no" };
    function esito(k) { return el("span", { c: "pill " + (S[k] || "boh") }, T[k] || k); }
    function via(s, u) { return /^https?:\/\//.test(u || "") ? el("a", { href: u, target: "_blank", rel: "noopener noreferrer nofollow" }, s) : el("span", null, s); }
    return el("section", { c: "foglio in-rete" }, el("h2", null, T.t), el("p", { c: "tenue" }, r.stato === "fatto" ? T.nota : T[r.stato] || T.errore),
      r.citazioni.map(function (c) { var m = c.trovata; return el("div", { c: "voce" }, esito(c.esito), el("p", null, c.testo), m ? el("p", { c: "tenue" }, via(m.titolo, m.url), " · " + m.autori.join(", ") + " · " + (m.anno || "?") + (m.archivio ? " · " + m.archivio : "")) : null, c.diverso.length ? el("p", null, T.diverso + ": " + c.diverso.map(function (k) { return T[k]; }).join(", ")) : null, c.altro ? el("p", null, T.porta + ": " + c.altro) : null); }),
      r.frasi.map(function (f) { return el("div", { c: "voce" }, esito(f.esito), el("p", null, f.testo), f.fonti.map(function (s) { return el("details", null, el("summary", null, (s.sostiene ? "✓ " : "") + s.sito + (s.titolo ? " — " + s.titolo : "")), el("p", null, s.brano), el("p", { c: "tenue" }, via(s.url, s.url), s.data ? " · " + s.data : "")); })); }),
      (r.muti || []).length && r.frasi.length ? el("p", null, T.muti + r.muti.join(", ")) : null,
      r.inviati.length ? el("details", null, el("summary", null, T.uscito), el("ul", { c: "piano" }, r.inviati.map(function (x) { return el("li", null, x); }))) : null);
  }
  var LINGUA_RETE = {
    en: { t: "Online check", nota: "A second look on the web. It never changes the check on your documents; not found does not mean false.", spento: "The online check is not available in this EOS: an administrator has to switch it on.", dopo: "The online check runs on the rewritten answer.", errore: "The online check did not finish. The check on your documents is not affected.", confirmed: "Confirmed online", not_confirmed: "Not confirmed online", no_sources: "No pages found", not_read: "Pages found, not read", search_failed: "The search did not work", search_off: "Web search is off", found: "Reference found", details_differ: "Some details differ", retracted: "Retracted article", doi_of_another_work: "The DOI leads to another work", not_found: "Reference not found", lookup_failed: "Archives not reachable", author: "authors", year: "year", diverso: "Different in the archive", porta: "The DOI leads to", muti: "Fewer pages were read. No answer from: ", uscito: "What was sent online" },
    it: { t: "Controllo online", nota: "Un secondo sguardo sul web. Non cambia mai il controllo sui tuoi documenti; non trovata non vuol dire falsa.", spento: "Il controllo online non è disponibile in questo EOS: lo deve accendere chi lo amministra.", dopo: "Il controllo online si fa sulla risposta riscritta.", errore: "Il controllo online non è finito. Il controllo sui tuoi documenti resta valido.", confirmed: "Confermata online", not_confirmed: "Non confermata online", no_sources: "Nessuna pagina trovata", not_read: "Pagine trovate, non lette", search_failed: "La ricerca non ha funzionato", search_off: "Ricerca sul web spenta", found: "Citazione trovata", details_differ: "Alcuni dati non tornano", retracted: "Articolo ritirato", doi_of_another_work: "Il DOI porta a un altro lavoro", not_found: "Citazione non trovata", lookup_failed: "Archivi non raggiungibili", author: "autori", year: "anno", diverso: "Diverso nell'archivio", porta: "Il DOI porta a", muti: "Sono state lette meno pagine. Non ha risposto: ", uscito: "Che cosa è stato inviato online" } };
  function sufficienza(v) {
    var x = v.sufficienza || {}, ok = x.stato === "sufficient", no = x.stato === "insufficient"; if (!x.stato) return null;
    function pos(k) { return Math.max(0, Math.min(1, k)) * 100 + "%"; } function al(n, k) { n.style.left = Math.max(12, Math.min(88, k * 100)) + "%"; return n; }
    var s = null; if (x.valore !== null) { var i = el("i"), b = el("b"); i.style.width = pos(x.valore); s = el("div", { c: "scala" }, i, al(el("span", { c: "su" }, t("manca_r") + " " + x.valore.toFixed(2)), x.valore)); if (x.soglia !== null) { b.style.left = pos(x.soglia); metti(s, [b, al(el("span", { c: "giu" }, t("soglia") + " " + x.soglia.toFixed(2)), x.soglia)]); } }
    return el("section", { c: "suff " + (ok ? "ok" : no ? "no" : "boh") }, el("div", { c: "fila" }, el("strong", null, t("suff_s")), el("span", { c: "pill " + (ok ? "ok" : no ? "no" : "boh") }, ok ? t("basta_si") : no ? t("basta_no") : x.stato)), s);
  }
  function turno(q, storia, modo) {
    var box = el("section", { c: "turno", "data-modo": modo }, el("p", { c: "chiesta" }, q)), con = el("div"), senza = el("div"), lavori = [];
    if (modo === "confronto") { metti(box, el("div", { c: "due pari" }, el("section", { "data-eos": "no" }, el("h2", { c: "lato spento" }, t("m_senza")), senza), el("section", { "data-eos": "si" }, el("h2", { c: "lato" }, icona("marchio"), t("m_con")), con))); } else metti(box, modo === "con" ? con : senza);
    storia.appendChild(box); box.scrollIntoView({ block: "start" });
    if (modo !== "con") lavori.push(risposta(q, "no", senza)); if (modo !== "senza") lavori.push(risposta(q, "si", con));
    return Promise.all(lavori);
  }

  function p_lab() {
    var q = el("input", { maxlength: 4000 }), a = el("textarea", { maxlength: 60000 }), asof = el("input", { type: "date" }), docs = el("div"), esito = el("div"), msg = el("p", { role: "alert", c: "stato blocked" }), w1 = el("input"), w2 = el("input"), scene = el("div", { c: "scena" }), bt = [];
    function doc(d) { d = d || {}; var ti = el("input", { valore: d.titolo || "" }), te = el("textarea"), da = el("input", { type: "date", valore: d.valido_dal || "" }), al = el("input", { type: "date", valore: d.valido_al || "" }), ve = el("input", { valore: d.versione || "" }), n = el("fieldset", { c: "foglio" }, campo(t("titolo"), ti), campo(t("testo"), te), el("div", { c: "griglia" }, campo(t("dalg"), da), campo(t("alg"), al), campo(t("versione"), ve)), el("p"), el("button", { c: "b lieve", type: "button", su: { click: function () { n.remove(); } } }, t("togli"))); te.value = d.testo || ""; n.leggi = function () { return { titolo: ti.value, testo: te.value, valido_dal: da.value, valido_al: al.value, versione: ve.value, fonte: d.fonte || "" }; }; docs.appendChild(n); }
    function leggi() { return { domanda: q.value.trim(), risposta: a.value, alla_data: asof.value, documenti: Array.prototype.map.call(docs.children, function (n) { return n.leggi(); }).filter(function (d) { return d.testo.trim(); }) }; }
    function blocca(x) { bt.forEach(function (b) { b.disabled = x; }); }
    function corri(lavori, mostra) { svuota(msg); var c = leggi(); if (!c.domanda || !c.documenti.length) { metti(msg, t("vuoto_lab")); return; } blocca(true); esito.className = ""; svuota(esito).appendChild(el("p", { c: "attesa", role: "status" }, t("attesa"))); lavori(c).then(function (r) { svuota(esito); mostra(r); esito.scrollIntoView({ block: "start" }); }, function (e) { svuota(esito).appendChild(guasto(e)); }).then(function () { blocca(false); }); }
    var b1 = el("button", { c: "b", type: "button", su: { click: function () { corri(function (c) { return json("laboratorio", c); }, function (v) { metti(esito, [decisione(v, "h2"), vista(v)]); }); } } }, t("valuta"));
    var b2 = el("button", { c: "b lieve", type: "button", su: { click: function () { var c = leggi(); if (!w1.value || c.risposta.indexOf(w1.value) < 0) { svuota(msg); metti(msg, t("nonce")); return; } corri(function (c) { return json("laboratorio", c).then(function (x) { return json("laboratorio", Object.assign({}, c, { risposta: c.risposta.split(w1.value).join(w2.value) })).then(function (y) { return [x, y]; }); }); }, function (r) { metti(esito, r.map(function (v, i) { return el("section", null, el("h2", null, t(i ? "dopo" : "prima")), decisione(Object.assign({}, v, { domanda: "" }), "h2"), vista(v, true)); })); if (r.length === 2) { esito.className = "due pari"; } }); } } }, t("prova")); bt = [b1, b2];
    svuota(M); metti(M, [titolo(t("laboratorio"), t("lab_s")), el("section", null, el("h2", null, t("esempi")), scene), el("div", { c: "foglio" }, campo(t("domanda"), q), campo(t("risposta"), a), campo(t("asof"), asof)), el("h2", null, t("fonti")), docs, el("div", { c: "fila" }, el("button", { c: "b lieve", type: "button", su: { click: function () { doc(); } } }, t("aggiungi")), b1), msg, el("section", { c: "foglio" }, el("h2", null, t("parola_t")), el("p", { c: "tenue piccolo" }, t("parola_s")), el("div", { c: "griglia" }, campo(t("parola"), w1), campo(t("con"), w2)), el("p"), b2), esito]); doc();
    json("esempi", {}).then(function (r) { r.esempi.forEach(function (x) { metti(scene, el("button", { c: "b lieve idea", type: "button", su: { click: function () { q.value = x.domanda; a.value = x.risposta || ""; asof.value = x.alla_data || ""; svuota(docs); x.documenti.forEach(doc); w1.value = (x.parola || [])[0] || ""; w2.value = (x.parola || [])[1] || ""; svuota(esito); } } }, el("span", null, x.nome[lingua] || x.nome.it), icona("va"))); }); }, function () { });
  }

  function cit(c) { return c ? el("div", null, el("strong", null, c.source || t("fonte")), c.version && el("span", { c: "tenue" }, " · " + t("versione") + " " + c.version), el("p", { c: "lettura" }, c.quote ? "«" + c.quote + "»" : "–")) : null; }
  function ordine(o, x) { if (!o) return null; var s = o.order === "a_newer" ? x.a : o.order === "b_newer" ? x.b : null; return el("p", { c: "piccolo" }, t("ordine") + ": " + (s ? t("superata") + " " + (s.version || s.source || (s === x.a ? "A" : "B")) : t("ignoto")) + " (" + [o.order_source, o.confidence].filter(Boolean).join(", ") + ")", o.needs_review && el("span", { c: "stato unverified" }, " ? " + t("debole"))); }
  function p_memoria() {
    var a = el("input", { valore: LS.get("eos_app") || "", placeholder: "default", pattern: "[a-z0-9._\\-]{0,64}" }), chi = el("input", { valore: LS.get("eos_chi") || "", maxlength: 60 }), out = el("div");
    function carica(e) {
      if (e) e.preventDefault(); LS.set("eos_app", a.value); svuota(out).appendChild(el("p", { c: "attesa" }, t("carica")));
      json("memoria", { applicazione: a.value }).then(function (r) {
        svuota(out); function sez(k, blocco, fa) { var d = blocco.dati || []; metti(out, el("section", { c: "foglio", "data-sezione": k }, el("h2", null, t(k)), blocco.errore ? el("p", { c: "stato unverified" }, "? " + blocco.errore) : d.length ? d.map(function (x) { return el("div", { c: "riga" }, fa(x)); }) : el("p", { c: "tenue" }, t("niente")))); }
        var su = ((r.proposte || {}).dati || []).concat((r.conflitti || {}).dati || []).filter(function (x) { return x.version_order && /_newer$/.test(x.version_order.order); });
        sez("superate", { dati: su, errore: (r.conflitti || {}).errore }, function (x) { return el("div", null, cit(x.version_order.order === "a_newer" ? x.b : x.a), ordine(x.version_order, x)); });
        sez("conflitti", r.conflitti, function (x) { return el("div", null, el("p", { c: "piccolo tenue" }, [x.relation, x.status].filter(Boolean).join(" · ")), el("div", { c: "due" }, cit(x.a), cit(x.b)), ordine(x.version_order, x)); });
        sez("proposte", r.proposte, function (x) {
          var m = el("input", { maxlength: 500 }), s = el("p", { role: "status" });
          function decidi(d) { return function () { LS.set("eos_chi", chi.value); json("rivedi", { id: x.id, decisione: d, applicazione: a.value, nome: chi.value, motivo: m.value }).then(function () { carica(); }, function (e) { svuota(s); metti(s, e.message || t("guasto")); }); }; }
          return el("div", { "data-proposta": x.id }, el("p", null, el("strong", null, x.operation), " · " + t("rischio") + " " + (x.risk || "–") + " · " + x.status), el("div", { c: "due" }, cit(x.a), cit(x.b)), ordine(x.version_order, x), campo(t("perche"), m), el("div", { c: "fila" }, el("button", { c: "b", type: "button", su: { click: decidi("APPROVE") } }, t("approva")), el("button", { c: "b lieve", type: "button", su: { click: decidi("REJECT") } }, t("rifiuta"))), s);
        });
        sez("storia", r.storia, function (x) { return el("p", { c: "piccolo" }, el("strong", null, x.kind), " · " + x.created_at + " · " + x.events + " " + t("eventi") + " · " + ((x.author || {}).id || ""), el("br"), el("span", { c: "tenue" }, x.id)); });
      }, function (e) { svuota(out).appendChild(guasto(e)); });
    }
    svuota(M); metti(M, [titolo(t("memoria"), t("mem_s")), el("form", { c: "foglio", su: { submit: carica } }, el("div", { c: "griglia" }, campo(t("app"), a), campo(t("nome"), chi)), el("p"), el("button", { c: "b" }, t("carica"))), out]); carica();
  }

  // Come procede la costruzione del grafo (parte da sola): mostrata sopra il grafo finché non è completa.
  function costruzione(box, pronto) {
    var prima = null; (function giro() {
      if (prima !== null && !box.isConnected) return;
      json("costruzione", {}).then(function (r) {
        var f = r.fase, tot = r.totale || 0, fa = f === "costruisce" || f === "legge"; svuota(box); if (prima !== null && prima !== r.pronti) pronto(); prima = r.pronti;
        metti(box, el("div", { c: "capo" }, el("span", { c: "pill " + ({ pronto: "ok", errore: "no" }[f] || "boh") }, t("costr") + ": " + t("f_" + f) + (tot ? " · " + r.pronti + "/" + tot : "")), el("span", { c: "piccolo tenue" }, r.errore || r.ora || t("costr_s"))));
        if (fa && tot) { var i = el("i"); i.style.width = 100 * r.pronti / tot + "%"; box.appendChild(el("div", { c: "corsa", role: "progressbar", "aria-valuemin": 0, "aria-valuemax": tot, "aria-valuenow": r.pronti, "aria-label": t("costr") }, i)); }
        setTimeout(giro, fa ? 3000 : 30000);
      }, function () { svuota(box); });
    })();
  }

  function p_cruscotto() {
    svuota(M); metti(M, [titolo(t("cruscotto"), t("cru_s")), el("p", { c: "attesa" }, t("carica"))]);
    json("cruscotto", {}).then(function (r) {
      M.lastChild.remove(); function n(k, x) { return el("div", null, el("dt", null, t(k)), el("dd", null, x)); } function sec(x) { return x === null ? "–" : (x / 1000).toFixed(1) + " s"; } function quando(s) { return new Date(s * 1000).toLocaleString(lingua); } function link(x) { return x.collegamento ? el("a", { href: BASE + "/ui/pannello#" + x.collegamento }, x.domanda) : x.domanda; }
      var P = [["accettate", "ok", "accettate"], ["fermate", "no", "fermate"], ["da_rivedere", "boh", "rivedere"], ["non_verificate", "nd", "nonver"]], barra = el("div", { c: "barra", "aria-hidden": "true" }), viste = {}, gruppi = [];
      P.forEach(function (p) { if (r[p[0]]) { var i = el("i", { c: p[1] }); i.style.flexGrow = r[p[0]]; barra.appendChild(i); } });
      r.senza_fonti.forEach(function (x) { if (viste[x.domanda]) viste[x.domanda].n++; else gruppi.push(viste[x.domanda] = { x: x, n: 1 }); });
      function esito(x) { var y = { azione: x.azione, pulita: x.pulita, risposta: x.con_risposta }; return el("span", { c: "pill " + classe(y) }, frasi_semplici(y).replace(/\.$/, "")); }
      metti(M, [el("dl", { c: "cifre" }, n("totale", r.totale), n("fermate", r.fermate), n("mediana", sec(r.ms_mediana)), n("p95", sec(r.ms_p95))), r.risposte ? [barra, el("ul", { c: "voci" }, P.map(function (p) { return el("li", { c: p[1] }, el("i"), el("b", null, r[p[0]]), t(p[2])); }))] : null,
        el("section", { c: "foglio" }, el("h2", null, t("ultime")), r.righe.length ? el("div", { c: "scorri" }, el("table", { c: "lista" }, el("tr", null, ["domanda", "esito", "tempo", "quando"].map(function (k) { return el("th", null, t(k)); })), r.righe.map(function (x) { return el("tr", null, el("td", null, link(x)), el("td", null, esito(x)), el("td", { c: "n" }, sec(x.ms)), el("td", { c: "n" }, quando(x.t))); }))) : el("p", { c: "tenue" }, t("niente"))),
        el("section", { c: "foglio" }, el("h2", null, t("senzafonti")), gruppi.length ? el("ul", { c: "volte" }, gruppi.map(function (g) { return el("li", null, el("span", null, link(g.x)), el("b", null, g.n > 1 ? g.n + " " + t("volte") : "")); })) : el("p", { c: "tenue" }, t("niente")))]);
    }, function (e) { M.lastChild.remove(); if (e.stato !== 401) M.appendChild(guasto(e)); });
  }

  function p_grafo() { window.EOS_GRAFO({ el: el, t: t, metti: metti, svuota: svuota, titolo: titolo, guasto: guasto, json: json, lingua: lingua, M: M, costruzione: costruzione }); }
  function avvia() { testata(); if (PAGINA === "pannello") return p_pannello(); ({ chat: p_chat, laboratorio: p_lab, memoria: p_memoria, cruscotto: p_cruscotto, grafo: p_grafo }[PAGINA] || p_chat)(); }
  window.addEventListener("hashchange", function () { if (PAGINA === "pannello") p_pannello(); });
  avvia();
})();
