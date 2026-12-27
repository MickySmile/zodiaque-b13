# 0020 · Les fiches développées entrent au référentiel

- Date : 27/12/2026
- Statut : **appliquée**, à la demande de Micky (« Oui, transcris-les »). Complète la décision 0013, qui reste en vigueur.

## Contexte
L'onglet « Fiches développées des 12 signes » (PRD 0.5, `docs/prd/04-fiches-developpees.md`) donne aux 12 signes les rubriques que seule la fiche du Serpentaire avait, puis l'histoire des 13 signes (§ 14). La décision 0013 laissait `missing` l'archétype, les ressources et les inférences interdites des 12 : le PRD emploie maintenant ces noms pour eux.

## Décision
1. **Rubriques communes** : l'archétype, les ressources et la liste « Inférences interdites » de chaque section (§ 2 à § 13) remplissent `archetype`, `resources` et `forbidden_inferences`. Plus aucune rubrique commune ne manque.
2. **Rubriques complémentaires**, ajoutées après celles de l'onglet Conséquences, sous les libellés de la fiche du Serpentaire : les dix autres lignes du tableau « Dimension », « Excès possibles », « Dans les relations » et « Trajectoires de maturation », avec leurs réserves et leur phrase de clôture.
3. **Histoire (§ 14), pour les 13 signes, Serpentaire compris** : « Ce que disent les sources » et « Ce que B13 en fait ». La ligne de réserve qui ouvre le § 14 accompagne les deux, entière : sans elle, les portraits rapportés des auteurs anciens (« envieux des biens d'autrui ») se liraient comme une description des personnes.
4. **Provenance** : C pour les § 2 à § 13 (« Niveau : proposition contemporaine (C) »). Pour le § 14 : H et M pour « Ce que disent les sources », C pour « Ce que B13 en fait », comme le dit l'en-tête. La cellule « sources » contient aussi des comparaisons entre auteurs faites pour B13 (C), comme le dit la même réserve : elle n'est pas scindée, pour la même raison que « Ce que disent les couches historiques » en 0013.
5. **Le § 15 (références) n'est pas transcrit** : ce n'est pas une rubrique de fiche.
6. **Version** : `b13_symbolic_v1-t3`.

## Conséquences
- Les ressources des 13 signes entrent au portrait sans changement de code (règle 9 de 0018) : 834 à 1 186 mots sur les dix thèmes de référence.
- Les inférences interdites des 12 signes ne sont lues que par l'écran des fiches ; le vérificateur, qui n'admet que les mots autorisés, n'en a pas besoin.
- Restent propres au Serpentaire ses rubriques du § 1 de son onglet, et propres aux 12 autres celles de l'onglet Conséquences (`docs/referentiel/champs-manquants.md`, point 5).
- Écart antérieur, inchangé : « Ce que disent les couches historiques » (onglet Conséquences § 5) cite des domiciles et des exaltations hors de `historical_correspondences`.
