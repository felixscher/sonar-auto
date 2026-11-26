"""Planche contact étiquetée (à regarder avec Read) : python outils/planche.py <dossier> [photos|qa]"""
import glob, os, sys
from PIL import Image, ImageDraw
D, sous = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "photos")
fs = sorted(glob.glob(f"{D}/{sous}/*.jpg"))
if not fs:
    sys.exit("aucune image")
W, H, col = (270, 480, 6) if sous == "qa" else (300, 220, 5)
rows = (len(fs) + col - 1) // col
img = Image.new("RGB", (col * W, rows * (H + 28)), "white")
d = ImageDraw.Draw(img)
for k, f in enumerate(fs):
    im = Image.open(f).convert("RGB")
    im.thumbnail((W - 6, H - 6))
    x, y = (k % col) * W, (k // col) * (H + 28)
    img.paste(im, (x + 3, y + 3))
    d.text((x + 4, y + H + 4), os.path.basename(f)[:-4], fill="black")
out = f"{D}/planche-{sous}.jpg"
img.save(out, quality=80)
print(out)
