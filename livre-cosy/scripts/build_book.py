"""Assemble le livre de coloriage pour Amazon KDP.

Produit dans ../dist :
  - interieur.pdf   : intérieur N&B, 8,5 x 8,5 po, sans fond perdu, illustrations vectorielles
  - couverture.pdf  : couverture complète en couleur (dos + tranche + face), fond perdu inclus
  - apercu-*.png    : aperçus pour vérification
Lancer d'abord scripts/vectorize.py (le Makefile le fait).
"""
import io, math, random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from pypdf import PdfReader, PdfWriter, Transformation
from reportlab.lib.colors import HexColor
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

import colorize

ROOT = Path(__file__).resolve().parent.parent
VEC = ROOT / "build" / "vector"
DIST = ROOT / "dist"
FONTS = ROOT / "fonts"
DIST.mkdir(exist_ok=True)

# ---------------------------------------------------------------- réglages
TITLE = "Moments Cosy"
SUBTITLE = "Livre de coloriage"
TAGLINE = "15 illustrations douces & kawaii pour se détendre"
AUTHOR = "Votre Nom"          # <- à remplacer (doit correspondre au nom saisi sur KDP)
YEAR = 2026

TRIM = 8.5                    # format carré 8,5 x 8,5 po (21,59 cm)
BLEED = 0.125
PAPER_PPI = 0.002252          # épaisseur par page, papier blanc KDP (po)
DPI = 300

# (fichier vectoriel, légende) — une illustration par page de droite, verso blanc
PAGES = [
    ("01-matcha", "Matcha du matin"),
    ("02-courses", "Petites courses"),
    ("03-pause-gourmande", "Pause gourmande"),
    ("04-fleuriste", "Chez la fleuriste"),
    ("05-arret-de-bus", "En route !"),
    ("06-rangement", "Jour de rangement"),
    ("07-cafe-et-chat", "Café & ronronnements"),
    ("08-canape-douillet", "Canapé douillet"),
    ("09-lecture-du-soir", "Lecture du soir"),
    ("10-priere", "Instant de paix"),
    ("11-balcon-fleuri", "Mon balcon fleuri"),
    ("12-gros-plan-matcha", "Un fouet, un sourire"),
    ("13-gros-plan-bouquet", "Bouquet de tulipes"),
    ("14-gros-plan-chat-lecture", "Câlin sous la couette"),
    ("15-gros-plan-arrosage", "Des fleurs heureuses"),
]

ROSE, ROSE_DK, SAGE_DK, CREAM, INK = "#E39C98", "#B4535E", "#5F7F55", "#FBF1E4", "#3A2E2A"

for name in ["Regular", "Medium", "Bold"]:
    pdfmetrics.registerFont(TTFont(f"Quicksand-{name}", str(FONTS / f"Quicksand-{name}.ttf")))
LOBSTER = str(FONTS / "LobsterTwo-Bold.otf")


def pil_font(path, px):
    return ImageFont.truetype(str(path), int(px))


def text_image(text, font_path, pt, color=(0, 0, 0), dpi=600):
    """Rend un texte (police OTF) en image transparente haute résolution."""
    f = pil_font(font_path, pt * dpi / 72)
    l, t, r, b = f.getbbox(text)
    im = Image.new("RGBA", (r - l + 20, b - t + 20), (255, 255, 255, 0))
    ImageDraw.Draw(im).text((10 - l, 10 - t), text, font=f, fill=color)
    return im


def heart_points(cx, cy, size, n=60):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * size / 32, cy - y * size / 32))
    return pts


# ---------------------------------------------------------------- intérieur
W = TRIM * inch
FRAME = (0.6 * inch, 0.95 * inch, 7.3 * inch, 7.3 * inch)   # x, y, w, h


def rl_heart(c, cx, cy, size, fill=False):
    pts = heart_points(cx, cy, size)
    # reportlab: y vers le haut -> on inverse
    p = c.beginPath()
    p.moveTo(pts[0][0], 2 * cy - pts[0][1])
    for x, y in pts[1:]:
        p.lineTo(x, 2 * cy - y)
    p.close()
    c.drawPath(p, stroke=1, fill=1 if fill else 0)


