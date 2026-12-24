# Champs V2 de la table interventions
Tous les champs hérités sont décrits dans dictionnaire_v1.md. Les identifiants individuels sont fictifs.
| Champ | Définition |
|---|---|
| source_durees_operatoires | benchmark_direct (famille ORL), benchmark_proxy (famille approchée), hypothese_v1 |
| benchmark_ops | Code OPS échantillonné dans le benchmark allemand; non code CHOP ni indication réelle |
| benchmark_loc, benchmark_specialite | Strate et famille du benchmark choisies |
| benchmark_effectif_classe | Effectif agrégé de la classe OPS dans la source |
| benchmark_distribution_chirurgie, benchmark_parametre1_chirurgie, benchmark_parametre2_chirurgie | Famille et paramètres source de la phase incision–fermeture |
| benchmark_source | DOI de la source |
| duree_induction_min, duree_lead_in_min, duree_lead_out_min, duree_emergence_min | Durées tirées, disponibles seulement pour cas couverts |
| duree_preparation_prevue_min, duree_reveil_prevue_min | Sommes des espérances des phases correspondantes, arrondies |
| source_rotation | benchmark_nettoyage_proxy ou hypothese_v1 |
| benchmark_loc_rotation, benchmark_distribution_rotation, benchmark_parametre1_rotation, benchmark_parametre2_rotation | Strate et distribution du proxy nettoyage |
| duree_rotation_prevue_min | Espérance du proxy nettoyage, arrondie |
| source_sspi | HUG_2015_proxy_sspi_adulte_hospitalise, hypothese_v1 ou non_applicable |
Les champs benchmark_* et les phases séparées sont vides quand non couverts. Les agrégats de durée de préparation et de réveil en salle ont été actualisés pour les cas couverts. Le futur simulateur doit utiliser les 5 phases OU leurs regroupements, jamais les deux.
Les tables benchmark_profils, benchmark_couverture et comparaison_durees sont documentées dans README.md; minutes en unité de temps.
