# Banque d'idées - format « série à variable » (rétention jusqu'à la fin)

Règles du format (tirées des 4 références) :
1. **Un seul dispositif, rejoué 4-5 fois**, caméra fixe 3/4 plongée, coupes sèches, ~4 s par segment (16-20 s).
2. **Une seule variable qui monte**, affichée en gros en haut (`label`). Le spectateur parie sur la suite.
3. **Progression vérifiée par les chiffres** (`--sim-only`) : chaque segment doit être visiblement plus
   extrême que le précédent. Deux segments identiques = on retravaille.
4. **Le dernier = payoff** : label rouge avec « ??? » et résultat disproportionné (destruction, crêpe,
   explosion de pièces). C'est la raison de rester jusqu'au bout.
5. Studio épuré, fond pastel uni, matériaux nobles (marbre veiné d'or, béton, chrome, or, verre), une
   seule couleur héroïque. L'action commence dès la première demi-seconde (hook).
6. Solveurs fiables ici : soft body (pression), rigid body, cloth, XPBD Wiggy. **Pas de fluides** (Mantaflow
   indisponible dans ce build).

Statut : `[x]` = déjà produit (voir `log.json`), `[ ]` = disponible.

| # | Statut | Titre | Variable (labels) | Dispositif | Payoff |
|---|---|---|---|---|---|
| 1 | [x] | Mollesse | 0% → 25% → 50% → 75% → 100% MOU ??? | bille gelée vs anneau de pierre | se faufile et finit en flaque |
| 2 | [x] | Poids | 1 KG → 5 → 20 → 100 KG → 1 TONNE ??? | bille chrome sur tour de planches | tour pulvérisée |
| 3 | [x] | Gravité | LUNE → MARS → TERRE → JUPITER → SOLEIL ??? | gelée sur piédestal en marbre | crêpe de 2 cm |
| 4 | [ ] | Pression | 0.5 → 1 → 3 → 6 → 20 BAR ??? | ballon gelée entre deux plaques d'or qui se referment | plaques écartées / ballon déborde |
| 5 | [ ] | Hauteur de chute | 1 M → 3 M → 10 M → 50 M → ESPACE ??? | gelée tombe dans un verre (cylindre creux) | traverse le fond / s'étale |
| 6 | [ ] | Taille du trou | 90% → 70% → 50% → 30% → 10% ??? | gelée vs plaque de béton percée | fil de gelée qui passe quand même |
| 7 | [ ] | Nombre de billes | 1 → 5 → 20 → 50 → 200 ??? | billes or sur coussin gelée | coussin écrasé à plat |
| 8 | [ ] | Tissu | SOIE → COTON → JEAN → CUIR → ??? (caoutchouc) | drap tombe sur sphère de marbre | drap rigide qui rebondit |
| 9 | [ ] | Vitesse | 1 → 5 → 10 → 30 → 100 M/S ??? | bille chrome lancée sur mur de briques (rigid) | mur traversé |
| 10 | [ ] | Rebond | 0% → 25% → 50% → 90% → 100% ??? (restitution) | bille sur escalier de marbre | rebondit hors du cadre |
| 11 | [ ] | Friction | GLACE → VERRE → BOIS → CAOUTCHOUC → COLLE ??? | cube sur rampe inclinée | cube collé qui bascule |
| 12 | [ ] | Masse du domino | 1 G → 10 G → 100 G → 1 KG → 10 KG ??? | chaîne de dominos | dernier domino immobile / écrase |
| 13 | [ ] | Épaisseur | 1 MM → 5 → 1 CM → 5 CM → 1 M ??? | plaque de verre (rigid fracturée en tuiles) sous bille | bille rebondit enfin |
| 14 | [ ] | Gelée vs pics | 1 → 4 → 9 → 25 → 100 PICS ??? | gelée tombe sur lit de cônes chromés | gelée « fakir » posée sur 100 pics |
| 15 | [ ] | Taille de la bille | 10 CM → 30 → 60 → 1 M → 3 M ??? | billes chrome dans entonnoir en verre | entonnoir arraché |
| 16 | [ ] | Mou vs escalier | 0% → 25 → 50 → 75 → 100% ??? | gelée dévale un escalier de marbre | coule marche par marche |
| 17 | [ ] | Jiggle | 0% → 25 → 50 → 75 → 100% ??? (Wiggy softness) | cube de gelée qui saute sur place | tremble comme un flan géant |
| 18 | [ ] | Masse du marteau | 1 KG → 10 → 50 → 200 → 1 T ??? | marteau animé sur gelée posée sur socle | gelée projetée en crêpe |
| 19 | [ ] | Vent | 0 → 10 → 50 → 100 → 300 KM/H ??? | drap accroché à 2 poteaux d'or | drap arraché |
| 20 | [ ] | Pile de coussins | 1 → 2 → 4 → 8 → 16 COUSSINS ??? | boule de bowling tombe sur coussins gelée | boule rebondit très haut |
| 21 | [ ] | Angle de rampe | 10° → 20° → 35° → 50° → 90° ??? | bille gelée sur rampe béton puis saut | chute libre et splat |
| 22 | [ ] | Gravité inversée | TERRE → 0 G → -1 G → -5 G → ??? | billes dans boîte en verre | collées au plafond puis retombent |
| 23 | [ ] | Densité | LIÈGE → BOIS → PIERRE → FER → OR ??? | cube tombe sur trampoline (cloth tendu) | traverse le trampoline |
| 24 | [ ] | Tour de cubes | 3 → 5 → 10 → 20 → 50 CUBES ??? | même bille chrome 5 kg | avalanche de cubes |
| 25 | [ ] | Température | -50° → 0° → 20° → 60° → 500° ??? | cube de gelée qui ramollit sur grille chromée | coule à travers la grille |
| 26 | [ ] | Nombre de couches | 1 → 3 → 10 → 30 → 100 FILMS ??? | bille chrome sur filets de tissu tendus (cloth) | traverse tout / s'arrête au 100e |
| 27 | [ ] | Taille de l'anneau | 2X → 1.5X → 1X → 0.7X → 0.3X ??? | même gelée, anneaux de marbre de plus en plus petits | « spaghetti » de gelée |

Leçon batch01 (Gravité) : les variantes du milieu (Mars/Terre/Jupiter) ne différaient que par la vitesse
de chute, la forme finale était identique → peu lisible sur une image. Chaque variante doit changer la
**forme ou l'état final** (largeur, hauteur, objets déplacés), pas seulement le timing.
