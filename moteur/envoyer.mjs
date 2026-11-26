// Envoie la vidéo sur le stockage du SaaS (Vercel Blob) et affiche son lien public.
// Usage : FELMA_SAAS_TOKEN=felma_… node moteur/envoyer.mjs video.mp4
import { readFileSync, statSync } from "node:fs";
import { basename } from "node:path";
import { put } from "@vercel/blob/client";
const SAAS = process.env.FELMA_SAAS_URL ?? "https://felma-studio.vercel.app";
const f = process.argv[2];
const res = await fetch(`${SAAS}/api/instagram/upload`, {
  method: "POST", headers: { authorization: `Bearer ${process.env.FELMA_SAAS_TOKEN}`, "content-type": "application/json" },
  body: JSON.stringify({ fichier: basename(f) }),
});
const d = await res.json().catch(() => ({}));
if (!res.ok) { console.error(`Refus du SaaS (${res.status}) : ${d.error ?? "?"}`); process.exit(1); }
const blob = await put(d.pathname, readFileSync(f), { access: "public", token: d.clientToken, contentType: d.contentType, multipart: statSync(f).size > 20e6 });
console.log(blob.url);
