#!/usr/bin/env node
// AutoGrip prototype driver: loads autogrip-test.html in headless Chrome,
// runs the solver for every grip, dumps measurements to
// renders/autogrip_results.json and captures multi-angle screenshots.
// Usage: node scripts/autogrip_shots.mjs [--stats-only]
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { extname, join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { homedir, tmpdir } from 'node:os';

const ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
const statsOnly = process.argv.includes('--stats-only');
const W = 1000, H = 900;
const chromePath = [
  join(homedir(), '.cache/ms-playwright/chromium-1255/chrome-linux64/chrome'),
  '/usr/bin/google-chrome', '/usr/bin/chromium',
].find(p => existsSync(p));

const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json',
  '.glb': 'model/gltf-binary', '.png': 'image/png', '.md': 'text/markdown' };
const server = createServer(async (req, res) => {
  try {
    const path = decodeURIComponent(new URL(req.url, 'http://x').pathname);
    const data = await readFile(join(ROOT, path === '/' ? 'index.html' : path));
    res.writeHead(200, { 'Content-Type': MIME[extname(path)] || 'application/octet-stream' });
    res.end(data);
  } catch { res.writeHead(404); res.end('not found'); }
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const port = server.address().port;

const chrome = spawn(chromePath, [
  '--headless=new', '--no-sandbox', '--disable-gpu-sandbox',
  '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
  '--remote-debugging-port=0', `--window-size=${W},${H}`,
  `--user-data-dir=${join(tmpdir(), 'autogrip-chrome')}`, 'about:blank',
], { stdio: ['ignore', 'pipe', 'pipe'] });
const wsUrl = await new Promise((resolve, reject) => {
  let buf = '';
  chrome.stderr.on('data', d => { buf += d; const m = buf.match(/DevTools listening on (ws:\/\/\S+)/); if (m) resolve(m[1]); });
  setTimeout(() => reject(new Error('DevTools timeout')), 90000);
});
const ws = new WebSocket(wsUrl);
await new Promise(r => ws.addEventListener('open', r, { once: true }));
let msgId = 0; const pending = new Map();
ws.addEventListener('message', e => {
  const msg = JSON.parse(e.data);
  if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); }
});
function cdp(method, params = {}, sessionId) {
  const id = ++msgId;
  ws.send(JSON.stringify({ id, method, params, ...(sessionId ? { sessionId } : {}) }));
  return new Promise(r => pending.set(id, r));
}
const { result: { targetId } } = await cdp('Target.createTarget', { url: 'about:blank' });
const { result: { sessionId } } = await cdp('Target.attachToTarget', { targetId, flatten: true });
await cdp('Page.enable', {}, sessionId);
await cdp('Runtime.enable', {}, sessionId);
const errors = [];
ws.addEventListener('message', e => {
  const m = JSON.parse(e.data);
  if (m.method === 'Runtime.exceptionThrown' && m.sessionId === sessionId)
    errors.push(m.params.exceptionDetails?.exception?.description || 'exception');
  if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error' && m.sessionId === sessionId)
    errors.push(m.params.args?.map(a => a.value || a.description).join(' '));
});
async function evaluate(expression) {
  const { result } = await cdp('Runtime.evaluate',
    { expression, returnByValue: true, awaitPromise: true }, sessionId);
  if (result.exceptionDetails) throw new Error(JSON.stringify(result.exceptionDetails).slice(0, 500));
  return result.result?.value;
}
const sleep = ms => new Promise(r => setTimeout(r, ms));

await cdp('Page.navigate', { url: `http://127.0.0.1:${port}/autogrip-test.html` }, sessionId);
for (let i = 0; i < 100 && !(await evaluate('window.__ready === true').catch(() => false)); i++) await sleep(200);
console.log('READY');
console.log('INITIAL_PEN_MM', JSON.stringify(await evaluate('window.__initialPen')));
console.log('HANDSTATS', JSON.stringify(await evaluate('window.__handStats()'), null, 1));

const grips = ['kettlebell', 'rod', 'bottle', 'ball', 'boxedge'];
const views = ['palmar', 'dorsal', 'side', 'panorama'];
const all = {};
await mkdir(join(ROOT, 'renders'), { recursive: true });
for (const g of grips) {
  await evaluate(`window.__setGrip('${g}')`);
  const res = await evaluate('window.__results()');
  all[g] = res.results;
  console.log('GRIP', g, JSON.stringify(res.results));
  if (!statsOnly) for (const v of views) {
    await evaluate(`window.__setView('${v}')`);
    await sleep(120);
    const { result } = await cdp('Page.captureScreenshot', { format: 'png' }, sessionId);
    await writeFile(join(ROOT, 'renders', `autogrip_${g}_${v}.png`), Buffer.from(result.data, 'base64'));
    console.log('SHOT', g, v);
  }
}
// legacy comparison on kettlebell
await evaluate(`window.__setGrip('kettlebell', 80)`);
all.kettlebell_legacy80 = (await evaluate('window.__results()')).results;
console.log('LEGACY80', JSON.stringify(all.kettlebell_legacy80));
if (!statsOnly) for (const v of ['palmar', 'side']) {
  await evaluate(`window.__setView('${v}')`);
  await sleep(120);
  const { result } = await cdp('Page.captureScreenshot', { format: 'png' }, sessionId);
  await writeFile(join(ROOT, 'renders', `autogrip_kettlebell_legacy80_${v}.png`), Buffer.from(result.data, 'base64'));
  console.log('SHOT legacy80', v);
}
await writeFile(join(ROOT, 'renders', 'autogrip_results.json'), JSON.stringify(all, null, 1));
console.log('PAGE_ERRORS', JSON.stringify(errors));
ws.close(); chrome.kill(); server.close();
