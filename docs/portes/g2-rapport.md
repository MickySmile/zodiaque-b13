# Rapport pour la porte G2 — dix thèmes de référence

- Date : 21/12/2026
- Statut des données : **candidat**. Ce rapport prépare la porte G2, il ne la franchit pas : c'est une décision de Micky, et la V1 reste « candidat » tant que G1 est fermée.
- Rédigé par Claude Code. Le tableau de la section 3 sort du script ; aucune valeur n'y est saisie à la main.

## 1. En bref

**10 thèmes sur 10 concordent** entre le moteur et une seconde chaîne de calcul : instants UTC, positions des dix objets, Ascendant B, Milieu du Ciel B, signes, maisons et aspects.

**Ce que cela n'établit pas :**
- **La position des 13 frontières.** Les deux chaînes lisent le même `generes/frontieres.csv` : c'est l'objet de la porte G1.
- **La règle elle-même.** Les aspects, les orbes et les maisons ont été réécrits d'après l'annexe § E, par le même rédacteur que le moteur. Une erreur de lecture de l'annexe serait commune aux deux.
- **La naissance réelle.** Les dix thèmes sont fictifs ; aucun n'est comparé à un logiciel d'astrologie (le dépôt n'en utilise pas, et aucun ne calcule ce modèle).

## 2. Méthode

| Étape | Moteur | Seconde chaîne (`scripts/comparer_themes.py`) |
| --- | --- | --- |
| Instant UTC | `tzdata` | écrit à la main dans le jeu d'essai, à partir du décalage légal |
| Positions | Skyfield, DE440s | JPL Horizons, DE441, vecteurs corrigés du temps de lumière, demandés à l'instant UTC |
| Repère | matrice de biais de Skyfield, ε₀ = 84 381,406″ | biais IERS 2003 et même ε₀, matrices réécrites |
| Rotation terrestre | Skyfield | temps sidéral local apparent de Horizons |
| Précession, nutation | Skyfield | IAU 2006 et quatre termes principaux de nutation, réécrits |
| Signe, maison, aspects | `moteur/` | règles réécrites dans le script |

Tolérances déclarées dans le script avant le premier calcul : 10⁻⁶° pour les objets, comme en G1 ; 0,005° pour les angles, à cause de la nutation réduite. Signes, maisons et aspects : identité stricte.

Un défaut a été corrigé pendant la mise au point, dans la seconde chaîne et non dans le moteur : Horizons rend les instants triés par date, et le script les lisait dans l'ordre de la demande. Chaque vecteur est maintenant relié à son jour julien.

## 3. Résultat

| Thème | Instant UTC | Écart maximal des objets (°) | Ascendant (°) | Milieu du Ciel (°) | Signes | Maisons | Aspects | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| paris-ete | concordant | 3.6e-07 (Moon) | 9.3e-06 | 2.1e-05 | 12 / 12 | 10 / 10 | 14 / 14 | concordant |
| new-york-hiver | concordant | 2.7e-08 (Moon) | 2.6e-05 | 3.1e-05 | 12 / 12 | 10 / 10 | 17 / 17 | concordant |
| sydney-decembre | concordant | 1.3e-07 (Moon) | 1.4e-05 | 2.0e-05 | 12 / 12 | 10 / 10 | 15 / 15 | concordant |
| nairobi-equateur | concordant | 7.1e-08 (Moon) | 6.8e-06 | 5.3e-06 | 12 / 12 | 10 / 10 | 14 / 14 | concordant |
| tromso-cercle-polaire | concordant | 1.9e-07 (Moon) | 1.6e-04 | 3.8e-04 | 12 / 12 | 10 / 10 | 16 / 16 | concordant |
| reykjavik-minuit | concordant | 3.9e-09 (Moon) | 3.9e-05 | 9.8e-05 | 12 / 12 | 10 / 10 | 13 / 13 | concordant |
| kolkata-demi-heure | concordant | 5.8e-08 (Moon) | 1.8e-05 | 1.6e-05 | 12 / 12 | 10 / 10 | 14 / 14 | concordant |
| sao-paulo-ete-austral | concordant | 1.7e-07 (Moon) | 1.5e-05 | 9.0e-06 | 12 / 12 | 10 / 10 | 9 / 9 | concordant |
| ushuaia-sud | concordant | 2.4e-07 (Moon) | 3.4e-05 | 2.3e-05 | 12 / 12 | 10 / 10 | 8 / 8 | concordant |
| tokyo-soir | concordant | 2.5e-07 (Moon) | 8.3e-05 | 9.9e-05 | 12 / 12 | 10 / 10 | 13 / 13 | concordant |

« Aspects » : nombre d'aspects communs, sur le nombre d'aspects vus par l'une ou l'autre chaîne.

## 4. Les dix thèmes (fictifs)

| Thème | Date et heure locales | Fuseau | Latitude ; longitude | Instant UTC attendu |
| --- | --- | --- | --- | --- |
| paris-ete | 2026-06-10 09:30 | Europe/Paris | 48.8566 ; 2.3522 | 2026-06-10 07:30 |
| new-york-hiver | 1984-01-17 22:05 | America/New_York | 40.7128 ; -74.006 | 1984-01-18 03:05 |
| sydney-decembre | 2001-12-10 05:45 | Australia/Sydney | -33.8688 ; 151.2093 | 2001-12-09 18:45 |
| nairobi-equateur | 1995-03-03 12:00 | Africa/Nairobi | -1.2864 ; 36.8172 | 1995-03-03 09:00 |
| tromso-cercle-polaire | 2010-07-21 15:20 | Europe/Oslo | 69.6496 ; 18.956 | 2010-07-21 13:20 |
| reykjavik-minuit | 1978-09-30 00:10 | Atlantic/Reykjavik | 64.1466 ; -21.9426 | 1978-09-30 00:10 |
| kolkata-demi-heure | 1991-11-05 18:40 | Asia/Kolkata | 22.5726 ; 88.3639 | 1991-11-05 13:10 |
| sao-paulo-ete-austral | 2008-01-25 03:15 | America/Sao_Paulo | -23.5505 ; -46.6333 | 2008-01-25 05:15 |
| ushuaia-sud | 2019-08-14 07:55 | America/Argentina/Ushuaia | -54.8019 ; -68.303 | 2019-08-14 10:55 |
| tokyo-soir | 2016-04-02 20:30 | Asia/Tokyo | 35.6762 ; 139.6503 | 2016-04-02 11:30 |

Les deux hémisphères, l'équateur, un lieu au-delà du cercle polaire, un décalage d'une demi-heure et quatre heures d'été sont représentés. Toutes les dates sont postérieures à 1970 : la réserve de la décision 0011 n'est pas éprouvée ici.

## 5. Rejouer

```bash
uv run python scripts/comparer_themes.py --tableau
```

Le script relit les réponses archivées, hors ligne : `tests/fixtures/horizons/themes-g2.json`, reçues le 2026-12-21, SHA-256 `b5f8ec5d02af393ee925524d2f55f2969eaf652b323127a63a925d188fe06cb8`. `--interroger` les redemande à Horizons ; seuls des instants et des lieux fictifs sont envoyés. `tests/test_comparer_themes.py` rejoue la comparaison avec les autres tests.

## 6. Ce qui est demandé

Que l'expert dise si une seconde chaîne écrite dans ce dépôt, nourrie par Horizons, suffit à « 10 / 10 thèmes de référence concordants », ou s'il fournit lui-même des thèmes calculés par ses moyens. Ensuite seulement, Micky renseigne `[g2]` dans `docs/portes.toml`.
