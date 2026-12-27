# 0021 · La fonction commune d'Uranus, Neptune et Pluton quand un signe est incertain

- Date : 27/12/2026
- Statut : **proposée, à trancher par Micky.** Rien n'est appliqué : le code suit aujourd'hui l'option A. Ferme le point 8 de la décision 0019 une fois tranchée.

## Contexte
L'onglet Conséquences (§ 8) ne donne qu'une fonction pour les trois planètes lentes : « Le registre de l'expérimentation, de l'idéalisation, du pouvoir ». L'inférence interdite qui l'accompagne : « Un nouveau portrait individuel à partir du signe seul ». La décision 0018 (point 2) les fait apparaître seulement par un aspect avec un objet rapide ou avec l'Ascendant.

Dans ce cas, `moteur/assembly.py` (`_functions`) ne cite pas les fonctions quand les deux signes sont connus : citer la fonction commune laisserait croire qu'elle décrit une seule des trois planètes. Mais quand un signe est incertain, la décision 0018 exige les fonctions (l'astre est alors nommé sans son signe), et la fonction commune réapparaît, prêtée à une seule planète.

## Options
| | Option | Effet | Limite |
| --- | --- | --- | --- |
| A | Garder le comportement actuel | La phrase conditionnelle reste, avec la fonction commune entière derrière « fonction examinée » | Prête « l'idéalisation » ou « le pouvoir » à Uranus seul, par exemple ; c'est l'écart que 0019 voulait éviter |
| B | Ne pas lire l'aspect si un signe est incertain et que l'un des astres est une planète lente | L'aspect reste dans la liste des aspects écartés, avec sa raison ; aucune fonction commune n'est jamais prêtée à une planète | Quelques phrases conditionnelles de moins quand l'heure est incertaine |
| C | Micky écrit au PRD une fonction par planète lente | Le référentiel la transcrit (trois lignes au lieu d'une) ; l'exception disparaît sans autre changement du code | Texte à écrire par Micky ; jusque-là, A ou B s'applique |

## Recommandation
**B maintenant, C si Micky veut un jour des fonctions distinctes.** B est la plus prudente : elle suit la réserve du référentiel (« de portée collective tant que maison, aspects et liens aux objets rapides ne les situent pas »), et un signe incertain situe moins qu'un signe connu. Elle ne demande aucun texte nouveau.

## Si B est retenue
- Tests d'abord : un aspect entre une planète lente et un objet rapide au signe incertain ne donne aucune proposition, et il est listé parmi les aspects écartés avec sa raison ; avec les deux signes connus, rien ne change.
- Le code : la règle d'écart des aspects (décision 0018, point 3), plus l'exception de `_functions`, qui disparaît.
- Les dix thèmes de référence sont rejoués ; le nombre de phrases retirées est noté au journal.
