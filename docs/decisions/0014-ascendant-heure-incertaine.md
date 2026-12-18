# 0014 · Ascendant, Milieu du Ciel et maisons quand l'heure est incertaine

- Date : 18/12/2026
- Statut : **proposée, à trancher par Micky** ; en attendant, angles et maisons ne sont pas calculés pour une heure incertaine

## Contexte
FR-08 est implémentée pour une heure connue (instant unique ou deux occurrences d'une heure ambiguë) : Ascendant B, Milieu du Ciel B, DSC, IC, 12 maisons égales et maison du Soleil, selon l'annexe § C. Un lieu où l'Ascendant est indéfini le rend absent avec son statut, sans système de substitution.

Pour une heure « à quelques minutes près », l'annexe (§ E, tableau « Statut de l'heure ») demande un « ensemble de positions et de classements possibles », et l'algorithme D3 (étapes 7 et 8) demande de faire varier aussi le lieu et de rendre l'ensemble des signes, maisons et aspects possibles. Trois points ne sont pas fixés :

1. **Intervalle en temps absolu ou en heure locale.** `moteur/natal.py` prend l'instant ± la durée pour chaque occurrence et note que la question « sera à trancher pour l'Ascendant ». Les deux lectures ne diffèrent qu'autour d'un changement d'heure.
2. **Parcours de l'intervalle.** L'Ascendant tourne d'environ 1° en 4 minutes aux latitudes moyennes, mais sa vitesse n'est pas bornée près des cercles polaires, où il peut sauter de 180° (changement de branche). Un échantillonnage à pas fixe peut y manquer un signe ; il faut un pas adaptatif ou une recherche des instants où l'Ascendant franchit chaque frontière.
3. **Incertitude sur le lieu** (étape 7) : la saisie ne porte aujourd'hui aucune incertitude sur les coordonnées.

## Décision provisoire (en vigueur)
- Heure incertaine : `ascendant`, `midheaven`, `houses` et la maison du Soleil sont `null`, avec le statut `not_computed_for_uncertain_time`. L'écran le dit : « Ascendant : non calculé — heure incertaine… ». Rien n'est avancé à la place.

## Proposition à valider
- Intervalle en temps absolu, comme pour le Soleil.
- Ascendant et MC : signes possibles et instants de franchissement, sur le modèle de `_scan` (recherche de racine sur chaque frontière), en contrôlant la continuité ; un saut de branche est signalé, jamais lissé.
- Maison du Soleil : maisons possibles sur l'intervalle.
- Incertitude du lieu : hors périmètre tant que la saisie n'en porte pas.

## Autres choix faits avec FR-08, à connaître
- **Orientation de la Terre** : rotation ICRS → ITRS de Skyfield (`framelib.itrs`), avec le temps universel des tables intégrées de Skyfield (les mêmes que pour le Soleil), **sans mouvement du pôle** (effet inférieur à 1″ sur les angles). Le fichier `finals2000A.all` téléchargé n'est toujours pas lu ; manifeste : `earth_orientation = skyfield_itrs_rotation_without_polar_motion`. L'annexe § B (« mouvement du pôle non activé dans le moteur livré ») le permet. À revoir si la porte G2 exige mieux. **À corriger par Micky** (fichier protégé) : le champ `usage` de `iers-finals2000a` dans `donnees/sources.toml` annonce « angles, maisons », ce qui n'est pas le cas.
- **Manifeste** : `natal_model_id = natal_b_j2000_equal12_v1` (annexe § E).
- **Roue du résultat** : orientée sur l'Ascendant quand le résultat n'a qu'une occurrence ; avec deux occurrences, elle reste sur 0° (décision 0012), car les deux Ascendants diffèrent. Quand l'anneau des maisons est dessiné (0,72 R à 0,80 R, annexe § H), les longitudes chiffrées tous les 45°, qui occupaient cette place au MVP, ne sont plus affichées ; la graduation reste.
- **Roue sans naissance** (`/api/boundaries`) : inchangée, `zero_longitude_left`. L'orientation est calculée par l'interface à partir de l'Ascendant reçu ; le champ `orientation = ascendant_left` de l'annexe F n'est pas encore servi par l'API pour un thème.
