# HospitalFlow — base synthétique v1
Projet indépendant, non affilié aux HUG. Aucune donnée patient, aucune donnée confidentielle du CHFQ, aucune donnée individuelle réelle. 
**Ce jeu est une demande chirurgicale fictive pour tester un futur simulateur, et non une reconstruction de l'activité réelle des HUG.** Les durées tirées sont des entrées stochastiques, pas des observations historiques. Les dates cibles ne sont pas un planning opératoire optimisé.

## Références publiques et périmètre
- Rapport gestion HUG 2025, pp. 11–12 : 31 291 interventions, 33 % ambulatoire, 38 % orthopédie + viscérale, 29 salles centrales adultes. https://panorama.hug.ch/sites/default/files/2026-03/hug-rapport-gestion-2025.pdf
- Rapport gestion HUG 2024 : composition publiée (orthopédie 24 %, viscérale 14 %, ophtalmologie 11 %, gynécologie 9 %, ORL 8 %, urologie 6 %, neurochirurgie 4 %, obstétrique 4 %, autres 20 %). On utilise cette composition 2024 comme approximation du volume 2025. https://panorama.hug.ch/sites/default/files/2025-03/hug-rapport-gestion-2024.pdf
- Dossier AC10 2025 pp. 8–9 : 29 salles centrales adultes, projet de périmètre après ouverture ambulatoire comprenant aussi 6 salles maternité et 6 pédiatrie (41 au total). https://www.hug.ch/sites/interhug/files/presse/2025.02.05_dossier_de_presse_ac10.pdf
- HUG annonce l'ouverture du centre ambulatoire en 2026 : https://www.hug.ch/medias/communique-presse/centre-chirurgie-ambulatoire-geneve-accueille-son-premier-patient
- Benchmark Korzhenevich & Zander 2024 : https://doi.org/10.1007/s10729-024-09672-9 ; données référencées https://doi.org/10.5281/zenodo.7147921. Non téléchargées ni utilisées dans v1.
- OFSP statistiques hospitalières : https://www.bag.admin.ch/fr/chiffres-cles-des-hopitaux-suisses ; OFS CHOP : https://www.medical-classifications.bfs.admin.ch/fr/ ; non utilisées dans v1.

Les périmètres 2025/2026 sont distincts : on utilise un calendrier fictif 2025 et une configuration stylisée de 41 salles inspirée du périmètre annoncé, non un inventaire constaté en 2025. Le centre ambulatoire 2026 sera étudié comme scénario séparé, sans double comptage. Les 31 291 interventions sont un agrégat institutionnel et ne concernent pas seulement les 29 salles adultes. Certaines publications HUG donnent des totaux différents ; le rapport de gestion est notre référence unique.

## Hypothèses non publiées
Subdivision des autres spécialités, types et nombres de salles par technologie (3 robot, 2 hybride à titre indicatif), affectations de zone, horaires, jours ouvrables lundi–vendredi hors modélisation fériés, 4 salles dédiées urgences ouvertes 24h/24, 36 places SSPI, urgences, distributions lognormales tronquées des durées et destinations, variabilité conditionnelle. Toutes sont modifiables dans generate.py. Aucun taux d'occupation ni objectif de performance n'est imputé aux HUG. Les ressources humaines et les lits d'aval ne sont pas encore modélisés. Les urgences nécessitant équipements spécialisés hors horaires représentent une contrainte à traiter dans le futur simulateur (non résolue ici). Les patients orientés directement en soins intensifs n'ont pas de durée SSPI.

## Fichiers
- interventions.csv : une ligne par intervention synthétique, demande, date cible, spécialité, mode de séjour, urgence, durée prévue et durées tirées, destination postopératoire ; aucun horaire opératoire réalisé.
- salles.csv : capacité fictive, zone, équipement et usage.
- vacations.csv : calendrier de disponibilité par salle, pas encore affecté par spécialité ni doté en personnel.
- capacites_sspi.csv : hypothèses de capacité par zone.
- parametres_specialites.csv : paramètres et provenance des parts.
- hospitalflow.sqlite : les cinq tables accessibles en SQL.
- controle.json : résultats des contrôles structurels.
- dictionnaire.md : définitions des champs.

## Exécuter sous WSL / Python
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python generate.py
```
Le générateur utilise une graine fixe (20251224). Les tests intégrés vérifient les volumes, clés, compatibilité structurelle, calendrier et cohérence SSPI. Ils ne prouvent pas la faisabilité d'un planning ni la validité opérationnelle du modèle.

Étape suivante : obtenir les distributions du benchmark public, réviser les paramètres, puis simuler une politique de référence (SimPy) et comparer les programmes générés par OR-Tools avec réplications appariées.
