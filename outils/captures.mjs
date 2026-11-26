// Captures de contrôle : node outils/captures.mjs <dossier> 0.3 1.2 4.5 … → <dossier>/qa/t*.jpg puis planche
// + liste des textes qui dépassent du cadre (vérif automatique).
import puppeteer from 'puppeteer-core';
import fs from 'fs';
import path from 'path';
import { execFileSync } from 'child_process';
const CHROME = process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const [dir, ...ts] = process.argv.slice(2);
const html = path.resolve(dir, 'video.html');
fs.rmSync(path.join(dir, 'qa'), { recursive: true, force: true }); fs.mkdirSync(path.join(dir, 'qa'));
const b = await puppeteer.launch({ executablePath: CHROME, headless: 'new', args: ['--allow-file-access-from-files', '--no-sandbox'] });
const p = await b.newPage();
await p.setViewport({ width: 1080, height: 1920 });
await p.goto('file://' + html, { waitUntil: 'networkidle0', timeout: 60000 });
// boucle d'attente manuelle : page.waitForFunction ne rend jamais la main ici (puppeteer-core + Node 26), alors que la page est prête
for (let k = 0; !(await p.evaluate(() => !!(window.ATOMIK && window.ATOMIK.tl))); k++) {
  if (k >= 120) throw new Error('page non prête après 60 s (window.ATOMIK absent)');
  await new Promise(r => setTimeout(r, 500));
}
await p.evaluate(() => document.body.classList.add('rec'));
for (const t of ts.map(Number)) {
  await p.evaluate(t => { window.ATOMIK.tl.time(t, false); if (window.ATOMIK.onFrame) window.ATOMIK.onFrame(t); }, t);
  await p.screenshot({ path: path.join(dir, 'qa', `t${t.toFixed(2).padStart(5, '0')}.jpg`), type: 'jpeg', quality: 70 });
  const hors = await p.evaluate(() => [...document.querySelectorAll('.kine .l, .stamp, .lieu .n, .lieu .d, .sondage .q, .sondage .o, .badge')]
    .filter(e => getComputedStyle(e.closest('.mo') || e).opacity > 0.5 && e.getBoundingClientRect().width > 0)
    .map(e => { const r = e.getBoundingClientRect(); return (r.left < 20 || r.right > 1060) ? `« ${e.textContent.trim().slice(0, 40)} » (${Math.round(r.left)}→${Math.round(r.right)})` : null; })
    .filter(Boolean));
  if (hors.length) console.log(`t=${t} DÉPASSE DU CADRE : ${hors.join(' ; ')}`);
}
await b.close();
console.log(execFileSync(process.env.PYTHON || 'python3', [path.join(path.dirname(new URL(import.meta.url).pathname), 'planche.py'), dir, 'qa']).toString().trim());
