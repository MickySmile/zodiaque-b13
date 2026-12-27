# 0021 · La fonction commune d'Uranus, Neptune et Pluton quand un signe est incertain

- Date : 27/12/2026
- Statut : **appliquée, option B**, retenue par Micky le 27/12/2026 (« Oui, option B »). Ferme le point 8 de la décision 0019.

## Contexte
L'onglet Conséquences (§ 8) ne donne qu'une fonction pour les trois planètes lentes : « Le registre de l'expérimentation, de l'idéalisation, du pouvoir ». L'inférence interdite qui l'accompagne : « Un nouveau portrait individuel à partir du signe seul ». La décision 0018 (point 2) les fait apparaître seulement par un aspect avec un objet rapide ou avec l'Ascendant.

Dans ce cas, `moteur/assembly.py` (`_functions`) ne cite pas les fonctions quand les deux signes sont connus : citer la fonction commune laisserait croire qu'elle décrit une seule des trois planètes. Mais quand un signe est incertain, la décision 0018 exige les fonctions (l'astre est alors nommé sans son signe), et la fonction commune réapparaît, prêtée à une seule planète.

## Options
| | Option | Effet | Limite |
| --- | --- | --- | --- |
| A | Garder le comportement actuel | La phrase conditionnelle reste, avec la fonction commune entière derrière « fonction examinée » | Prête « l'idéalisation » ou « le pouvoir » à Uranus seul, par exemple ; c'est l'écart que 0019 voulait éviter |
| B | Ne pas lire l'aspect si un signe est incertain et que l'un des astres est une planète lente | L'aspect rejoint les liens non retenus du plan (`set_aside`) ; aucune fonction commune n'est jamais prêtée à une planète | Quelques phrases conditionnelles de moins quand l'heure est incertaine |
| C | Micky écrit au PRD une fonction par planète lente | Le référentiel la transcrit (trois lignes au lieu d'une) ; l'exception disparaît sans autre changement du code | Texte à écrire par Micky ; jusque-là, A ou B s'applique |

## Recommandation
**B maintenant, C si Micky veut un jour des fonctions distinctes.** B est la plus prudente : elle suit la réserve du référentiel (« de portée collective tant que maison, aspects et liens aux objets rapides ne les situent pas »), et un signe incertain situe moins qu'un signe connu. Elle ne demande aucun texte nouveau.

## Application
- Tests d'abord : `test_fr_19_a_slow_planet_is_not_read_with_an_uncertain_sign` (l'aspect Lune–Uranus est lu si le signe de la Lune est connu, écarté et listé dans `set_aside` s'il est incertain) ; `test_fr_19_a_function_shared_by_three_planets_is_not_lent_to_one` couvre maintenant aussi l'heure incertaine.
- Code : `moteur/portrait.py` (`_significant`, la règle d'écart des aspects de la décision 0018, point 3) ; dans `moteur/assembly.py`, l'exception de `_functions` disparaît.
- Rejoué : les dix thèmes de référence, l'heure inconnue et l'heure ambiguë ne changent pas. Seule l'heure à ± 2 h perd 3 phrases sur 55 (Uranus, Neptune et Pluton en aspect avec un Ascendant au signe incertain), soit 2 227 mots au lieu de 2 362.
- Limite : `set_aside` n'est ni servi par l'API ni affiché. L'écran ne dit donc pas qu'un aspect a été écarté, comme pour les autres aspects non lus (décision 0018).
