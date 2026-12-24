# HospitalFlow V2 — calibration scientifique (avant simulation)
Projet indépendant, non affilié aux HUG. Aucune donnée patient ni donnée interne CHFQ. L'année et les volumes sont synthétiques, calibrés sur agrégats publics HUG. Les tirages de durées ne sont pas des observations historiques.
## Lancement WSL
Décompresser l'archive dans un dossier distinct de V1.
```bash
cd HospitalFlow-data-v2
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python generate.py
```
Le point d'entrée génère d'abord à l'identique les données V1 avec generate_v1.py, puis calibre avec calibrate.py. Ne pas exécuter calibrate.py sur des données déjà calibrées. Le fichier public original est inclus dans benchmark/raw et contrôlé par MD5.
## Sources
- Korzhenevich G., Zander A., Bialas E. (contributeur), 2022, Surgical case mixes and distributions of perioperative surgical process durations for German hospitals, Zenodo, DOI https://doi.org/10.5281/zenodo.7147921, CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ . Fichier original inchangé; données dérivées et correspondances ajoutées par HospitalFlow. 2 035 126 interventions initiales de 212 hôpitaux allemands; 207 635 retenues, 139 hôpitaux, 1 685 groupes, 8 425 distributions principales (5 phases), 17 nettoyage et 16 fermeture-incision.
- Korzhenevich & Zander (2024), Health Care Management Science 27:328–351, https://doi.org/10.1007/s10729-024-09672-9 . Le jeu agrège notamment les urgences et les interventions programmées; les codes OPS allemands ne sont pas convertis en CHOP.
- A low observed-to-expected postoperative mortality ratio in a Swiss high-standard peri-operative care environment, Swiss Med Wkly 2015;145:w14205, tableau 2a, https://access.archive-ouverte.unige.ch/access/metadata/4abb8f18-2ec1-4e4e-824a-8a11d0f419e4/download . SSPI classique: Q1 95, médiane 135, Q3 194 minutes. Échantillon historique, pas données HUG actuelles.
- HUG rapport de gestion 2025 et 2024, AC10: README_v1.md. Aucune extrapolation des durées vers les HUG réels.
## Méthode
1. Garder les 31 291 demandes synthétiques V1, leurs identifiants, dates, urgence, mode de séjour, zone et équipement; ne pas recalculer la composition HUG.
2. Normaliser uniquement la casse/espaces OPS (46 codes de groupes différents en casse entre feuilles); vérifier correspondance exacte des clés, effectifs et 5 phases par classe. Vérifier les moments théoriques des 3 distributions contre les valeurs publiées: lognormale (meanlog, sdlog), gamma (shape, scale), Weibull (shape, scale).
3. Familles: ORL -> Otolaryngology (correspondance de famille), orthopédie -> Trauma, viscérale -> General, gynécologie/obstétrique -> Gyn & Obstetrics (proxies). Les deux dernières partagent un pool dont le mélange des codes ne valide pas leur composition clinique; ne pas interpréter les résultats comme des durées cliniques spécifiques. Pas de correspondance spécifique pour les 9 autres spécialités; leurs durées opératoires V1 restent inchangées.
4. Filtrer hospital LOC en conservant le mode inpatient/outpatient; ordre de fallback documenté: University Clinics, Maximum excl. University Clinics, Specialized, Basic & Regular. General outpatient est absent de University Clinics. Pour Trauma outpatient le pool universitaire est petit (139 observations/4 classes); prévoir sensibilité aux pools non universitaires. Le nettoyage a son propre niveau de provenance (même LOC si disponible, sinon ordre ci-dessus); le proxy A9–P10 ne représente pas uniquement du nettoyage. Fermeture-incision est composite et n'est PAS ajouté aux durées.
5. Pour chaque cas couvert, tirer un OPS pondéré par le nombre d'observations de sa classe et utiliser les 5 distributions conditionnelles au même OPS; leurs tirages sont indépendants conditionnellement à la classe, faute de corrélations publiées. Prévision chirurgie = espérance de la distribution, non durée tirée. Les 5 phases sont arrondies à la minute (minimum 1), puis regroupées en préparation/anesthésie et réveil en salle. Aucun double comptage du temps fermeture-incision. Les processus peuvent se chevaucher en pratique: le simulateur devra décider quels processus occupent la salle et quelles ressources ils mobilisent. L'équipement et la priorité de la demande sont des hypothèses V1, non des attributs observés dans ce benchmark.
6. SSPI: lognormale approximée à partir des quartiles HUG historiques, mu=ln(135), sigma=ln(194/95)/(2*0.67448975), tirages conditionnés à <=360 min et arrondis. Ce conditionnement modifie légèrement les quartiles; il s'agit d'une approximation du groupe SSPI et non d'un modèle validé. Appliquée seulement aux adultes hospitalisés de zone adulte avec destination SSPI; ne pas extrapoler aux ambulatoires, pédiatrie, maternité ou soins intensifs. Ces autres cas gardent leur hypothèse V1 ou 0 si soins intensifs directs.
7. Les résultats sont des tirages synthétiques à graine fixe (20251225). Durant les réplications SimPy il faudra rééchantillonner les durées, et non rejouer systématiquement les tirages stockés, en utilisant les distributions source. Pour les hypothèses V1, définir des distributions de scénario séparément.
## Fichiers
- generate.py: point d'entrée reproductible.
- generate_v1.py: générateur d'origine; calibrate.py: calibration.
- data/interventions.csv: V2; data/interventions_v1.csv: référence intacte de comparaison.
- data/benchmark_profils.csv: statistiques de mélange pondéré par code, mode de séjour et spécialité; variance totale E[Var]+Var[E]. Les profils gyn/obs sont partagés, pas des effectifs distincts à sommer.
- data/benchmark_couverture.csv: provenance, effectifs, statistiques de tirage.
- data/comparaison_durees.csv: V1 vs V2 par spécialité. Différences démonstratives, pas des gains de productivité mesurés.
- data/controle.json: contrôles de génération V1; data/controle_v2.json: provenance et contrôles V2.
- data/hospitalflow.sqlite: tables V2, ressources V1 et trois tables de benchmark dérivées.
- Toutes les autres tables de ressources et parametres_specialites.csv restent les hypothèses V1. La table parametres_specialites.csv n'est PAS la source des paramètres calibrés V2.
- dictionnaire_v2.md: nouveaux champs; dictionnaire_v1.md: champs conservés.
## Limites / prochaine étape
Calibrations externes partielles, pas validation clinique ou opérationnelle. Les volumes institutionnels HUG, scénario 41 salles, urgences, capacités SSPI, horaires et mix d'équipements restent des hypothèses/documentation V1. Aucune simulation SimPy ni optimisation n'a été exécutée à cette étape. Rechercher des benchmarks complémentaires pour les 9 spécialités restantes ou réaliser une sensibilité explicite; spécifier les ressources et la gestion du blocage SSPI avant simulation.