def page_title(c):
    im = text_image(TITLE, LOBSTER, 54)
    w = im.width / 600 * inch
    h = im.height / 600 * inch
    c.drawImage(ImageReader(im), (W - w) / 2, 5.0 * inch, w, h, mask="auto")
    c.setFont("Quicksand-Bold", 16)
    c.drawCentredString(W / 2, 4.55 * inch, SUBTITLE.upper())
    c.setFont("Quicksand-Regular", 12)
    c.drawCentredString(W / 2, 4.15 * inch, TAGLINE)
    c.setLineWidth(1.2)
    rl_heart(c, W / 2, 3.45 * inch, 0.35 * inch)
    c.setFont("Quicksand-Medium", 13)
    c.drawCentredString(W / 2, 1.4 * inch, AUTHOR)


def page_copyright(c):
    c.setFont("Quicksand-Regular", 9.5)
    lines = [
        f"{TITLE} — {SUBTITLE}",
        f"© {YEAR} {AUTHOR}. Tous droits réservés.",
        "",
        "Aucune partie de ce livre ne peut être reproduite, stockée ou transmise",
        "sous quelque forme que ce soit sans l'autorisation écrite de l'auteur,",
        "sauf pour un usage personnel (colorier les pages !).",
        "",
        "Conseil : glissez une feuille épaisse sous la page que vous coloriez",
        "pour protéger l'illustration suivante, surtout avec des feutres.",
    ]
    y = 2.4 * inch
    for line in lines:
        c.drawCentredString(W / 2, y, line)
        y -= 14


def page_belongs(c):
    c.setLineWidth(2)
    c.roundRect(1.25 * inch, 2.6 * inch, 6 * inch, 3.6 * inch, 0.35 * inch)
    c.setFont("Quicksand-Bold", 26)
    c.drawCentredString(W / 2, 5.2 * inch, "Ce livre appartient à")
    c.setLineWidth(1)
    c.setDash(2, 4)
    c.line(2 * inch, 3.7 * inch, 6.5 * inch, 3.7 * inch)
    c.setDash()
    c.setLineWidth(1.5)
    for dx in (-0.5, 0, 0.5):
        rl_heart(c, W / 2 + dx * inch, 3.05 * inch, 0.28 * inch)


def page_color_test(c):
    c.setFont("Quicksand-Bold", 24)
    c.drawCentredString(W / 2, 7.55 * inch, "Teste tes couleurs")
    c.setFont("Quicksand-Regular", 11)
    c.drawCentredString(W / 2, 7.2 * inch, "Essaie ici tes crayons et feutres avant de commencer.")
    c.setLineWidth(1.4)
    cols, rows = 5, 6
    x0, y0, dx, dy = 1.35 * inch, 6.25 * inch, 1.45 * inch, 1.0 * inch
    for r in range(rows):
        for k in range(cols):
            cx, cy = x0 + k * dx, y0 - r * dy
            if (r + k) % 2 == 0:
                rl_heart(c, cx, cy + 0.05 * inch, 0.62 * inch)
            else:
                c.circle(cx, cy + 0.08 * inch, 0.28 * inch)
            c.setLineWidth(0.6)
            c.line(cx - 0.45 * inch, cy - 0.38 * inch, cx + 0.45 * inch, cy - 0.38 * inch)
            c.setLineWidth(1.4)


def page_thanks(c):
    c.setFont("Quicksand-Bold", 30)
    c.drawCentredString(W / 2, 5.6 * inch, "Merci !")
    c.setFont("Quicksand-Regular", 12.5)
    for i, line in enumerate([
        "J'espère que ces petits moments cosy vous ont apporté",
        "autant de douceur à colorier qu'à dessiner.",
        "",
        "Si ce livre vous a plu, un avis sur Amazon m'aiderait énormément",
        "et permettrait à d'autres de le découvrir. Merci du fond du cœur !",
    ]):
        c.drawCentredString(W / 2, (4.9 - i * 0.28) * inch, line)
    c.setLineWidth(1.4)
    rl_heart(c, W / 2, 2.85 * inch, 0.5 * inch)


