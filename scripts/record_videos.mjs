#!/usr/bin/env node
// Deterministic frame-by-frame video recording from the interactive page.
//
// Usage:
//   node scripts/record_videos.mjs [--modes SquatLift,Deadlift] [--view side]
//        [--fps 24] [--duration 5] [--width 1280] [--height 720]
//        [--out videos] [--chrome /path/to/chrome] [--keep-frames]
//
// How it works: serves the project folder over local HTTP, opens the page
// once in headless Chrome with ?clean=1 (UI hidden), then for each frame
// calls window.__recordSetTime(frame / fps) and captures a PNG screenshot
// via the DevTools Protocol. Finally ffmpeg encodes the PNG sequence to
// H.264 MP4. No dropped frames: time is stepped, not played in real time.
import { spawn, spawnSync } from 'node:child_process';
import { createServer } from 'node:http';
import { readFile, writeFile, mkdir, readdir, rm } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { extname, join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { homedir, tmpdir } from 'node:os';

const ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
const args = {};
for (let i = 2; i < process.argv.length; i += 2)
  args[process.argv[i].replace(/^--/, '')] = process.argv[i + 1] ?? '1';
const modes = (args.modes || 'SquatLift,Deadlift,WrongLift,SitToStand,GolfersLift').split(',');
const view = args.view || 'side';
const fps = Number(args.fps || 24);
const duration = Number(args.duration || 5);
const width = Number(args.width || 1280);
const height = Number(args.height || 720);
const outDir = args.out || join(ROOT, 'videos');
const frames = Math.round(fps * duration);

function findChrome() {
  if (args.chrome) return args.chrome;
  const candidates = [
    join(homedir(), '.cache/ms-playwright/chromium-1255/chrome-linux64/chrome'),
    '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser'];
  return candidates.find(p => existsSync(p)) || 'google-chrome';
}

// --- static file server for the project folder ---
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json',
  '.glb': 'model/gltf-binary', '.png': 'image/png', '.md': 'text/markdown' };
const server = createServer(async (req, res) => {
  try {
    const path = decodeURIComponent(new URL(req.url, 'http://x').pathname);
    const file = join(ROOT, path === '/' ? 'index.html' : path);
    const data = await readFile(file);
    res.writeHead(200, { 'Content-Type': MIME[extname(file)] || 'application/octet-stream' });
    res.end(data);
  } catch { res.writeHead(404); res.end('not found'); }
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const port = server.address().port;

// --- launch headless Chrome with DevTools Protocol ---
const chrome = spawn(findChrome(), [
  '--headless=new', '--no-sandbox', '--disable-gpu-sandbox',
  '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
  '--remote-debugging-port=0', `--window-size=${width},${height}`,
  `--user-data-dir=${join(tmpdir(), 'spine-record-chrome')}`, 'about:blank',
], { stdio: ['ignore', 'pipe', 'pipe'] });
const wsUrl = await new Promise((resolve, reject) => {
  let buf = '';
  chrome.stderr.on('data', d => {
    buf += d;
    const m = buf.match(/DevTools listening on (ws:\/\/\S+)/);
    if (m) resolve(m[1]);
  });
  setTimeout(() => reject(new Error('Chrome DevTools endpoint timeout')), 30000);
});

// Minimal CDP client over the browser websocket.
const ws = new WebSocket(wsUrl);
await new Promise(r => ws.addEventListener('open', r, { once: true }));
let msgId = 0;
const pending = new Map();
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
await cdp('Emulation.setDeviceMetricsOverride',
  { width, height, deviceScaleFactor: 1, mobile: false }, sessionId);

async function evaluate(expression) {
  const { result } = await cdp('Runtime.evaluate',
    { expression, returnByValue: true, awaitPromise: true }, sessionId);
  if (result.exceptionDetails) throw new Error(JSON.stringify(result.exceptionDetails));
  return result.result?.value;
}
const sleep = ms => new Promise(r => setTimeout(r, ms));

await mkdir(outDir, { recursive: true });
for (const mode of modes) {
  const url = `http://127.0.0.1:${port}/index.html?mode=${mode}&view=${view}&t=0&playing=0&clean=1`;
  console.log('NAVIGATE', url);
  await cdp('Page.navigate', { url }, sessionId);
  for (let i = 0; i < 100 && !(await evaluate('window.__recordReady === true')); i++)
    await sleep(200);
  console.log('READY', mode);
  const frameDir = join(outDir, `.frames-${mode}`);
  await mkdir(frameDir, { recursive: true });
  for (let f = 0; f < frames; f++) {
    await evaluate(`window.__recordSetTime(${f / fps})`);
    const { result } = await cdp('Page.captureScreenshot', { format: 'png' }, sessionId);
    if (f % 12 === 0) console.log('FRAME', mode, f, '/', frames);
    await writeFile(join(frameDir, `frame_${String(f).padStart(4, '0')}.png`),
      Buffer.from(result.data, 'base64'));
  }
  const outFile = join(outDir, `${mode}_${view}.mp4`);
  const ff = spawnSync('ffmpeg', ['-y', '-framerate', String(fps),
    '-i', join(frameDir, 'frame_%04d.png'),
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', outFile],
    { stdio: 'inherit' });
  if (ff.status !== 0) throw new Error(`ffmpeg failed for ${mode}`);
  console.log(`DONE ${outFile} (${frames} frames @ ${fps}fps)`);
  if (!args['keep-frames']) await rm(frameDir, { recursive: true, force: true });
}
ws.close();
chrome.kill();
server.close();
