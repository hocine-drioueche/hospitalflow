# HospitalFlow v1.0 — validation de la version de portfolio
24 décembre 2026. **Vérification informatique et étude synthétique ; pas de validation clinique ni opérationnelle HUG.** Les données V3 sont inchangées. Les résultats anciens sont conservés sans imputation ; les nouvelles expériences utilisent le moteur de recherche engine/study.py. Les différences historiques/finales ne sont pas un effet pur d'une correction : le budget de calcul et les règles de planification ont changé.

## Corrections et contrôles
| Point de l'audit | Traitement |
|---|---|
| Urgences spécialisées masquées | Page dédiée avec P90 par équipement/zone, bornes censurées et compteurs >24/48 h, comparateur d'astreinte fictif. |
| Reports électifs | Définition corrigée : chaque électif effectivement commencé après son jour cible, une fois ; exclut la file encore en attente. |
| Référence/Pareto | S0 par défaut en annuel, S3/OPT final dans campagne principale, indisponibilité Pareto expliquée, portée sur critères sélectionnés. |
| Validation des expériences | Seeds identiques et attendues, unicité, horizon, n, valeurs finies/non négatives, conservation effectifs, absence partielle détectée. Tests négatifs. |
| Traçabilité | Métadonnées propres des nouvelles campagnes : commandes, versions, graines, horizon, hash entrées et code moteur. Archives anciennes signalées comme historiques. Contrôle lecture seule verify_release.py. |
| Portée des filtres | Export par jour/salles, état solveur filtré par jour/plateau, provenance manifest, mtime des CSV, précision du champ comparatif V1–V3. |
| P80 et sensibilité | Comparaison graphique des P80 agrégés, mélange opht court 25/50/75/100 %, demande ±10 % approximative, durée non couverte +20 %, SSPI +6. |
| État résiduel au planning | Capacité conservatrice : retirer les salles déjà occupées le matin du pool prévu pour la journée, retirer les places SSPI occupées et la marge du plan. Pas d'anticipation des réalisations. |
| Heuristique et solveur | Comparateur glouton indépendant, registre des candidats de durée inéligible, statuts, bornes, gap, planning/commencés ; pilote budget 0,05 vs 0,25 s. |
| Licence, attribution | Notice Zenodo v1 CC BY 4.0 et MD5 vérifiés, NOTICE.md, CITATION.cff. Choix de licence du code laissé à l'auteur avant GitHub. |
| Reproductibilité locale | README, exigences et versions directes constatées, 38 tests ; Docker et Actions retirés sur demande. Installation neuve indépendante non vérifiée. |
| Confidentialité | Inventaire de l'archive, aucune ligne patient réelle ni document interne ; serveur localhost. Revue des fichiers et historique sur machine utilisateur avant push toujours nécessaire. |

## Expérience 1 — urgences, 365 jours, dix réplications
Alternative : une salle robotique et une hybride existantes sont accessibles aux seules urgences durant les créneaux complémentaires (nuit/week-end). Les vacations mixtes restent identiques. Il ne s'agit pas de deux salles physiques supplémentaires. Horaires, personnel, compatibilité clinique et coûts de l'astreinte sont hypothétiques et non validés.

| Indicateur | S0 | S0 + disponibilité spécialisée |
|---|---:|---:|
| Parcours terminés | 25 117,0 | 25 136,4 |
| P90 urgence global, moyenne min | 171,65 | 123,52 |
| Attentes urgentes dont borne >24 h, moyenne | 63,0 | 0,0 |
| Attentes urgentes dont borne >48 h, moyenne | 21,0 | 0,0 |
| Urgences non commencées | 0,3 | 0,3 |

Écart de P90 global −48,13 min, IC95 apparié [−51,12 ; −45,14]. Les compteurs utilisent des bornes d'attente et les seuils 24/48 h sont uniquement descriptifs. Les résultats ne prouvent pas que le scénario est faisable ou sûr. Les heures de vacation augmentent dans l'alternative, donc taux d'occupation et heures hors vacation changent aussi de dénominateur/périmètre ; ne pas interpréter ces écarts comme des économies de personnel.

## Expérience 2 — optimisation finale, 30 jours, dix réplications
| Politique | Terminés | Non commencés | Hors vacations h | Blocage SSPI h |
|---|---:|---:|---:|---:|
| S3 | 2 369,5 | 269,1 | 86,36 | 19,99 |
| Glouton résiduel | 2 387,6 | 251,0 | 109,00 | 8,01 |
| CP-SAT final | 2 386,4 | 252,2 | 110,01 | 7,21 |
| R1 | 2 175,8 | 463,0 | 68,10 | 4,47 |
| R2 | 2 091,6 | 547,1 | 61,60 | 3,87 |
| S3 +6 SSPI | 2 369,5 | 269,1 | 86,30 | 4,35 |