def page_caption(c, caption):
    c.setFont("Quicksand-Medium", 12)
    c.drawCentredString(W / 2, 0.55 * inch, caption)


def build_interior():
    base = io.BytesIO()
    c = canvas.Canvas(base, pagesize=(W, W), initialFontName="Quicksand-Regular")
    c.setTitle(f"{TITLE} - intérieur")
    c.setAuthor(AUTHOR)
    # pages de droite = impaires ; chaque illustration a un verso blanc
    seq = [(page_title, None), (page_copyright, None),
           (page_belongs, None), (None, None),
           (page_color_test, None), (None, None)]
    for name, cap in PAGES:
        seq.append((lambda c, cap=cap: page_caption(c, cap), name))
        seq.append((None, None))
    seq += [(page_thanks, None), (None, None)]
    for fn, illus in seq:
        if fn:
            fn(c)
        c.showPage()
    c.save()

    # cadre dessiné par-dessus l'illustration
    fr = io.BytesIO()
    cf = canvas.Canvas(fr, pagesize=(W, W), initialFontName="Quicksand-Regular")
    x, y, w, h = FRAME
    cf.setLineWidth(2.2)
    cf.setStrokeColor(HexColor("#000000"))
    cf.rect(x, y, w, h)
    cf.showPage(); cf.save()
    frame_page = PdfReader(io.BytesIO(fr.getvalue())).pages[0]

    reader = PdfReader(io.BytesIO(base.getvalue()))
    out = PdfWriter()
    for page, (_, illus) in zip(reader.pages, seq):
        if illus:
            art = PdfReader(VEC / f"{illus}.pdf").pages[0]
            aw, ah = float(art.mediabox.width), float(art.mediabox.height)
            s = min(w / aw, h / ah)
            tx = x + (w - aw * s) / 2
            ty = y + (h - ah * s) / 2
            page.merge_transformed_page(art, Transformation().scale(s, s).translate(tx, ty))
            page.merge_page(frame_page)
        out.add_page(page)
    out.add_metadata({"/Title": f"{TITLE} - intérieur", "/Author": AUTHOR})
    with open(DIST / "interieur.pdf", "wb") as f:
        out.write(f)
    return len(seq)


# ---------------------------------------------------------------- couverture
def px(v):
    return int(round(v * DPI))


def rounded_card(img, radius, border, border_color, shadow=True):
    w, h = img.size
    W2, H2 = w + 2 * border, h + 2 * border
    card = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    mask = Image.new("L", (W2, H2), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W2 - 1, H2 - 1), radius + border, fill=255)
    card.paste(Image.new("RGBA", (W2, H2), border_color), (0, 0), mask)
    inner = Image.new("L", (w, h), 0)
    ImageDraw.Draw(inner).rounded_rectangle((0, 0, w - 1, h - 1), radius, fill=255)
    card.paste(img.convert("RGBA"), (border, border), inner)
    if not shadow:
        return card, (0, 0)
    pad = px(0.12)
    sh = Image.new("RGBA", (W2 + 2 * pad, H2 + 2 * pad), (0, 0, 0, 0))
    m2 = Image.new("L", sh.size, 0)
    ImageDraw.Draw(m2).rounded_rectangle((pad, pad + px(0.04), pad + W2, pad + H2 + px(0.04)),
                                         radius + border, fill=70)
    m2 = m2.filter(ImageFilter.GaussianBlur(px(0.05)))
    sh.paste(Image.new("RGBA", sh.size, (120, 80, 60, 255)), (0, 0), m2)
    sh.alpha_composite(card, (pad, pad))
    return sh, (pad, pad)


