# HospitalFlow-data V3 — benchmark complémentaire, avant SimPy

Projet de démonstration indépendant, sans affiliation HUG. Aucun patient réel,
aucune donnée interne CHFQ. L'année 2025, les 31 291 interventions et les ressources
sont une base de scénario synthétique, et non une reconstitution des HUG.

## Exécution sous WSL
Décompresser dans un répertoire distinct, puis :
```bash
cd HospitalFlow-data-v3
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python generate.py
```
Le point d'entrée régénère V1, V2, puis V3. Les sources et limitations historiques
figurent dans README_v1.md et README_v2.md. Ne pas lancer calibrate_v3.py
sur des interventions déjà V3. Les graines sont fixes pour assurer la reproductibilité.

## Benchmark V3
Costa Jr. (2017), Assessment of operative times of multiple surgical specialties
in a public university hospital, DOI https://doi.org/10.1590/S1679-45082017GS3902,
tableaux 1 et 2 : 8 337 opérations analysées au Brésil, 2011–2012.
Utiliser les statistiques publiées de durée opératoire (et non de temps d'occupation de salle)
comme proxy incision-fermeture. Six spécialités additionnelles, sept profils (cardiovasculaire
et thoracique distincts). Le mélange cardiothoracique utilise les effectifs brésiliens
114 et 231 comme poids, pas le mix HUG. Les distributions lognormales sont reconstruites
à partir de la moyenne et de l'écart-type publiés : sigma²=ln(1+(SD/m)²),
mu=ln(m)-sigma²/2. Le P80 publié est comparé au P80 théorique mais ne sert pas au fit.
Ce ne sont pas des fits sur observations individuelles. La durée prévue est l'espérance
du profil arrondie; la durée réalisée un tirage arrondi, minimum une minute.
Seules les durées de chirurgie de 9 700 interventions sont changées; les autres phases
et toutes les ressources restent V1/V2, y compris les hypothèses pour la SSPI.
Les paramètres des autres phases ne sont pas nécessairement corrélés à la nouvelle durée.

L'ophtalmologie est particulièrement incertaine : le cas-mix brésilien donne environ
111 min de chirurgie en moyenne. En comparaison, une étude time-motion de 140 cataractes
NHS non combinées sous anesthésie locale (18 vacations) rapporte 10,3 min (SD 4,11)
de chirurgie, 19,97 min avec rotation. Source :
https://ris.utwente.nl/ws/files/56267864/Time_Motion_2_.pdf, section Results.
Un scénario extrême séparé applique la loi courte à tous les cas ambulatoires d'ophtalmologie
(2 146), sans présumer leur part réelle de cataractes. Les colonnes de sensibilité ne
remplacent pas la durée principale par défaut. Prévoir des scénarios de mix intermédiaires
lors de SimPy; ne pas assimiler cette sensibilité à une prévision HUG.

## Couverture durée opératoire
V2 : 18 462 cas (59,0 %), dont 2 503 correspondances de famille et 15 959 proxies.
V3 : 9 700 cas supplémentaires issus de statistiques agrégées externes.
Total : 28 162 (90,0 %); 3 129 (10,0 %) restent des hypothèses V1
(pédiatrie, maxillofaciale, autres). Ne pas confondre couverture documentaire,
adéquation clinique des distributions et validation des flux. Aucune validation
opérationnelle ni recommandation aux HUG n'est revendiquée.

## Fichiers
- data/interventions.csv : V3 ; interventions_v1.csv et interventions_v2.csv : références.
- data/benchmark_profils_agreges.csv : source, effectif, moyenne, SD, P80 publié,
  loi, mu_log, sigma_log, P80 théorique et écart, scénario.
- data/comparaison_durees_v3.csv : comparaison V1/V2/V3 par spécialité.
- data/benchmark_couverture.csv : couverture V3 ; benchmark_couverture_v2.csv : V2.
- data/controle_v3.json : contrôles, effectifs et provenance.
- data/hospitalflow.sqlite : tables de demande, de ressources et de benchmark.
- Nouveaux champs : profil_agrege_id, source_agregee_doi, source_agregee_effectif,
  source_agregee_p80_min (n et P80 de la classe publiée, non de l'établissement simulé).
  source_durees_operatoires = benchmark_agrege_proxy pour la nouvelle référence.
  benchmark_parametre1_chirurgie = mu_log, benchmark_parametre2_chirurgie = sigma_log
  pour ces profils; benchmark_ops reste vide (aucun OPS attribué).
  duree_chirurgie_sensibilite_opht_ambulatoire_min et
  duree_chirurgie_prevue_sensibilite_opht_ambulatoire_min sont des durées facultatives
  du scénario court; vides ailleurs.
- Les fichiers de paramètres V1 ne représentent pas les lois calibrées V2/V3.

## Suite
SimPy : rééchantillonner les durées pour chaque réplication, modéliser les vacations,
les priorités, la compatibilité des salles et la SSPI; étudier blocage de salle,
attentes, dépassements, reports, taux d'utilisation. Distinguer vérification du code,
calibration externe et validation de modèle. Tester explicitement les hypothèses
non couvertes, le mix d'ophtalmologie et les capacités.
