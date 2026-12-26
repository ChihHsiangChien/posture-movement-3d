#!/usr/bin/env node
// Record Running / CounterMovementJump (Pipelines) slow-motion MP4s.
// Usage: node scripts/record_run_jump.mjs --mode Running|CounterMovementJump
//        [--root <checkout dir>] [--out <dir>] [--keep-frames]
// Page timeline is 5 s warped (u = postureTime/5). Each video 10 s,
// 1280x720, 24 fps: hold, side view, front replay. Event subtitles
// and Pipelines CC BY 4.0 credit burned in with ffmpeg drawtext.
import { spawn, spawnSync } from 'node:child_process';
import { createServer } from 'node:http';
import { readFile, writeFile, mkdir, rm } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { extname, join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { homedir, tmpdir } from 'node:os';

const args = {};
for (let i = 2; i < process.argv.length; i += 2)
  args[process.argv[i].replace(/^--/, '')] = process.argv[i + 1] ?? '1';
const mode = args.mode || 'Running';
const ROOT = args.root || dirname(dirname(fileURLToPath(import.meta.url)));
const fps = 24, width = 1280, height = 720, frames = fps * 10;
const outDir = args.out || join(ROOT, 'videos');
const JOBS = {
  Running: {
    file: 'Running_Pipelines_2026-12-26.mp4',
    title: '跑步（Pipelines）4.32 m/s・步頻 160/min',
    credit: '資料：Pipelines Open Dataset（La Trobe 大學）CC BY 4.0',
    // [t0, t1, view, uFrom, uTo]
    segments: [[0, 0.5, 'side', 0, 0], [0.5, 7, 'side', 0, 1],
      [7, 10, 'front', 0, 0.5]],
    // event u per cycle: lstrike .02 lmid .10 ltoe .187 flight .23
    // rstrike .273 rmid .35 rtoe .437 flight .473; side t=.5+6.5u
    // (cycle2 +3.25 s), front t=7+6u.
    labels: [
      ['左腳著地', 0.63, 1.15], ['左腳支撐中期', 1.15, 1.72],
      ['左腳離地', 1.72, 2.0], ['騰空', 2.0, 2.27],
      ['右腳著地', 2.27, 2.78], ['右腳支撐中期', 2.78, 3.34],
      ['右腳離地', 3.34, 3.57], ['騰空', 3.57, 3.88],
      ['左腳著地', 3.88, 4.4], ['左腳支撐中期', 4.4, 4.97],
      ['左腳離地', 4.97, 5.25], ['騰空', 5.25, 5.52],
      ['右腳著地', 5.52, 6.03], ['右腳支撐中期', 6.03, 6.59],
      ['右腳離地', 6.59, 6.82], ['騰空', 6.82, 7],
      ['左腳著地', 7.12, 7.6], ['左腳支撐中期', 7.6, 8.12],
      ['左腳離地', 8.12, 8.38], ['騰空', 8.38, 8.64],
      ['右腳著地', 8.64, 9.1], ['右腳支撐中期', 9.1, 9.62],
      ['右腳離地', 9.62, 9.84], ['騰空', 9.84, 10]],
    views: [['側面（兩個步態週期）', 0.5, 7], ['正面（重播）', 7, 10]],
  },
  CounterMovementJump: {
    file: 'CounterMovementJump_Pipelines_2026-12-26.mp4',
    title: '反向跳 CMJ（Pipelines）跳高約 45 cm',
    credit: '資料：Pipelines Open Dataset（La Trobe 大學）CC BY 4.0',
    segments: [[0, 0.5, 'side', 0, 0], [0.5, 7.5, 'side', 0, 1],
      [7.5, 10, 'front', 0.38, 0.78]],
    // event u: bottom .28 takeoff .45 apex .58 land .68 absorb .82
    // side t=.5+7u; front t=7.5+6.25(u-.38)
    labels: [
      ['站立準備', 0, 1.2], ['下蹲蓄力', 1.2, 2.46],
      ['下蹲最低點', 2.46, 3.1], ['伸展起跳', 3.1, 3.65],
      ['離地起跳', 3.65, 4.1], ['騰空上升', 4.1, 4.56],
      ['最高點', 4.56, 4.95], ['下落', 4.95, 5.26],
      ['落地', 5.26, 5.8], ['落地吸收', 5.8, 6.24],
      ['吸收最低點', 6.24, 6.7], ['回復站立', 6.7, 7.5],
      ['離地起跳', 7.94, 8.35], ['最高點', 8.75, 9.1],
      ['落地', 9.38, 10]],
    views: [['側面（全程）', 0.5, 7.5], ['正面（起跳落地重播）', 7.5, 10]],
  },
  Walking: {
    file: 'Walking_VanCriekinge_2026-12-26.mp4',
    title: '步行（Van Criekinge）1.20 m/s・步頻 110/min',
    credit: '資料：Van Criekinge 全身步態資料集 CC0',
    segments: [[0, 0.5, 'side', 0, 0], [0.5, 7, 'side', 0, 1],
      [7, 10, 'front', 0, 0.5]],
    // event u per cycle: lstrike 0 rtoe .069 lmid .156 rstrike .294
    // ltoe .312 rmid .427; side t=.5+6.5u (cycle2 +3.25), front t=7+6u
    labels: [
      ['左腳跟著地・雙支撐期', 0.5, 0.95], ['右腳尖離地・左腳單支撐期', 0.95, 1.51],
      ['左腳支撐中期', 1.51, 2.41], ['右腳跟著地・雙支撐期', 2.41, 2.53],
      ['左腳尖離地・右腳單支撐期', 2.53, 3.28], ['右腳支撐中期', 3.28, 3.75],
      ['左腳跟著地・雙支撐期', 3.75, 4.2], ['右腳尖離地・左腳單支撐期', 4.2, 4.76],
      ['左腳支撐中期', 4.76, 5.66], ['右腳跟著地・雙支撐期', 5.66, 5.78],
      ['左腳尖離地・右腳單支撐期', 5.78, 6.53], ['右腳支撐中期', 6.53, 7],
      ['左腳跟著地・雙支撐期', 7, 7.41], ['右腳尖離地・單支撐期', 7.41, 7.94],
      ['左腳支撐中期', 7.94, 8.76], ['右腳跟著地・雙支撐期', 8.76, 8.87],
      ['左腳尖離地・單支撐期', 8.87, 9.56], ['右腳支撐中期', 9.56, 10]],
    views: [['側面（兩個步態週期）', 0.5, 7], ['正面（重播）', 7, 10]],
    ending: '步行無騰空期・跑步無雙支撐期',
  },
};
const job = JOBS[mode];
if (!job) throw new Error('unknown mode ' + mode);
const outFile = join(outDir, job.file);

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
  `--user-data-dir=${join(tmpdir(), 'runjump-record-' + mode)}`, 'about:blank',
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
const url = `http://127.0.0.1:${port}/index.html?mode=${mode}&view=side&t=0&playing=0&clean=1&fastRecord=1`;
console.log('NAVIGATE', url);
await cdp('Page.navigate', { url }, sessionId);
for (let i = 0; i < 150 && !(await evaluate('window.__recordReady === true')); i++)
  await sleep(200);
console.log('READY');
const frameDir = join(outDir, '.frames-' + mode);
await mkdir(frameDir, { recursive: true });
const VIEWS = { // mirror PITCH_VIEWS in index.html
  side: [[3.6, 1.1, 0.35], [0, 0.95, 0.15]],
  front: [[0, 1.15, 3.8], [0, 0.95, 0.15]],
};
let curView = null;
for (let f = 0; f < frames; f++) {
  const t = f / fps;
  const seg = job.segments.find(sg => t >= sg[0] && t < sg[1]) || job.segments.at(-1);
  const fSeg = (t - seg[0]) / (seg[1] - seg[0]);
  const u = seg[3] + (seg[4] - seg[3]) * Math.min(1, Math.max(0, fSeg));
  const viewJs = seg[2] !== curView
    ? `window.__setCamera(${JSON.stringify(VIEWS[seg[2]][0])}, ${JSON.stringify(VIEWS[seg[2]][1])});`
    : '';
  curView = seg[2];
  const dataUrl = await evaluate(`(() => { ${viewJs} window.__recordSetTime(${u * 5});
    return document.querySelector('canvas').toDataURL('image/jpeg', 0.92); })()`);
  if (f % 24 === 0) console.log('FRAME', f, '/', frames);
  await writeFile(join(frameDir, `frame_${String(f).padStart(4, '0')}.jpg`),
    Buffer.from(dataUrl.split(',')[1], 'base64'));
}
ws.close();
chrome.kill();
server.close();

const FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc';
const label = (text, t0, t1) =>
  `drawtext=fontfile=${FONT}:text='${text}':fontsize=40:fontcolor=white:` +
  `box=1:boxcolor=black@0.45:boxborderw=14:x=(w-text_w)/2:y=h-96:` +
  `enable='between(t,${t0},${t1})'`;
const viewLabel = (text, t0, t1) =>
  `drawtext=fontfile=${FONT}:text='${text}':fontsize=32:fontcolor=white:` +
  `box=1:boxcolor=black@0.45:boxborderw=12:x=28:y=26:` +
  `enable='between(t,${t0},${t1})'`;
const filters = [
  ...job.labels.map(([text, t0, t1]) => label(text, t0, t1)),
  ...job.views.map(([text, t0, t1]) => viewLabel(text, t0, t1)),
  `drawtext=fontfile=${FONT}:text='${job.title}':fontsize=34:` +
    `fontcolor=white:box=1:boxcolor=black@0.45:boxborderw=12:x=28:y=82:` +
    `enable='between(t,0,3)'`,
  `drawtext=fontfile=${FONT}:` +
    `text='${job.credit}':` +
    `fontsize=20:fontcolor=white@0.85:x=24:y=h-40`,
  ...(job.ending ? [`drawtext=fontfile=${FONT}:text='${job.ending}':fontsize=38:` +
    `fontcolor=white:box=1:boxcolor=black@0.5:boxborderw=14:x=(w-text_w)/2:y=40:` +
    `enable='between(t,8.5,10)'`] : []),
].join(',');
const ff = spawnSync('ffmpeg', ['-y', '-framerate', String(fps),
  '-i', join(frameDir, 'frame_%04d.jpg'),
  '-vf', filters,
  '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18',
  '-movflags', '+faststart', outFile], { stdio: 'inherit' });
if (ff.status !== 0) throw new Error('ffmpeg failed');
console.log(`DONE ${outFile} (${frames} frames @ ${fps}fps)`);
if (!args['keep-frames']) await rm(frameDir, { recursive: true, force: true });
