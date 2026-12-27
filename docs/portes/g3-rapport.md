# Rapport pour la porte G3 — portrait traçable

- Date : 21/12/2026
- Statut des données : **candidat**. Ce rapport prépare la porte G3, il ne la franchit pas : c'est une décision de Micky. G1 et G2 sont encore fermées.
- Mis à jour le 27/12/2026 : les ressources des 13 signes entrent au portrait (référentiel `b13_symbolic_v1-t3`).
- Rédigé par Claude Code. Les chiffres de la section 2 sortent du moteur ; aucun n'est saisi à la main.

## 1. En bref

| Critère du PRD (§ 8 et § 9) | Résultat |
| --- | --- |
| Portrait 100 % traçable : chaque passage relié à une règle et à un placement | **Atteint** sur les dix thèmes de référence et sur trois variantes d'heure |
| Tout passage non traçable est bloqué | **Atteint** : un texte altéré n'est jamais rendu, ni par l'API ni à l'écran |
| 5 tests de mutation sur 5 | **Atteint** : Mercure modifié, aspect retiré, heure retirée, planète hors orbe, nom affiché changé |

**Ce que cela n'établit pas :**
- **La qualité du texte.** La traçabilité dit d'où vient une phrase, pas si elle est bien écrite. Les formules de liaison (décision 0019) sont validées par Micky.
- **Un portrait complet.** Il est partiel : voir la section 3.
- **L'exactitude du ciel** : c'est l'objet de G1 et de G2.

## 2. Mesures

| Thème (fictif) | Phrases | Reliées à une règle et à un placement | Conditionnelles | Mots | Bloquées |
| --- | --- | --- | --- | --- | --- |
| paris-ete | 21 | 21 / 21 | 0 | 990 | 1 |
| new-york-hiver | 24 | 24 / 24 | 0 | 1073 | 1 |
| sydney-decembre | 24 | 24 / 24 | 0 | 1120 | 1 |
| nairobi-equateur | 24 | 24 / 24 | 0 | 1128 | 2 |
| tromso-cercle-polaire | 22 | 22 / 22 | 0 | 1064 | 2 |
| reykjavik-minuit | 24 | 24 / 24 | 0 | 1186 | 1 |
| kolkata-demi-heure | 24 | 24 / 24 | 0 | 1124 | 2 |
| sao-paulo-ete-austral | 23 | 23 / 23 | 0 | 1046 | 2 |
| ushuaia-sud | 16 | 16 / 16 | 0 | 834 | 1 |
| tokyo-soir | 19 | 19 / 19 | 0 | 947 | 2 |
| paris-ete, heure à ± 2 h | 52 | 52 / 52 | 36 | 2227 | 1 |
| paris-ete, heure inconnue | 20 | 20 / 20 | 6 | 925 | 1 |
| heure ambiguë | 20 | 20 / 20 | 8 | 1049 | 2 |
| heure ambiguë | 20 | 20 / 20 | 8 | 1029 | 2 |

« Heure ambiguë » donne deux portraits, un par occurrence. Toutes les phrases bloquées le sont pour la même raison : elles portent une relation entre deux signes, et la réserve du PRD sur ces relations n'est pas encore au référentiel (décision 0017).

L'annexe § I vise 1 000 à 1 500 mots. Heure connue, le portrait en compte 834 à 1 186 : huit thèmes sur dix sont dans la cible, les deux autres un peu en dessous. Avec une heure à ± 2 h, il en compte 2 227, car chaque signe possible a sa lecture : au-dessus de la cible. Ce cas comptait 55 phrases et 2 362 mots avant la décision 0021 (27/12/2026), qui ne lit plus une planète lente en aspect avec un signe incertain.

## 3. Ce qui manque au portrait

| Élément | État |
| --- | --- |
| Tension et ressource d'articulation | Calculées, bloquées par la réserve manquante (0017) |
| Domaine des 12 maisons | Aucun texte |
| Sens des 5 aspects | Aucun texte |
| Exemple concret (onglet Serpentaire § 11, règle 5) | Aucun texte |

## 4. Rejouer

```bash
uv run pytest tests/test_portrait.py tests/test_assemblage.py
```

Les dix thèmes sont ceux de la porte G2 (`tests/fixtures/births/g2-themes.json`). `test_fr_19_ten_reference_charts_are_fully_traceable` compare chaque placement cité au thème calculé, sans passer par le code du portrait. Les cinq mutations sont les tests `test_fr_19_mutation_1` à `_5`.

## 5. À l'écran

Vérifié dans un navigateur, sur un thème fictif : les 21 phrases surlignent leurs facteurs et eux seuls ; aucun débordement à 360 px ; la roue reste en vue à 1 280 px.

`scripts/verifier.sh --complet`, lancé par Micky le 21/12/2026 : 29 tests Playwright sur 29, dont le parcours du portrait au clavier, et aucune violation axe-core AA, en thème clair puis sombre.

## 6. Ce qui est demandé

Que Micky dise si un portrait partiel suffit pour franchir G3 ou s'il faut attendre les textes manquants, puis renseigne `[g3]` dans `docs/portes.toml`.
