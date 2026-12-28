# 0023 · Écarts relevés dans les onglets des variantes (lot 5)

- Date : 28/12/2026
- Statut : **point 1 tranché et corrigé au PRD** par Micky le 28/12/2026 (« Oui, ta forme », onglet `b13_variants_v2`) ; points 2 à 6 ouverts. Le PRD ne se corrige pas dans le dépôt : seul Micky peut modifier les onglets `docs/prd/05-variantes.md` et `docs/prd/06-maisons-aspects.md`.
- Portée : V2, lot 5 (`docs/PLAN.md`) ; décision 0022, option C.

## Contexte
Le lot 5 a transcrit les deux onglets du PRD 0.6 : 116 lignes de variantes dans `referentiel/variantes.yaml` et 17 domaines de maison et sens d'aspect dans `referentiel/interpretation.yaml`. Les tests retrouvent chaque texte mot pour mot. La relecture `gardien-contenus` du 28/12/2026 relève un écart bloquant et quelques remarques. Tous viennent des onglets, pas de la transcription.

## Écart bloquant
1. **`sign.Oph.operation`, variante 1** : « Mettre en œuvre un savoir-faire en acceptant d'être corrigé ». L'accord au masculin suppose le genre de la personne, ce qu'interdit la règle 3 de l'onglet 05 (§ 2). L'original, « en restant corrigible », n'en suppose aucun. Tant que l'onglet garde cette variante, le critère du lot 5 (relecture `gardien-contenus` sans écart) n'est pas atteint.
   - **Retenu** par Micky : « Mettre en œuvre un savoir-faire en acceptant la correction ». Micky le dépose dans l'onglet 05 et passe la version de l'onglet à `b13_variants_v2` ; la transcription suit.

## Remarques soumises à Micky (non bloquantes)
2. **`sign.Sco.operation`, variante 1** : on lit couramment « passer de l'autre côté » comme « mourir ». Or l'onglet 06 (§ 4, point 3) écarte la mort parce qu'elle mène à la prédiction.
3. **`aspect.square.meaning`, variante 2** : « Un angle droit » donne la mesure de l'aspect, que l'original (« Un croisement ») évitait (règle 1).
4. **`point.Moon.function`, variante 1** : « les habitudes du cœur » est une figure, mais avec un mot du corps, alors que l'onglet Conséquences (§ 3) exclut l'anatomique. Le risque est faible.
5. **« maîtrise », « maîtriser »** (`sign.Ari.introspection_question` et `sign_relation.Sco-Oph.tension`, variante 2 de chacune) : ici, le mot veut dire « savoir-faire » et non la maîtrise planétaire. Ce n'est pas une catégorie héritée active, et le contrôle de vocabulaire les admet.
6. **Source de la maison VII** : l'onglet 06 (§ 4, point 2) demande de citer « Serpentaire § 11 ». Là, le texte ne figure qu'en minuscule, au milieu d'un exemple. La transcription cite donc l'onglet 06 § 2, où il figure mot pour mot, comme pour les 11 autres maisons. À confirmer par Micky.

## Conséquences
- Code et tests du lot 5 : prêts, et `verify` est vert. Le point 1 corrigé, le lot 5 est validé le 28/12/2026.
- Si Micky corrige l'onglet 05, la transcription est refaite et `test_fr_19_each_variant_is_a_row_of_the_prd` vérifie qu'elle correspond. Changer `version` dans l'onglet change `text_generator_version` au manifeste.
