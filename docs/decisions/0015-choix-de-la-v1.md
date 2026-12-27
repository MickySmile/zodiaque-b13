# 0015 · Choix faits en construisant la V1

- Date : 21/12/2026
- Statut : **appliquée, à confirmer par Micky**. Points que le PRD laisse ouverts, tranchés au plus simple.

## Calcul
- **Règles versionnées** : `b13_five_aspects_v1` (aspects et orbes de l'annexe § E) et `witness_12x30_ecliptic_j2000_v1` (témoin 12 × 30°). Elles figurent dans chaque manifeste.
- **Témoin** : douze secteurs égaux depuis 0°, dans le même repère J2000 fixe que le modèle B. Ce n'est pas un thème calculé dans le repère de la date ; l'écran et l'image exportée le disent.
- **Accents pondérés** : absents dès qu'un des dix objets a plusieurs signes possibles.
- **Mouvement** : si le sens change pendant l'intervalle étudié, ni « direct » ni « rétrograde » n'est avancé.

## Affichage
- **Roue orientée sur l'Ascendant seulement si l'heure est connue.** Sinon 0° est à gauche, sans angles ni maisons, et les repères sont à l'instant de référence.
- **Deux occurrences d'une heure ambiguë** : le thème complet s'affiche après le choix d'une occurrence.
- **Accent rouge du comparateur** : assombri pour les textes, la couleur de la planche n'ayant pas le contraste requis.

## Exports et session
- **Fabriqués dans le navigateur, sans nouvelle dépendance.** Les glyphes sont des tracés tirés des polices Noto déjà installées (`web/scripts/traces-glyphes.mjs` ; un test les régénère et compare).
- **PDF** : une page A4 qui contient l'image. Son texte n'est ni sélectionnable ni lisible par un lecteur d'écran. Pour l'obtenir, il faudrait une bibliothèque PDF, donc l'accord de Micky.
- **Noms de fichiers neutres**, sans donnée de naissance. L'image, elle, rappelle la saisie, et l'écran l'annonce avant l'export.
- **Fichier de session JSON** : il contient la saisie et l'affichage. À l'ouverture, le thème est recalculé ; si le résultat diffère, l'écran le dit et montre le nouveau calcul.

## Non fait
- `calculation_engine_version` reste à 0.1.0. La changer oblige à régénérer `generes/manifest.json`, ce que fait `/frontieres`, réservée à Micky. À faire avec l'ouverture de G1 ou de G2.