def scatter_hearts(draw, box, n, colors, rng, avoid=()):
    x0, y0, x1, y1 = box
    placed = 0
    tries = 0
    while placed < n and tries < n * 50:
        tries += 1
        cx, cy = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if any(a[0] - px(0.2) < cx < a[2] + px(0.2) and a[1] - px(0.2) < cy < a[3] + px(0.2) for a in avoid):
            continue
        size = rng.uniform(px(0.12), px(0.26))
        if rng.random() < 0.65:
            draw.polygon(heart_points(cx, cy, size), fill=rng.choice(colors))
        else:
            r = size / 4
            draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=rng.choice(colors))
        placed += 1


def draw_text_center(draw, cx, y, text, font, fill, spacing=0):
    if spacing:
        widths = [draw.textlength(ch, font=font) for ch in text]
        total = sum(widths) + spacing * (len(text) - 1)
        x = cx - total / 2
        for ch, wch in zip(text, widths):
            draw.text((x, y), ch, font=font, fill=fill)
            x += wch + spacing
    else:
        wt = draw.textlength(text, font=font)
        draw.text((cx - wt / 2, y), text, font=font, fill=fill)


def build_cover(n_pages):
    spine = n_pages * PAPER_PPI
    Wc = 2 * BLEED + 2 * TRIM + spine
    Hc = 2 * BLEED + TRIM
    img = Image.new("RGB", (px(Wc), px(Hc)), CREAM)
    d = ImageDraw.Draw(img)
    rng = random.Random(3)
    qs_b = FONTS / "Quicksand-Bold.ttf"
    qs_m = FONTS / "Quicksand-Medium.ttf"

    # ---- face avant
    fx0 = BLEED + TRIM + spine        # bord gauche de la face (pli de tranche)
    fcx = px(fx0 + TRIM / 2)
    # bandeau doux en bas
    d.rectangle((px(fx0), px(BLEED + 7.72), px(Wc), px(Hc)), fill="#F3D9CF")
    art = colorize.colorize("01-matcha").resize((px(5.75), px(5.75)), Image.LANCZOS)
    card, (ox, oy) = rounded_card(art, px(0.28), px(0.09), (255, 255, 255, 255))
    cx0 = fcx - art.width // 2 - px(0.09) - ox
    cy0 = px(BLEED + 1.92) - oy
    art_box = (cx0 + ox, cy0 + oy, cx0 + ox + art.width + px(0.18), cy0 + oy + art.height + px(0.18))
    title_box = (px(fx0 + 0.6), px(BLEED + 0.25), px(fx0 + TRIM - 0.6), px(BLEED + 1.8))
    scatter_hearts(d, (px(fx0 + 0.25), px(BLEED + 0.25), px(fx0 + TRIM - 0.25), px(BLEED + 7.55)),
                   34, ["#F2C4BE", "#E9B8B3", "#CFDDC3", "#F6E2A6"], rng, avoid=[art_box, title_box])
    img.paste(card, (cx0, cy0), card)

    f_title = pil_font(LOBSTER, px(1.02))
    draw_text_center(d, fcx + px(0.03), px(BLEED + 0.30) + px(0.03), TITLE, f_title, "#F0C9C2")
    draw_text_center(d, fcx, px(BLEED + 0.30), TITLE, f_title, ROSE_DK)
    f_sub = pil_font(qs_b, px(0.27))
    draw_text_center(d, fcx, px(BLEED + 1.45), SUBTITLE.upper(), f_sub, SAGE_DK, spacing=px(0.06))
    f_tag = pil_font(qs_b, px(0.21))
    draw_text_center(d, fcx, px(BLEED + 7.95), TAGLINE, f_tag, ROSE_DK)

    # ---- quatrième de couverture (gauche)
    bx0 = BLEED
    bcx = px(bx0 + TRIM / 2)
    d.rectangle((0, px(BLEED + 7.72), px(bx0 + TRIM), px(Hc)), fill="#F3D9CF")
    scatter_hearts(d, (px(bx0 + 0.3), px(BLEED + 0.3), px(bx0 + TRIM - 0.3), px(BLEED + 0.9)),
                   10, ["#F2C4BE", "#CFDDC3", "#F6E2A6"], rng)
    f_h = pil_font(LOBSTER, px(0.5))
    draw_text_center(d, bcx, px(BLEED + 0.85), "Ralentis, respire… et colorie.", f_h, ROSE_DK)
    f_p = pil_font(qs_m, px(0.165))
    para = ("Suis notre adorable héroïne dans ses petits bonheurs du quotidien : "
            "un matcha préparé avec soin, un bouquet de tulipes chez la fleuriste, "
            "une soirée lecture sous la couette avec son chat, un instant de paix "
            "à la lueur d'une lanterne…")
    # retour à la ligne
    words, lines, cur = para.split(), [], ""
    maxw = px(6.6)
    for wd in words:
        t = (cur + " " + wd).strip()
        if d.textlength(t, font=f_p) > maxw:
            lines.append(cur); cur = wd
        else:
            cur = t
    lines.append(cur)
    y = px(BLEED + 1.75)
    for ln in lines:
        draw_text_center(d, bcx, y, ln, f_p, INK)
        y += px(0.27)

    # vignettes N&B
    thumbs = ["04-fleuriste", "09-lecture-du-soir", "11-balcon-fleuri"]
    tw = px(2.0)
    gap = px(0.25)
    tx = bcx - (3 * tw + 2 * gap) // 2
    ty = y + px(0.25)
    for name in thumbs:
        t = Image.open(VEC / f"{name}.pbm").convert("RGB").resize((tw, tw), Image.LANCZOS)
        cd, (ox, oy) = rounded_card(t, px(0.12), px(0.05), (255, 255, 255, 255))
        img.paste(cd, (tx - ox, ty - oy), cd)
        tx += tw + gap

    f_b = pil_font(qs_b, px(0.16))
    bullets = [
        "15 illustrations cosy et kawaii",
        "Une illustration par page, verso blanc",
        "Traits nets et épais, faciles à colorier",
        "Grand format carré 21,6 × 21,6 cm",
    ]
    y = ty + tw + px(0.4)
    for b in bullets:
        d.polygon(heart_points(px(bx0 + 0.75), y + px(0.1), px(0.17)), fill=ROSE)
        d.text((px(bx0 + 0.95), y), b, font=f_b, fill=INK)
        y += px(0.27)
    # zone réservée au code-barres KDP (2 x 1,2 po, en bas à droite de la 4e) : laissée vide
    f_a = pil_font(qs_m, px(0.16))
    d.text((px(bx0 + 0.5), px(BLEED + 7.95)), AUTHOR, font=f_a, fill=ROSE_DK)

    img.save(DIST / "couverture.pdf", resolution=DPI)
    img.save(DIST / "couverture.png", dpi=(DPI, DPI))

    # aperçu avec repères (pli, fond perdu, zone code-barres) — NE PAS envoyer sur KDP
    g = img.copy()
    gd = ImageDraw.Draw(g)
    for xx in (BLEED, BLEED + TRIM, BLEED + TRIM + spine, Wc - BLEED):
        gd.line((px(xx), 0, px(xx), px(Hc)), fill="#00AACC", width=3)
    for yy in (BLEED, Hc - BLEED):
        gd.line((0, px(yy), px(Wc), px(yy)), fill="#00AACC", width=3)
    bc = (px(BLEED + TRIM - 0.25 - 2.0), px(BLEED + TRIM - 0.25 - 1.2),
          px(BLEED + TRIM - 0.25), px(BLEED + TRIM - 0.25))
    gd.rectangle(bc, outline="#FF3366", width=4)
    g.resize((g.width // 4, g.height // 4), Image.LANCZOS).save(DIST / "apercu-couverture-reperes.png")
    return Wc, Hc, spine


if __name__ == "__main__":
    n = build_interior()
    Wc, Hc, spine = build_cover(n)
    print(f"Intérieur : {n} pages ({TRIM} x {TRIM} po, sans fond perdu)")
    print(f"Couverture : {Wc:.4f} x {Hc:.4f} po, tranche {spine:.4f} po")
