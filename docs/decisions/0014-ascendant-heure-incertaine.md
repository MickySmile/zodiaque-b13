# 0014 · Ascendant, Milieu du Ciel et maisons quand l'heure est incertaine

- Date : 18/12/2026
- Statut : **acceptée** (Micky, 21/12/2026)

## Contexte
FR-08 est implémentée pour une heure connue (instant unique ou deux occurrences d'une heure ambiguë) : Ascendant B, Milieu du Ciel B, DSC, IC, 12 maisons égales et maison du Soleil, selon l'annexe § C. Un lieu où l'Ascendant est indéfini le rend absent avec son statut, sans système de substitution.

Pour une heure « à quelques minutes près », l'annexe (§ E, tableau « Statut de l'heure ») demande un « ensemble de positions et de classements possibles », et l'algorithme D3 (étapes 7 et 8) demande de faire varier aussi le lieu et de rendre l'ensemble des signes, maisons et aspects possibles. Trois points ne sont pas fixés :

1. **Intervalle en temps absolu ou en heure locale.** `moteur/natal.py` prend l'instant ± la durée pour chaque occurrence et note que la question « sera à trancher pour l'Ascendant ». Les deux lectures ne diffèrent qu'autour d'un changement d'heure.
2. **Parcours de l'intervalle.** L'Ascendant tourne d'environ 1° en 4 minutes aux latitudes moyennes, mais sa vitesse n'est pas bornée près des cercles polaires, où il peut sauter de 180° (changement de branche). Un échantillonnage à pas fixe peut y manquer un signe ; il faut un pas adaptatif ou une recherche des instants où l'Ascendant franchit chaque frontière.
3. **Incertitude sur le lieu** (étape 7) : la saisie ne porte aujourd'hui aucune incertitude sur les coordonnées.

## Décision (Micky, 21/12/2026) : les ensembles possibles
- **Intervalle en temps absolu** : l'instant plus ou moins la durée, pour chaque occurrence, comme pour le Soleil.
- **Ascendant et Milieu du Ciel** : signes possibles, dans l'ordre du temps, et instants de franchissement. Le parcours se fait au pas d'une minute, resserré tant qu'un angle bouge de plus d'un degré ; un saut de l'Ascendant au-delà du cercle polaire est signalé (`discontinuities_utc`), jamais lissé.
- **Maisons** : les maisons possibles de chacun des dix objets. Les douze cuspides, qui tournent avec l'Ascendant, ne sont pas rendues : statut `varies_over_uncertain_interval`.
- **Aspects** : « certain » si l'orbe est tenu sur tout l'intervalle, « possible » s'il ne l'est qu'à certains instants. Seuls les aspects certains sont dessinés ; le tableau montre les deux.
- **Heure inconnue** : dix objets sur toute la journée locale, sans Ascendant ni maisons (FR-05).
- **Un angle indéfini à un seul instant de l'intervalle est absent** : `undefined_within_uncertain_interval`.
- **Incertitude du lieu** (annexe D3, étape 7) : non réalisée, la saisie n'en porte pas.

Limite connue : à quelques dizaines de mètres du cercle polaire de l'écliptique, deux sauts de l'Ascendant séparés de moins d'une minute pourraient échapper au parcours.

## Autres choix faits avec FR-08, à connaître
- **Orientation de la Terre** : rotation ICRS → ITRS de Skyfield (`framelib.itrs`), avec le temps universel des tables intégrées de Skyfield (les mêmes que pour le Soleil), **sans mouvement du pôle** (effet inférieur à 1″ sur les angles). Le fichier `finals2000A.all` téléchargé n'est toujours pas lu ; manifeste : `earth_orientation = skyfield_itrs_rotation_without_polar_motion`. L'annexe § B (« mouvement du pôle non activé dans le moteur livré ») le permet. À revoir si la porte G2 exige mieux. **À corriger par Micky** (fichier protégé) : le champ `usage` de `iers-finals2000a` dans `donnees/sources.toml` annonce « angles, maisons », ce qui n'est pas le cas.
- **Manifeste** : `natal_model_id = natal_b_j2000_equal12_v1` (annexe § E).
- **Roue du résultat** : orientée sur l'Ascendant quand le résultat n'a qu'une occurrence ; avec deux occurrences, elle reste sur 0° (décision 0012), car les deux Ascendants diffèrent. Quand l'anneau des maisons est dessiné (0,72 R à 0,80 R, annexe § H), les longitudes chiffrées tous les 45°, qui occupaient cette place au MVP, ne sont plus affichées ; la graduation reste.
- **Roue sans naissance** (`/api/boundaries`) : inchangée, `zero_longitude_left`. L'orientation est calculée par l'interface à partir de l'Ascendant reçu ; le champ `orientation = ascendant_left` de l'annexe F n'est pas encore servi par l'API pour un thème.
