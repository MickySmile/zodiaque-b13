# 0017 · Matière de la synthèse : ce qui est transcrit, ce qui reste vide

- **Statut** : acceptée par Micky le 21/12/2026
- **Date** : 21/12/2026
- **Portée** : V2, lot 2 (`docs/PLAN.md`) ; prolonge la décision 0013

## Contexte
Le portrait (FR-19) devra relier des fonctions, des signes, des maisons et des aspects. Le PRD donne une partie de ces textes. Ils n'étaient pas encore dans `referentiel/`.

## Décision
1. **Un fichier à part**, `referentiel/interpretation.yaml`, lu par `moteur/referentiel.py` et couvert par l'empreinte. Version : `b13_symbolic_v1-t2`. Les 13 fiches et `regles.yaml` ne changent pas.
2. **Transcrits mot pour mot** :

| Bloc | Source |
| --- | --- |
| Grammaire à quatre rôles, ordre d'application | annexe technique § I |
| Fonctions des dix objets et de l'Ascendant | onglet Conséquences § 8 |
| 12 relations entre signes | onglet Conséquences § 7 |
| 11 lectures et 12 questions de cuspide du Serpentaire | onglet Serpentaire § 7 |
| 10 règles de génération, « à écrire / à ne jamais écrire » | onglet Serpentaire § 11 |

3. **Un seul schéma pour les 13 signes** : chaque signe a le même bloc de lectures. Celui des 12 autres est `missing`. Accord de Micky : les lectures en Serpentaire sont transcrites, mais pas utilisées dans le portrait tant que les 12 autres signes n'ont pas les leurs.
4. **Relations** : la fiche reprend les mots du § 7 de l'onglet Conséquences, seul à donner les 12. L'onglet Serpentaire (§ 9) formule autrement quatre d'entre elles.
5. **Rien n'est servi ni affiché** : ni l'API ni l'interface ne lisent ce fichier. Il attend la relecture du rédacteur et le lot 3.

6. **Les réserves suivent les textes** : chaque bloc garde les phrases du PRD qui en règlent la portée (`introduction`, `caveat`, `closing`).
7. **Provenance** : le PRD n'écrit « (C) » que pour les placements en Serpentaire. Pour les autres blocs, `C` est déduit de leur nature : des règles et des textes écrits pour B13.

## Tranché avant le lot 3
1. **Portée des règles d'écriture.** L'onglet Serpentaire (§ 11) les écrit pour ce signe. La règle 2 donne même ses motifs (« intervention, transmission, consentement… »). Appliquées telles quelles aux 13 signes, elles diffuseraient les motifs du Serpentaire partout. **Tranché par Micky le 21/12/2026** : neuf règles valent telles quelles pour les 13 signes. Pour la règle 2, l'enjeu vient de la fiche du signe concerné ; la liste du PRD ne sert qu'au Serpentaire, comme contenu de ce signe et non comme cas particulier du code.
2. **Portée des fonctions.** Le tableau du § 8 est écrit pour un placement qui change de signe. **Tranché par Micky le 21/12/2026** : ces fonctions servent de définition générale de chaque objet. La réserve du PRD (« jamais la personne ») reste attachée au tableau.

## Deux textes du PRD que le dépôt refuse
Le contrôle de vocabulaire (`scripts/verifications/contenus.py`, protégé) refuse deux phrases du PRD, car il ne distingue pas une phrase citée comme interdite d'une phrase affirmée :

- la conclusion à éviter pour Saturne (onglet Conséquences § 8), à cause du mot « destin » ;
- la réserve qui suit les trois types de relation (onglet Conséquences § 7), à cause du mot « compatibilités ».

Elles ne sont ni réécrites ni découpées pour passer. Les deux cases sont à `null` ; la phrase de clôture du tableau (« Ces exemples ne créent pas de couples privilégiés obligatoires… ») est reprise. **Tranché par Micky le 21/12/2026** : les deux cases restent vides, et le contrôle de vocabulaire ne change pas. Condition : la réserve sur les relations doit être reprise avant d'afficher une relation entre signes.

Les phrases à remplacer (onglet Conséquences § 3 et § 9) restent aussi dehors : un test du jeu F8 les interdit dans `referentiel/`, et les lit directement dans le PRD.

## Conséquences
- Le portrait ne peut pas être complet : `docs/referentiel/champs-manquants.md` liste ce qu'il reste à écrire.
- Le PRD nomme trois types de relation, mais n'en attribue aucun aux 12 relations : le champ n'existe pas, et la question est au rédacteur.
