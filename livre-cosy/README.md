# Moments Cosy — livre de coloriage pour Amazon KDP

Livre de coloriage carré **8,5 × 8,5 po (21,6 cm)**, intérieur noir et blanc, couverture en couleur.

## Fichiers à envoyer sur KDP (dossier `dist/`)

| Fichier | Usage KDP |
|---|---|
| `interieur.pdf` | Manuscrit : 38 pages, 8,5 × 8,5 po, **sans fond perdu**, papier blanc, intérieur N&B |
| `couverture.pdf` | Couverture complète (4e + tranche + 1re), 17,336 × 8,75 po, fond perdu inclus |
| `apercu-couverture-reperes.png` | Contrôle uniquement : plis, fond perdu, zone du code-barres (ne pas envoyer) |

Réglages KDP : *Format* 8,5 × 8,5 po · *Fond perdu* : non · *Papier* : blanc · *Encre* : noir et blanc ·
*Finition* : mate (rendu plus « cosy »).

## Contenu

1. Page de titre · 2. Mentions légales · 3. « Ce livre appartient à » · 5. Test de couleurs
7 → 35. **15 illustrations**, une par page de droite, verso blanc (pas de transfert de feutre)
37. Page de remerciement / demande d'avis

Les illustrations 12 à 15 sont des **gros plans** recadrés sur 4 scènes (versions plus simples,
traits plus épais). Pour les remplacer par de nouvelles scènes : déposer les JPEG dans
`illustrations/`, ajuster la liste `PAGES` dans `scripts/build_book.py`, relancer `make`.

## Avant de publier

- Remplacer `AUTHOR = "Votre Nom"` dans `scripts/build_book.py` (même nom que sur KDP), puis `make book`.
- Vérifier que vous détenez les droits commerciaux des illustrations (si générées par IA,
  vérifier les conditions de l'outil utilisé). L'image de référence d'un autre style
  (cuisine/frigo) a volontairement été exclue : elle provient probablement d'un autre créateur.
- Si le nombre de pages change, la largeur de tranche change : la couverture est recalculée
  automatiquement (0,002252 po/page, papier blanc).

## Régénérer

```bash
apt-get install -y potrace fonts-lobstertwo
pip install -r requirements.txt
make            # vectorise les illustrations puis assemble intérieur + couverture
```

`scripts/vectorize.py` nettoie chaque JPEG (traits 100 % noirs, sans gris) et le vectorise avec
potrace : impression nette à n'importe quelle taille. `scripts/colorize.py` colorise l'illustration
de couverture par remplissage de zones. Polices : Lobster Two et Quicksand (SIL OFL, voir `fonts/`).
