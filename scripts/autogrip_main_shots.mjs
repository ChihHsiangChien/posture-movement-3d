#!/usr/bin/env node
// Main-program verification driver for the AutoGrip stage-2 work:
// finger-slider regression (0/80/100 + fingerprint stability),
// built-in SquatLift / Deadlift hand close-ups, AutoGrip runs in
// Deadlift (kettlebell, both hands), SquatLift (box hook, both
// hands incl. LEFT hand) and GolfersLift (right hand), and the
// custom-action keyframe grip switching path.
// Usage: node scripts/autogrip_main_shots.mjs
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { extname, join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { homedir, tmpdir } from 'node:os';

const ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
const W = 1100, H = 950;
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
  `--user-data-dir=${join(tmpdir(), 'autogrip-main-chrome-' + process.pid)}`, 'about:blank',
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
  if (result.exceptionDetails) throw new Error(JSON.stringify(result.exceptionDetails).slice(0, 600));
  return result.result?.value;
}
const sleep = ms => new Promise(r => setTimeout(r, ms));
await mkdir(join(ROOT, 'renders'), { recursive: true });
async function shot(name) {
  await sleep(150);
  const { result } = await cdp('Page.captureScreenshot', { format: 'png' }, sessionId);
  await writeFile(join(ROOT, 'renders', name), Buffer.from(result.data, 'base64'));
  console.log('SHOT', name);
}
const FRAME = `
  window.__frame = (getPos, dist, dir) => {
    const A = window.__agShot;
    const p = getPos();
    const len = Math.hypot(...dir);
    A.controls.target.set(p[0], p[1], p[2]);
    A.camera.position.set(p[0] + dir[0] / len * dist, p[1] + dir[1] / len * dist, p[2] + dir[2] / len * dist);
    A.controls.update();
  };
  window.__handPos = side => {
    const m = window.__agShot.handMeshes[side].mesh.matrixWorld.elements;
    return [m[12], m[13], m[14]];
  };
  window.__pelvisPos = () => {
    const a = window.__handPos('L'), b = window.__handPos('R');
    return [(a[0] + b[0]) / 2, Math.max(a[1], b[1]) + 0.55, (a[2] + b[2]) / 2];
  };
`;

await cdp('Page.navigate', { url: `http://127.0.0.1:${port}/index.html` }, sessionId);
for (let i = 0; i < 150 && !(await evaluate('!!window.__agShot?.ready()').catch(() => false)); i++) await sleep(200);
console.log('READY');
await evaluate(FRAME);
await evaluate('window.__agShot.pauseAll()');

// ---- Regression: finger sliders in StandPose ----
await evaluate(`window.__agShot.clickMode('StandPose')`);
await sleep(400);
const fp0 = await evaluate('window.__agShot.poseFingerprint()');
await evaluate(`window.__frame(() => window.__handPos('R'), 0.34, [0.55, 0.3, 0.85])`);
await shot('main_finger_R_0.png');
await evaluate(`window.__agShot.setFinger(80, 'R')`);
await sleep(200);
const fp80a = await evaluate('window.__agShot.poseFingerprint()');
await shot('main_finger_R_80.png');
await evaluate(`window.__agShot.setFinger(100, 'R')`);
await sleep(200);
await shot('main_finger_R_100.png');
await evaluate(`window.__agShot.setFinger(80, 'R')`);
await sleep(200);
const fp80b = await evaluate('window.__agShot.poseFingerprint()');
await evaluate(`window.__agShot.setFinger(0, 'R')`);
await sleep(200);
const fpBack = await evaluate('window.__agShot.poseFingerprint()');
console.log('FINGERPRINT finger80 stable:', fp80a === fp80b, '; back-to-0 restored:', fpBack === fp0);
await evaluate(`window.__agShot.setFinger(80, 'L')`);
await evaluate(`window.__frame(() => window.__handPos('L'), 0.34, [-0.55, 0.3, 0.85])`);
await shot('main_finger_L_80.png');
await evaluate(`window.__agShot.setFinger(0, 'L')`);

