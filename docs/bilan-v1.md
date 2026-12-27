# Bilan de la V1 « Mon thème B13 »

- Date : 21/12/2026
- Statut des données : **candidat**. Les portes G1 et G2 sont fermées.

## Exigences

| Exigence | Ce qui est livré |
| --- | --- |
| FR-07 | Dix objets : longitude, signe, position après l'entrée, mouvement, maison |
| FR-08 | Ascendant B, Milieu du Ciel B, douze maisons égales ; ensembles possibles si l'heure est incertaine (décision 0014) |
| FR-09 | Cinq aspects avec leurs orbes ; « certain » ou « possible » |
| FR-11 | Une sélection commune à la roue, aux tableaux et au panneau de détail ; arc à 180° et signes qu'il couvre |
| FR-13 | Masquer des objets ou des familles d'aspects, sans changer le calcul |
| FR-14 | Comparateur témoin 12 × 30° / B13, avec la cause de chaque différence |
| FR-16 | Export de la roue en SVG, PNG et PDF, légendé et daté |
| FR-17 | Fichier de session JSON, enregistré et rouvert à la demande |

## Contrôles du 21/12/2026

| Contrôle | Résultat |
| --- | --- |
| Tests Python | 650 réussis |
| Tests du front | 162 réussis |
| Contenus, intégrité, Ruff, mypy, types, lint, frontières régénérées | verts |
| Dix thèmes de référence contre JPL Horizons | 10 / 10 concordants (`docs/portes/g2-rapport.md`) |
| axe-core, écran du thème, navigateur intégré | aucune violation : heure exacte à 360 et 1 280 px (B13 et témoin, clair et sombre), heure inconnue à 1 024 px |
| Relectures `relecteur-astro` et `gardien-contenus` | deux tours ; tous les points bloquants corrigés |
| **Tests de bout en bout (Playwright)** | 28 / 28, lancés par Micky. Un premier passage sur `cfd293c` donnait 26 sur 28 : les sigles ASC, DSC, MC et IC de la roue manquaient dans le nom lu par un lecteur d'écran ; corrigé |

Les dernières corrections, issues du second tour de relecture, n'ont pas été relues par les sous-agents ; elles sont couvertes par les tests.

## Ce que la V1 ne garantit pas
- **Les frontières** ne sont pas vérifiées par une seconde source (G1).
- **Avant 1970**, le décalage de certains fuseaux peut être celui d'une ville voisine (décision 0011) : l'écran le signale, il ne le corrige pas.
- **L'incertitude sur le lieu** n'est pas prise en compte (décision 0014).
- **Le PDF** contient une image : texte non sélectionnable (décision 0015).

## Reste à Micky
1. Confirmer la décision 0015.
2. Transmettre à l'expert `docs/portes/g1-rapport.md` et `docs/portes/g2-rapport.md`.
