// Export MP4 image par image (sans OBS, sans saccade, son parfaitement calé).
// Usage : node rendu.mjs <fichier.html> <sortie.mp4> [--fps 60] [--muet]
// Son : window.ATOMIK.audio (pré-rendu) OU window.ATOMIK.audioFile (chemin d'un .wav relatif au HTML). --muet = sans son.
// Contrat : window.ATOMIK = { tl, duration, audio: { data:[Float32Array L, Float32Array R], sr } }
import puppeteer from 'puppeteer-core';
import fs from 'fs';
import path from 'path';
import os from 'os';
import { spawn } from 'child_process';

const CHROME = process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const PAYSAGE = process.argv.includes('--paysage'); // --paysage = 1920x1080
const W = PAYSAGE ? 1920 : 1080, H = PAYSAGE ? 1080 : 1920;
const args = process.argv.slice(2);
const html = path.resolve(args[0]);
const sortie = path.resolve(args[1] || html.replace(/\.html$/, '.mp4'));
const fps = parseInt(args[args.indexOf('--fps') + 1]) || 60;
const muet = args.includes('--muet');

const browser = await puppeteer.launch({ executablePath: CHROME, headless: 'new',
  args: ['--allow-file-access-from-files', '--hide-scrollbars', '--no-sandbox', '--autoplay-policy=no-user-gesture-required'] });
const page = await browser.newPage();
await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
page.on('pageerror', e => console.error('Erreur JS :', e.message));
await page.goto('file://' + html, { waitUntil: 'networkidle0', timeout: 60000 });
await page.waitForFunction(() => window.ATOMIK && window.ATOMIK.tl && (window.ATOMIK.audio || window.ATOMIK.audioFile), { timeout: 120000 });
await page.evaluate(() => document.body.classList.add('rec'));
const dur = await page.evaluate(() => window.ATOMIK.duration);

// Audio → WAV 16 bits stéréo
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'atomik-'));
let wav = path.join(tmp, 'son.wav');
const audioFile = await page.evaluate(() => window.ATOMIK.audioFile || null);
if (audioFile) wav = path.resolve(path.dirname(html), audioFile);
else {
const { L, R, sr } = await page.evaluate(() => { const a = window.ATOMIK.audio; return { L: Array.from(a.data[0]), R: Array.from(a.data[1]), sr: a.sr }; });
const n = L.length, buf = Buffer.alloc(44 + n * 4);
buf.write('RIFF', 0); buf.writeUInt32LE(36 + n * 4, 4); buf.write('WAVE', 8); buf.write('fmt ', 12);
buf.writeUInt32LE(16, 16); buf.writeUInt16LE(1, 20); buf.writeUInt16LE(2, 22); buf.writeUInt32LE(sr, 24);
buf.writeUInt32LE(sr * 4, 28); buf.writeUInt16LE(4, 32); buf.writeUInt16LE(16, 34); buf.write('data', 36); buf.writeUInt32LE(n * 4, 40);
for (let i = 0; i < n; i++) {
  buf.writeInt16LE(Math.max(-32768, Math.min(32767, Math.round(L[i] * 32767))), 44 + i * 4);
  buf.writeInt16LE(Math.max(-32768, Math.min(32767, Math.round(R[i] * 32767))), 46 + i * 4);
}
fs.writeFileSync(wav, buf);
}

// Images → ffmpeg
const total = Math.round(dur * fps);
const ffArgs = ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-'];
if (!muet) ffArgs.push('-i', wav);
ffArgs.push('-c:v', 'libx264', '-preset', 'medium', '-b:v', '5M', '-maxrate', '6M', '-bufsize', '10M', '-pix_fmt', 'yuv420p', '-profile:v', 'high');
if (!muet) ffArgs.push('-c:a', 'aac', '-b:a', '160k', '-shortest');
ffArgs.push('-movflags', '+faststart', sortie);
const ff = spawn('ffmpeg', ffArgs, { stdio: ['pipe', 'inherit', 'inherit'] });
for (let i = 0; i < total; i++) {
  await page.evaluate(t => { window.ATOMIK.tl.time(t, false); if (window.ATOMIK.onFrame) window.ATOMIK.onFrame(t); }, i / fps);
  const img = await page.screenshot({ type: 'jpeg', quality: 95 });
  if (!ff.stdin.write(img)) await new Promise(r => ff.stdin.once('drain', r));
  if (i % fps === 0) process.stdout.write(`\r${Math.round(i / total * 100)} %`);
}
ff.stdin.end();
await new Promise(r => ff.on('close', r));
await browser.close();
fs.rmSync(tmp, { recursive: true, force: true });
console.log(`\rTerminé : ${sortie}`);
