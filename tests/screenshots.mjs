// Screenshots from a real RAGFlow with the plugin, with Chrome without a window (DevTools protocol), without libraries. Usage: node screenshots.mjs
// First: chrome --headless=new --remote-debugging-port=9333 ; live_ragflow.py prepare
import { readFileSync, writeFileSync } from 'node:fs';
const RF = 'http://127.0.0.1:18180', EOS = 'http://127.0.0.1:18780', CDP = 'http://127.0.0.1:9333', OUT = new URL('../screenshots/', import.meta.url).pathname;
const secret = k => readFileSync(process.env.SECRETS, 'utf8').match(new RegExp('^' + k + '=(.*)$', 'm'))[1];
const state = JSON.parse(readFileSync(process.env.STATE, 'utf8'));
const pause = ms => new Promise(r => setTimeout(r, ms));
const login = await fetch(RF + '/api/v1/auth/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: 'eos-test@example.org', password: secret('TEST_PASSWORD') }) });
const user = (await login.json()).data, auth = login.headers.get('authorization');

const t = await (await fetch(CDP + '/json/new?about:blank', { method: 'PUT' })).json();
const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
let n = 0; const waits = new Map(), errors = [];
ws.onmessage = e => { const d = JSON.parse(e.data); if (d.id) waits.get(d.id)?.(d); else if (d.method === 'Runtime.exceptionThrown' || (d.method === 'Log.entryAdded' && d.params.entry.level === 'error')) errors.push(JSON.stringify(d.params).slice(0, 300)); };
const cdp = (method, params = {}) => new Promise(r => { const id = ++n; waits.set(id, d => r(d.result)); ws.send(JSON.stringify({ id, method, params })); });
const js = async x => (await cdp('Runtime.evaluate', { expression: x, returnByValue: true, awaitPromise: true })).result?.value;
const finche = async (x, s = 90) => { for (let i = 0; i < s * 4; i++) { if (await js(x)) return true; await pause(250); } console.log('NOT SEEN:', x); return false; };
const go = async u => { await cdp('Page.navigate', { url: u }); await pause(1500); };
const measure = (w, h) => cdp('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: false });
const photo = async name => { await pause(800); writeFileSync(OUT + name + '.png', Buffer.from((await cdp('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false })).data, 'base64')); console.log('photo', name); };
const write_out = async (sel, text) => { await js(`document.querySelector(${JSON.stringify(sel)}).focus()`); await cdp('Input.insertText', { text: text }); await pause(300); for (const type of ['keyDown', 'keyUp']) await cdp('Input.dispatchKeyEvent', { type, key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13, text: type === 'keyDown' ? '\r' : undefined }); };
await cdp('Page.enable'); await cdp('Runtime.enable'); await cdp('Log.enable'); await measure(1440, 2000);

// --- RAGFlow chat
await fetch(`${RF}/api/v1/chats/${state.chat}/sessions`, { method: 'DELETE', headers: { Authorization: auth, 'Content-Type': 'application/json' }, body: JSON.stringify({ delete_all: true }) });
await go(RF + '/login'); await js(`localStorage.setItem('Authorization', ${JSON.stringify(auth)}); localStorage.setItem('token', ${JSON.stringify(user.access_token)}); localStorage.setItem('userInfo', ${JSON.stringify(JSON.stringify({ name: 'eos-test', email: 'eos-test@example.org' }))}); localStorage.setItem('lng', 'en')`);
await go(RF + '/chat/' + state.chat); await finche(`!!document.querySelector('textarea')`); await pause(1500);
await write_out('textarea', 'What is the maximum working pressure of the Pump X200? zebra');
await finche(`document.body.innerText.includes('sentences confirmed by your documents')`, 120); await pause(3000); await photo('ragflow_chat_with_eos');
const images = `[...document.querySelectorAll('img')].filter(i => i.src.includes('/button.svg')).map(i => [i.alt, i.closest('a')?.href || '', i.naturalWidth])`;
const button_set = await js(images); console.log('buttons seen:', button_set.map(p => p[0]));
console.log('citations put in the report:', await js(`/\\[ID:|Fig\\. \\d/.test(document.body.innerText)`));
await js(`[...document.querySelectorAll('summary')].forEach(s => s.click())`); await photo('ragflow_chat_details');
const off = button_set.find(p => p[0].includes('Turn EOS off'))?.[1], panel = button_set.find(p => p[0].includes('Open the panel'))?.[1];
const regenerate = async () => {
  const p = await js(`(() => { const b = [...document.querySelectorAll('button')].filter(x => x.querySelector('svg.lucide-refresh-cw, svg.lucide-rotate-cw, svg.lucide-refresh-ccw, svg.lucide-rotate-ccw')); const e = b.at(-1); if (!e) return null; e.scrollIntoView(); const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()`);
  if (!p) { console.log('regenerate button not found:', await js(`[...document.querySelectorAll('button svg')].map(x => x.getAttribute('class')).join(' | ')`)); return false; }
  for (const type of ['mousePressed', 'mouseReleased']) await cdp('Input.dispatchMouseEvent', { type, x: p[0], y: p[1], button: 'left', clickCount: 1 });
  return true;
};
const choose = async (name, waiting, snapshot) => {
  const u = (await js(images)).filter(p => p[0].includes(name)).at(-1)?.[1]; if (!u) return console.log('button missing', name);
  const back = await js('location.href'); await go(u); if (name.includes('off')) await photo('choice_button'); await go(back);
  await finche(images + '.length > 0'); await pause(1500);
  if (await regenerate()) { await pause(1500); await finche(waiting, 120); await pause(2500); await photo(snapshot); }
};
await choose('Turn EOS off', `document.body.innerText.includes('nobody checked this answer')`, 'ragflow_chat_without_eos');
await choose('Turn EOS on', `document.body.innerText.includes('sentences confirmed by your documents')`, 'ragflow_chat_back_on');
await choose('Think deeper', `document.body.innerText.includes('read the sentences again')`, 'ragflow_chat_think_deeper');

// --- the pages of the plugin
await measure(1440, 1000);
for (const [p, name] of [['graph', 'eos_page_graph'], ['memory', 'eos_page_memory'], ['dashboard', 'eos_page_dashboard']]) { await go(EOS + '/ui/' + p); await pause(2500); await photo(name); }
if (panel) { await go(panel); await pause(2000); await photo('eos_page_panel'); }
await go(EOS + '/ui/lab'); await pause(1500); await js(`document.querySelector('.scene button')?.click()`); await pause(500); await js(`[...document.querySelectorAll('button.b')].find(b => /Check|Evaluate|Verify/i.test(b.textContent))?.click()`); await pause(5000); await photo('eos_page_lab');
await go(EOS + '/ui/chat'); await js(`localStorage.setItem('eos_mode', 'comparison')`); await go(EOS + '/ui/chat'); await photo('eos_page_chat_opening');
await write_out('textarea', 'How long does the warranty of the Pump X200 last? zebra'); await pause(12000); await photo('eos_page_chat_side_by_side');
ws.close(); console.log('console errors:', errors.filter(e => !/401|favicon/.test(e)).slice(0, 8));