// ---- Regression + AutoGrip: SquatLift box ----
await evaluate(`window.__agShot.clickMode('SquatLift')`);
await evaluate(`window.__agShot.setTime(4.9)`);
await sleep(350);
await evaluate(`window.__frame(() => window.__pelvisPos(), 2.4, [1.4, 0.7, 2.2])`);
await shot('main_squatlift_full.png');
await evaluate(`window.__frame(() => window.__handPos('L'), 0.30, [-0.7, 0.35, 0.8])`);
await shot('main_squatlift_handL_before.png');
await evaluate(`window.__agShot.runAutoGrip()`);
console.log('SQUATLIFT_AG', await evaluate('window.__agShot.agStatus()'));
console.log('SQUATLIFT_STATE', JSON.stringify(await evaluate(`(() => {
  const s = window.__agShot.autoGripState;
  const pick = x => x ? { gripType: x.gripType, metrics: x.metrics } : null;
  return { L: pick(s.L), R: pick(s.R) }; })()`)));
await evaluate(`window.__frame(() => window.__pelvisPos(), 2.4, [1.4, 0.7, 2.2])`);
await shot('main_squatlift_ag_full.png');
await evaluate(`window.__frame(() => window.__handPos('L'), 0.30, [-0.7, 0.35, 0.8])`);
await shot('main_squatlift_ag_handL.png');
await evaluate(`window.__frame(() => window.__handPos('R'), 0.30, [0.7, 0.35, 0.8])`);
await shot('main_squatlift_ag_handR.png');

// ---- Regression + AutoGrip: Deadlift kettlebell ----
await evaluate(`window.__agShot.clickMode('Deadlift')`);
await evaluate(`window.__agShot.setTime(4.9)`);
await sleep(350);
await evaluate(`window.__frame(() => window.__handPos('R'), 0.32, [0.75, 0.3, 0.7])`);
await shot('main_deadlift_handR_before.png');
await evaluate(`window.__agShot.runAutoGrip()`);
console.log('DEADLIFT_AG', await evaluate('window.__agShot.agStatus()'));
await evaluate(`window.__frame(() => window.__pelvisPos(), 2.4, [1.4, 0.7, 2.2])`);
await shot('main_deadlift_ag_full.png');
await evaluate(`window.__frame(() => window.__handPos('R'), 0.32, [0.75, 0.3, 0.7])`);
await shot('main_deadlift_ag_handR.png');
await evaluate(`window.__frame(() => window.__handPos('L'), 0.32, [-0.75, 0.3, 0.7])`);
await shot('main_deadlift_ag_handL.png');
// capturePose must carry the grips (keyframe recording path)
console.log('CAPTURE_FINGERGRIP', JSON.stringify(await evaluate(`(() => {
  const p = window.__agShot.capturePose();
  return { L: !!p.fingerGrip?.L, R: !!p.fingerGrip?.R,
    Rgrip: p.fingerGrip?.R?.gripType }; })()`)));

// ---- GolfersLift: right hand only ----
await evaluate(`window.__agShot.clickMode('GolfersLift')`);
await evaluate(`window.__agShot.setTime(4.9)`);
await sleep(350);
await evaluate(`window.__agShot.runAutoGrip()`);
console.log('GOLFERS_AG', await evaluate('window.__agShot.agStatus()'));
await evaluate(`window.__frame(() => window.__handPos('R'), 0.32, [0.75, 0.3, 0.7])`);
await shot('main_golfers_ag_handR.png');

// ---- Custom keyframe grip switching (applyCustomPose path) ----
console.log('KF_SWITCH', JSON.stringify(await evaluate(`(() => {
  const A = window.__agShot;
  A.clearAutoGrip();
  const p0 = A.capturePose();
  A.setGripStateForTest('R', { pose: { angles: [[0,10,20,30],[0,20,30,20],[0,20,30,20],[0,20,30,20],[0,15,25,15]], thumbTilt: 0.8 },
    gripType: 'wrap', propId: 'test', metrics: null });
  const p1 = A.capturePose();
  const act = { id: 'agtest', name: 'agtest', props: [], keyframes: [{ time: 0, pose: p0 }, { time: 5, pose: p1 }] };
  A.applyCustomPose(act, 0);
  const at0 = A.autoGripState.R;
  A.applyCustomPose(act, 5);
  const at5 = A.autoGripState.R;
  A.clearAutoGrip();
  return { p0grip: p0.fingerGrip?.R ?? null, p1grip: p1.fingerGrip?.R?.gripType ?? null,
    at0, at5tilt: at5?.pose?.thumbTilt ?? null };
})()`)));

console.log('PAGE_ERRORS', JSON.stringify(errors));
ws.close(); chrome.kill(); server.close();