OPT − S3 : +16,9 parcours, IC95 [−9,38 ; +43,18], pas d'avantage de débit statistiquement établi. +23,65 h hors vacations, IC [16,19 ; 31,10] ; −12,78 h blocage, IC [−18,91 ; −6,66]. Glouton − S3 : +18,1 parcours [−7,93 ; 44,13]. Le glouton et CP-SAT ont des résultats de débit proches. 232 sous-problèmes OPTIMAL, 235 FEASIBLE, 193 repli sur 660 appels OPT final ; budget mural 0,05 s. L'optimum journalier n'est pas l'optimum global. La capacité résiduelle conservatrice peut sous-utiliser les ressources libérées plus tard ; c'est une hypothèse explicite de politique, non une correction parfaite du planning. R1/R2 sont des packages de paramètres sans effet causal isolé. Les urgences futures restent prioritaires en exécution sans connaissance anticipée ; pas de garantie clinique.

## Expérience 3 — sensibilités, 30 jours, vingt réplications
| Variante | Demandes | Terminés moyens | Part terminée |
|---|---:|---:|---:|
| S3, mix court 0 % | 2 641 | 2 367,50 | 89,64 % |
| Mix 25 % | 2 641 | 2 421,90 | 91,70 % |
| Mix 50 % | 2 641 | 2 441,65 | 92,45 % |
| Mix 75 % | 2 641 | 2 457,30 | 93,04 % |
| Mix 100 % | 2 641 | 2 487,60 | 94,19 % |
| Demande ~−10 % | 2 359 | 2 290,35 | 97,09 % |
| Demande ~+10 % | 2 904 | 2 414,45 | 83,14 % |
| Durées chirurgie V1 non couvertes +20 % | 2 641 | 2 332,65 | 88,32 % |
| SSPI +6 | 2 641 | 2 369,25 | 89,71 % |

Sélection déterministe par identifiant des cas courts et sous/échantillonnage fixe de demande par identifiant : les proportions réelles peuvent différer légèrement des cibles ; même base de cas pour les graines. Les variantes modifient une hypothèse à la fois, sans estimer de mix réel. Dans le mix 100 %, blocage SSPI 47,32 h vs 23,22 h S3 dans cette campagne ; le débit seul ne suffit pas. Distinguer taux et effectifs lorsque la demande change.

## Expérience 4 — pilote budget de calcul, 7 jours, trois réplications à chaque budget
| Budget | OPT final terminés | OPT h hors vacations | Glouton terminés | S3 terminés |
|---|---:|---:|---:|---:|
| 0,05 s | 533,67 | 22,59 | 530,67 | 544,67 |
| 0,25 s | 540,33 | 28,27 | 530,67 | 544,67 |

Résultats descriptifs non conclusifs (n=3) ; augmenter le temps de solveur peut modifier le programme et le compromis. Les deux campagnes sont séparées des 30 jours et n'ont pas vocation à être annualisées. Les budgets muraux ne garantissent pas des solutions identiques d'une machine à l'autre.

## Ce qui reste à faire — limites scientifiques irréductibles sans données terrain
- Protocole confirmatoire dimensionné sur un objectif de précision, davantage de mois et de réplications pour les événements rares ; estimation exploratoire dans Analyse des scénarios. Les 436 lignes scénario–graine ne sont pas 436 observations indépendantes.
- Modèle plus fin de capacité résiduelle avec libération prévisionnelle des lits et salles et planification des états de départ, demande saisonnière et backlog initial réalistes ; les tests actuels ne couvrent pas tous ces cas. Pas de corrélations entre phases observées. Améliorer le calibrage des queues par procédure, CHOP/OPS validé avec experts ; les lois non couvertes restent des hypothèses.
- Ressources humaines, compétences, instruments, aval, coûts, équité, niveaux d'urgence, règles de transfert et critères cliniques à définir avec l'établissement. Pas de validation opérationnelle et pas de préconisation réelle.
- Revue de la licence du code et des fichiers locaux avant GitHub. Test d'installation propre sur WSL à effectuer chez l'auteur ; versions directes testées ici, sans garantie d'installation via une source publique.
