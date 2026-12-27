# 0019 · Un portrait assemblé, sans modèle de langage

- Date : 21/12/2026
- Statut : **principe retenu**, à la demande de Micky (« Je veux que tu fasses le lot 4 aussi »), en réponse à la question posée sur le point 2 de la décision 0016. **Les 14 formules de liaison sont validées par Micky le 21/12/2026** (tableau plus bas). **Lot 4 validé par Micky le 27/12/2026.** Le point 8 (Uranus, Neptune et Pluton) est tranché par la décision 0021, option B, le 27/12/2026.

## Contexte
Le lot 3 donne des propositions et un vérificateur (0018). Le lot 4 en fait un texte à l'écran, relié à la roue (FR-12), sans qu'aucune phrase échappe au contrôle (FR-19).

## Décision
1. **Assemblage.** `moteur/assembly.py` écrit une phrase ou deux par proposition : la condition s'il en faut une, les facteurs, puis les textes transcrits du PRD, chacun derrière une formule de liaison. Aucun modèle de langage, aucun service tiers.
2. **Tout passe par le vérificateur.** Un passage refusé n'est pas rendu : l'API donne son identifiant et la raison, jamais son texte. L'écran dit combien de phrases sont retenues, et pourquoi.
3. **Formules de liaison dans `moteur/liaisons.toml`**, hors du référentiel, car elles ne viennent pas du PRD. Leur version va au manifeste (`text_generator_version`). Un test refuse les adresses à la personne, les noms de signe et d'astre, les chiffres et le vocabulaire interdit ; il ne remplace pas une relecture.
4. **Ordre.** Les fils d'abord, hors chapitre, puis les huit chapitres de l'annexe § I. Pour le Soleil, la Lune et l'Ascendant, la question d'introspection est donnée au chapitre « Introspection », et pas deux fois.
5. **Route `POST /api/portrait`**, à part du thème : si elle tombe en panne, le thème reste lisible. Même saisie, dans le corps de la requête ; rien n'est gardé.
6. **À l'écran**, chaque phrase est un bouton. Elle surligne ses astres, signes, maisons, angle et aspect ; la liste est aussi écrite sous la phrase, avec les règles. Un facteur masqué ou non dessiné est annoncé, et le filtre n'est pas modifié. Une phrase ramène la roue aux 13 signes, car le témoin n'a pas de portrait.
7. **Heure ambiguë** : l'API donne deux portraits ; l'écran attend que l'occurrence soit choisie, comme pour le reste du thème.
8. **Uranus, Neptune et Pluton** : le PRD leur donne une seule fonction pour les trois. Un aspect ne la prête donc pas à l'un d'eux ; ses deux fonctions ne sont alors pas citées. Exception : si un signe est incertain, le vérificateur exige les fonctions (0018), et le registre commun réapparaissait. **Tranché par la décision 0021** : un tel aspect n'est plus lu.
9. **Le vérificateur admet une étiquette de plus**, « fonction examinée », et seulement devant la fonction d'un astre. Sans elle, « en maison VIII (les conditions symboliques de sécurité…) » semblait définir la maison.
10. **Ce qui manque est dit**, sans rien écrire à la place : sens des aspects, domaines des maisons, ressources, réserve sur les relations.

## Formules validées
Aucune ne vient du PRD, sauf « peut servir à explorer », qui en reprend un exemple (onglet Serpentaire § 11), et « fonction examinée », terme de l'annexe § I.

| Où | Formule |
| --- | --- |
| En tête d'une lecture qui dépend de l'heure | Si l'heure exacte de naissance donne bien cette configuration |
| Devant la fonction d'un astre | fonction examinée |
| Avant l'opération du signe | peut servir à explorer le mode symbolique |
| Avant le domaine d'une maison (texte absent aujourd'hui) | domaine de la maison |
| Avant le sens d'un aspect (texte absent aujourd'hui) | relation entre ces fonctions |
| Avant la ressource du signe (texte absent aujourd'hui) | une ressource possible |
| Avant la tension du signe | une tension possible |
| Avant la question d'introspection | une question à garder ouverte |
| Après les astres d'un fil | peuvent se lire ensemble, autour d'un même mode symbolique |
| Après deux astres en aspect | deux fonctions mises en relation |
| Après un astre dont la maison dépend de l'heure | la lecture se situe dans cette maison |
| Avant une tension entre deux signes (bloquée aujourd'hui) | le référentiel propose entre leurs signes une tension à explorer |
| Avant une ressource d'articulation (bloquée aujourd'hui) | le référentiel propose entre leurs signes une articulation à explorer |
| Au chapitre « Introspection » | peut servir à garder une question ouverte |

Exemple assemblé : *Mars en Bélier en maison X (fonction examinée : la manière de mobiliser l'effort et de confronter un obstacle) peut servir à explorer le mode symbolique « Engager ». Une tension possible : « Confondre capacité de décider et nécessité d'affronter ».*

## Conséquences
- `assembly` rejoint les modules d'interprétation que le calcul ne lit jamais (test `test_calculation_never_reads_the_symbolic_referentiel`).
- Le portrait est **partiel** : ni tension ni ressource d'articulation (réserve de 0017), ni domaine de maison, ni sens d'aspect. Les ressources des 13 signes y sont depuis le 27/12/2026 (onglet des fiches développées, PRD 0.5). Dès qu'un texte entre au référentiel, il apparaît sans changer le code ; un test le vérifie.
- Le texte est uniforme : c'est le prix d'un contrôle sans ambiguïté (0018).
- **Règles de l'onglet Serpentaire § 11 non suivies** : la règle 5 (un exemple concret) n'a aucun texte dans le PRD ; rien n'est écrit à la place.
- Les maisons sont en chiffres romains dans les phrases, forme exigée par le vérificateur, et en chiffres arabes ailleurs à l'écran.
- L'en-tête de `referentiel/interpretation.yaml` dit encore que rien ne lit ce fichier. Le corriger change la version du référentiel : à faire avec la transcription des fiches développées.
- Les exports de la roue quittent la carte de la roue pour une carte à part, afin que la roue reste en vue pendant la lecture.
