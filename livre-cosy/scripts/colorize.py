"""Colorise une illustration (remplissage des zones blanches) pour la couverture."""
import sys, random
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
VEC = ROOT / "build" / "vector"

PALETTE = ["#F2C4BE", "#E8A9A4", "#B9CDA8", "#9FBF8F", "#F6E2A6", "#F7CDA8",
           "#D9C8E6", "#E9C9A5", "#CFE3EA", "#F4B9A0"]
LEAF = ["#9FBF8F", "#B9CDA8", "#86AD7A"]

# Zones (boîte x0,y0,x1,y1 source) dont le centre reçoit une couleur de cette liste
ZONES = {
    "01-matcha": [((700, 0, 1254, 620), LEAF)],
}

# Couleurs imposées: (x, y) dans l'image source 1254 px -> couleur
SEEDS = {
    "01-matcha": [
        ((560, 430), "#F8DCC8"),   # visage
        ((470, 250), "#F4C9C2"),   # bandeau du hijab
        ((350, 400), "#E39C98"),   # hijab
        ((700, 620), "#E39C98"),
        ((300, 560), "#E39C98"),
        ((780, 460), "#E39C98"),
        ((238, 803), "#FBE3C0"),   # manche gauche
        ((210, 760), "#FBE3C0"),
        ((300, 900), "#FBE3C0"),
        ((828, 878), "#FBE3C0"),   # manche droite
        ((860, 960), "#FBE3C0"),
        ((560, 840), "#E9C9A5"),   # fouet
        ((560, 800), "#E9C9A5"),
        ((489, 909), "#A3BD6E"),   # matcha dans le bol
        ((660, 905), "#A3BD6E"),
        ((702, 426), "#FFFFFF"),   # reflet œil droit
        ((695, 440), "#FFFFFF"),
        ((765, 903), "#F8DCC8"),   # main droite
        ((480, 735), "#F8DCC8"),   # main
        ((725, 900), "#F8DCC8"),
        ((590, 960), "#FFF6EA"),   # bol
                ((1010, 960), "#E8A57F"),  # tasse
        ((1010, 905), "#A3BD6E"),
        ((165, 960), "#9FBF8F"),   # boîte matcha
        ((165, 870), "#86AD7A"),
        ((330, 1110), "#F2C4BE"),  # petit bol
        ((330, 1080), "#A3BD6E"),  # poudre
        ((110, 80), "#CFE3EA"),
        ((200, 80), "#CFE3EA"),
        ((110, 220), "#CFE3EA"),
        ((40, 400), "#CFE3EA"),
        ((140, 330), "#CFE3EA"),
        ((620, 1160), "#EBCB9F"),  # table
        ((180, 1180), "#EBCB9F"),
        ((1180, 1150), "#EBCB9F"),
        ((150, 140), "#CFE3EA"),   # fenêtre
        ((60, 260), "#CFE3EA"),
        ((140, 450), "#CFE3EA"),
        ((230, 260), "#FFFFFF"),   # nuage
        ((800, 620), "#FBEEDB"),   # mur
        ((880, 250), "#FBEEDB"),
        ((1200, 600), "#FBEEDB"),
        ((870, 850), "#FBEEDB"),
        ((1060, 380), "#F6E2A6"),  # bocaux
        ((1180, 380), "#F7CDA8"),
        ((1010, 330), "#F6E2A6"),
        ((1180, 330), "#F7CDA8"),
        ((1000, 300), "#F6E2A6"),
        ((1050, 290), "#F7CDA8"),
        ((1020, 100), "#E8A57F"),  # pot de la plante
        ((1100, 120), "#E8A57F"),
        ((1100, 230), "#EBCB9F"),  # étagères
        ((1100, 470), "#EBCB9F"),
        ((1090, 650), "#D9C8E6"),  # livres
        ((1150, 650), "#F2C4BE"),
        ((210, 650), "#F6E2A6"),   # bougie
        ((90, 660), "#E7F1F3"),    # vase
        ((800, 1130), "#FFF6EA"),  # assiette
        ((770, 1110), "#F6E2A6"),  # biscuits
    ],
}


def hex2rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def colorize(name, src_size=1254, seed=7):
    ink = np.array(Image.open(VEC / f"{name}.pbm").convert("L")) < 128
    h, w = ink.shape
    s = w / src_size
    free = ~ink
    lbl, n = ndimage.label(free)
    sizes = ndimage.sum(free, lbl, range(1, n + 1))
    rng = random.Random(seed)
    colors = np.zeros((n + 1, 3), np.uint8)
    colors[:] = 255
    for i in range(1, n + 1):
        area = sizes[i - 1]
        if area < (22 * s) ** 2:      # minuscules zones (reflets, yeux): blanc
            continue
        colors[i] = hex2rgb(rng.choice(PALETTE))
    centers = ndimage.center_of_mass(free, lbl, range(1, n + 1))
    for box, pal in ZONES.get(name, []):
        x0, y0, x1, y1 = [v * s for v in box]
        for i, (cy, cx) in enumerate(centers, start=1):
            if x0 <= cx < x1 and y0 <= cy < y1 and sizes[i - 1] >= (14 * s) ** 2 \
                    and sizes[i - 1] < (55 * s) ** 2:
                colors[i] = hex2rgb(rng.choice(pal))
    for (x, y), c in SEEDS.get(name, []):
        i = lbl[min(h - 1, int(y * s)), min(w - 1, int(x * s))]
        if i:
            colors[i] = hex2rgb(c)
    rgb = colors[lbl]
    rgb[ink] = (58, 46, 42)   # traits brun très foncé, plus doux que le noir
    return Image.fromarray(rgb)


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "01-matcha"
    out = ROOT / "build" / f"{name}-couleur.png"
    colorize(name).save(out)
    print(out)
