// Schermate da un RAGFlow vero con la plugin, con Chrome senza finestra (protocollo DevTools), senza librerie. Uso: node schermate.mjs
// Prima: chrome --headless=new --remote-debugging-port=9333 ; prova_ragflow.py prepara
import { readFileSync, writeFileSync } from 'node:fs';
const RF = 'http://127.0.0.1:18180', EOS = 'http://127.0.0.1:18780', CDP = 'http://127.0.0.1:9333', OUT = new URL('../screenshots/', import.meta.url).pathname;
const segreto = k => readFileSync(process.env.SEGRETI, 'utf8').match(new RegExp('^' + k + '=(.*)$', 'm'))[1];
const stato = JSON.parse(readFileSync(process.env.STATO, 'utf8'));
const pausa = ms => new Promise(r => setTimeout(r, ms));
const login = await fetch(RF + '/api/v1/auth/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: 'eos-test@example.org', password: segreto('TEST_PASSWORD') }) });
const utente = (await login.json()).data, auth = login.headers.get('authorization');

const t = await (await fetch(CDP + '/json/new?about:blank', { method: 'PUT' })).json();
const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
let n = 0; const attese = new Map(), errori = [];
ws.onmessage = e => { const d = JSON.parse(e.data); if (d.id) attese.get(d.id)?.(d); else if (d.method === 'Runtime.exceptionThrown' || (d.method === 'Log.entryAdded' && d.params.entry.level === 'error')) errori.push(JSON.stringify(d.params).slice(0, 300)); };
const cdp = (method, params = {}) => new Promise(r => { const id = ++n; attese.set(id, d => r(d.result)); ws.send(JSON.stringify({ id, method, params })); });
const js = async x => (await cdp('Runtime.evaluate', { expression: x, returnByValue: true, awaitPromise: true })).result?.value;
const finche = async (x, s = 90) => { for (let i = 0; i < s * 4; i++) { if (await js(x)) return true; await pausa(250); } console.log('NON VISTO:', x); return false; };
const vai = async u => { await cdp('Page.navigate', { url: u }); await pausa(1500); };
const misura = (w, h) => cdp('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: false });
const foto = async nome => { await pausa(800); writeFileSync(OUT + nome + '.png', Buffer.from((await cdp('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false })).data, 'base64')); console.log('foto', nome); };
const scrivi = async (sel, testo) => { await js(`document.querySelector(${JSON.stringify(sel)}).focus()`); await cdp('Input.insertText', { text: testo }); await pausa(300); for (const type of ['keyDown', 'keyUp']) await cdp('Input.dispatchKeyEvent', { type, key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13, text: type === 'keyDown' ? '\r' : undefined }); };
await cdp('Page.enable'); await cdp('Runtime.enable'); await cdp('Log.enable'); await misura(1440, 2000);

// --- chat di RAGFlow
await fetch(`${RF}/api/v1/chats/${stato.chat}/sessions`, { method: 'DELETE', headers: { Authorization: auth, 'Content-Type': 'application/json' }, body: JSON.stringify({ delete_all: true }) });
await vai(RF + '/login'); await js(`localStorage.setItem('Authorization', ${JSON.stringify(auth)}); localStorage.setItem('token', ${JSON.stringify(utente.access_token)}); localStorage.setItem('userInfo', ${JSON.stringify(JSON.stringify({ name: 'eos-test', email: 'eos-test@example.org' }))}); localStorage.setItem('lng', 'en')`);
await vai(RF + '/chat/' + stato.chat); await finche(`!!document.querySelector('textarea')`); await pausa(1500);
await scrivi('textarea', 'What is the maximum working pressure of the Pump X200? zebra');
await finche(`document.body.innerText.includes('sentences confirmed by your documents')`, 120); await pausa(3000); await foto('ragflow_chat_con_eos');
const immagini = `[...document.querySelectorAll('img')].filter(i => i.src.includes('/pulsante.svg')).map(i => [i.alt, i.closest('a')?.href || '', i.naturalWidth])`;
const pulsanti = await js(immagini); console.log('pulsanti visti:', pulsanti.map(p => p[0]));
console.log('citazioni infilate nel rapporto:', await js(`/\\[ID:|Fig\\. \\d/.test(document.body.innerText)`));
await js(`[...document.querySelectorAll('summary')].forEach(s => s.click())`); await foto('ragflow_chat_dettagli');
const off = pulsanti.find(p => p[0].includes('Turn EOS off'))?.[1], pannello = pulsanti.find(p => p[0].includes('Open the panel'))?.[1];
const rigenera = async () => {
  const p = await js(`(() => { const b = [...document.querySelectorAll('button')].filter(x => x.querySelector('svg.lucide-refresh-cw, svg.lucide-rotate-cw, svg.lucide-refresh-ccw, svg.lucide-rotate-ccw')); const e = b.at(-1); if (!e) return null; e.scrollIntoView(); const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()`);
  if (!p) { console.log('pulsante rigenera non trovato:', await js(`[...document.querySelectorAll('button svg')].map(x => x.getAttribute('class')).join(' | ')`)); return false; }
  for (const type of ['mousePressed', 'mouseReleased']) await cdp('Input.dispatchMouseEvent', { type, x: p[0], y: p[1], button: 'left', clickCount: 1 });
  return true;
};
const scegli = async (nome, attesa, foto_) => {
  const u = (await js(immagini)).filter(p => p[0].includes(nome)).at(-1)?.[1]; if (!u) return console.log('manca il pulsante', nome);
  const indietro = await js('location.href'); await vai(u); if (nome.includes('off')) await foto('pulsante_scelta'); await vai(indietro);
  await finche(immagini + '.length > 0'); await pausa(1500);
  if (await rigenera()) { await pausa(1500); await finche(attesa, 120); await pausa(2500); await foto(foto_); }
};
await scegli('Turn EOS off', `document.body.innerText.includes('nobody checked this answer')`, 'ragflow_chat_senza_eos');
await scegli('Turn EOS on', `document.body.innerText.includes('sentences confirmed by your documents')`, 'ragflow_chat_riacceso');
await scegli('Think deeper', `document.body.innerText.includes('read the sentences again')`, 'ragflow_chat_think_deeper');

// --- le pagine della plugin
await misura(1440, 1000);
for (const [p, nome] of [['grafo', 'eos_pagina_grafo'], ['memoria', 'eos_pagina_memoria'], ['cruscotto', 'eos_pagina_cruscotto']]) { await vai(EOS + '/ui/' + p); await pausa(2500); await foto(nome); }
if (pannello) { await vai(pannello); await pausa(2000); await foto('eos_pagina_pannello'); }
await vai(EOS + '/ui/laboratorio'); await pausa(1500); await js(`document.querySelector('.scena button')?.click()`); await pausa(500); await js(`[...document.querySelectorAll('button.b')].find(b => /Check|Evaluate|Verify/i.test(b.textContent))?.click()`); await pausa(5000); await foto('eos_pagina_laboratorio');
await vai(EOS + '/ui/chat'); await js(`localStorage.setItem('eos_modo', 'confronto')`); await vai(EOS + '/ui/chat'); await foto('eos_pagina_chat_apertura');
await scrivi('textarea', 'How long does the warranty of the Pump X200 last? zebra'); await pausa(12000); await foto('eos_pagina_chat_affiancate');
ws.close(); console.log('errori console:', errori.filter(e => !/401|favicon/.test(e)).slice(0, 8));
