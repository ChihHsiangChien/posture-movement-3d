#!/usr/bin/env node
// Record the BaseballPitch (OBP pilot) mode as a slow-motion MP4.
//
// Usage: node scripts/record_pitch.mjs [--out videos] [--keep-frames]
//
// The page timeline for BaseballPitch is 0-5 s (warped slow motion).
// This records 10 s at 24 fps, 1280x720: 0.5 s hold at the start,
// 9 s stepping page time 0 -> 5, 0.5 s hold at follow-through.
// Event subtitles and the OBP credit are burned in with ffmpeg drawtext.
import { spawn, spawnSync } from 'node:child_process';
import { createServer } from 'node:http';
import { readFile, writeFile, mkdir, rm } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { extname, join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { homedir, tmpdir } from 'node:os';

const ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
const args = {};
for (let i = 2; i < process.argv.length; i += 2)
  args[process.argv[i].replace(/^--/, '')] = process.argv[i + 1] ?? '1';
const fps = 24, width = 1280, height = 720;
const frames = fps * 10, hold = Math.round(fps * 0.5);
const outDir = args.out || join(ROOT, 'videos');
const outFile = join(outDir, 'BaseballPitch_OBP_2026-12-26.mp4');

function findChrome() {
  const candidates = [
    join(homedir(), '.cache/ms-playwright/chromium-1255/chrome-linux64/chrome'),
    '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser'];
  return candidates.find(p => existsSync(p)) || 'google-chrome';
}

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

const chrome = spawn(findChrome(), [
  '--headless=new', '--no-sandbox', '--disable-gpu-sandbox',
  '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
  '--remote-debugging-port=0', `--window-size=${width},${height}`,
  `--user-data-dir=${join(tmpdir(), 'pitch-record-chrome')}`, 'about:blank',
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
const url = `http://127.0.0.1:${port}/index.html?mode=BaseballPitch&view=side&t=0&playing=0&clean=1&fastRecord=1`;
console.log('NAVIGATE', url);
await cdp('Page.navigate', { url }, sessionId);
for (let i = 0; i < 150 && !(await evaluate('window.__recordReady === true')); i++)
  await sleep(200);
console.log('READY');
const frameDir = join(outDir, '.frames-BaseballPitch');
await mkdir(frameDir, { recursive: true });
for (let f = 0; f < frames; f++) {
  const u = Math.min(1, Math.max(0, (f - hold) / (frames - 2 * hold - 1)));
  // Canvas readback is far faster than CDP screenshots under
  // software GL; render + read in one task so the buffer is valid.
  const dataUrl = await evaluate(`(() => { window.__recordSetTime(${u * 5});
    return document.querySelector('canvas').toDataURL('image/jpeg', 0.92); })()`);
  if (f % 24 === 0) console.log('FRAME', f, '/', frames);
  await writeFile(join(frameDir, `frame_${String(f).padStart(4, '0')}.jpg`),
    Buffer.from(dataUrl.split(',')[1], 'base64'));
}
ws.close();
chrome.kill();
server.close();

// Event subtitles: video time = 0.5 + 9*u (u = warped timeline).
// Events u: pkh .35, fp .65, mer .80, br .88, end 1.
const FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc';
const label = (text, t0, t1) =>
  `drawtext=fontfile=${FONT}:text='${text}':fontsize=40:fontcolor=white:` +
  `box=1:boxcolor=black@0.45:boxborderw=14:x=(w-text_w)/2:y=h-96:` +
  `enable='between(t,${t0},${t1})'`;
const filters = [
  label('抬腿', 0, 3.2),
  label('抬腿最高點', 3.2, 4.1),
  label('跨步', 4.1, 5.9),
  label('跨步腳著地', 5.9, 6.8),
  label('肩外旋最大', 6.8, 8.0),
  label('出球', 8.0, 8.8),
  label('跟隨完成', 8.8, 10),
  `drawtext=fontfile=${FONT}:text='棒球投球（OBP 試作）90.4 mph':fontsize=34:` +
    `fontcolor=white:box=1:boxcolor=black@0.45:boxborderw=12:x=28:y=26:` +
    `enable='between(t,0,3)'`,
  `drawtext=fontfile=${FONT}:` +
    `text='資料：OpenBiomechanics Project（Driveline）CC BY-NC-SA 4.0':` +
    `fontsize=20:fontcolor=white@0.85:x=24:y=h-40`,
].join(',');
const ff = spawnSync('ffmpeg', ['-y', '-framerate', String(fps),
  '-i', join(frameDir, 'frame_%04d.jpg'),
  '-vf', filters,
  '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18',
  '-movflags', '+faststart', outFile], { stdio: 'inherit' });
if (ff.status !== 0) throw new Error('ffmpeg failed');
console.log(`DONE ${outFile} (${frames} frames @ ${fps}fps)`);
if (!args['keep-frames']) await rm(frameDir, { recursive: true, force: true });
