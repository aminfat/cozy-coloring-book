"""Nettoie et vectorise les illustrations (JPEG -> PDF vectoriel via potrace).

Pour chaque illustration de ../illustrations :
  1. passage en niveaux de gris, agrandissement x3 (lissage des contours JPEG)
  2. seuillage -> traits 100 % noirs, fond 100 % blanc (pas de gris parasites)
  3. potrace -> PDF vectoriel (traits nets à n'importe quelle taille d'impression)
Les PBM nettoyés sont aussi gardés pour la colorisation de la couverture.
"""
import subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "illustrations"
OUT = ROOT / "build" / "vector"
OUT.mkdir(parents=True, exist_ok=True)

SCALE = 3
THRESHOLD = 135

# Gros plans (pages bonus) : (nom, source, boîte de recadrage x0,y0,x1,y1 en px source)
CLOSEUPS = [
    ("12-gros-plan-matcha", "01-matcha", (170, 190, 1090, 1110)),
    ("13-gros-plan-bouquet", "04-fleuriste", (420, 140, 1180, 900)),
    ("14-gros-plan-chat-lecture", "09-lecture-du-soir", (330, 300, 1254, 1224)),
    ("15-gros-plan-arrosage", "11-balcon-fleuri", (200, 200, 1180, 1180)),
]


def binarize(gray: np.ndarray, name: str) -> np.ndarray:
    """Retourne un masque booléen: True = encre."""
    ink = gray < THRESHOLD
    if name.startswith("04-fleuriste"):
        # Ardoise grise: on la rend blanche et on garde le dessin à la craie en noir.
        board = (gray > 95) & (gray < 185)
        board = ndimage.binary_opening(board, iterations=2 * SCALE)
        lbl, n = ndimage.label(board)
        if n:
            sizes = ndimage.sum(board, lbl, range(1, n + 1))
            big = lbl == (1 + int(np.argmax(sizes)))
            region = ndimage.binary_fill_holes(ndimage.binary_closing(big, iterations=6 * SCALE))
            region = ndimage.binary_erosion(region, iterations=2 * SCALE)
            chalk = gray > 200
            ink = np.where(region, chalk, ink)
    # Retire les petites poussières
    lbl, n = ndimage.label(ink)
    if n:
        sizes = ndimage.sum(ink, lbl, range(1, n + 1))
        small = np.isin(lbl, 1 + np.where(sizes < 12 * SCALE * SCALE)[0])
        ink &= ~small
    return ink


def process(name: str, img: Image.Image):
    g = img.convert("L")
    g = g.resize((g.width * SCALE, g.height * SCALE), Image.LANCZOS)
    g = g.filter(ImageFilter.GaussianBlur(SCALE * 0.5))
    ink = binarize(np.array(g), name)
    pbm = OUT / f"{name}.pbm"
    Image.fromarray(np.where(ink, 0, 255).astype(np.uint8)).convert("1").save(pbm)
    subprocess.run(["potrace", str(pbm), "-b", "pdf", "-t", "8", "-a", "1.0", "-O", "0.4",
                    "-o", str(OUT / f"{name}.pdf")], check=True)
    subprocess.run(["potrace", str(pbm), "-b", "svg", "-t", "8", "-a", "1.0", "-O", "0.4",
                    "-o", str(OUT / f"{name}.svg")], check=True)
    print("ok", name, g.size)


def main(only=None):
    for f in sorted(SRC.glob("*.jpg")):
        if only and f.stem not in only:
            continue
        process(f.stem, Image.open(f))
    for name, src, box in CLOSEUPS:
        if only and name not in only:
            continue
        process(name, Image.open(SRC / f"{src}.jpg").crop(box))


if __name__ == "__main__":
    main(sys.argv[1:] or None)
