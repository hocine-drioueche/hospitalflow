# HospitalFlow-opt-v2 — politiques multicritères et marges de sécurité

Démonstrateur de recherche opérationnelle indépendant, sans données patient
réelles. Aucune validation clinique/organisationnelle HUG. L'optimiseur V1
reste inchangé (optimize.py) ; robust.py compare de nouvelles politiques.
« Robuste » signifie ici une politique avec marges fixes et validation
stochastique, pas une optimisation robuste distributionnelle ni des garanties
probabilistes. Valeurs et pondérations non calibrées sur un établissement.

## Démarrage WSL
Décompresser à côté de HospitalFlow-data-v3, déjà généré.

```bash
cd ~/HospitalFlow-opt-v2
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
python robust.py --data ../HospitalFlow-data-v3/data --days 7 --replications 1 --out results/pilot7
python robust.py --data ../HospitalFlow-data-v3/data --days 30 --replications 1 --out results/pilot30
```

Puis dix réplications appariées :
```bash
python robust.py --data ../HospitalFlow-data-v3/data --days 30 --replications 10 --out results/robuste30_rep10
```
Cinq scénarios par réplication ; les trois CP-SAT résolvent jusqu'à 66 problèmes
sur 30 jours. Temps de résolution maximal par problème .5 seconde par défaut,
configurable via --solver-seconds. La limite murale peut produire des solutions
légèrement différentes selon le matériel. Garder les mêmes graines et horizons
dans chaque comparaison. L'année complète est possible mais longue. Pour un
sous-ensemble : --scenarios S3 OPT_V1 R1_equilibre (S3 obligatoire).

## Expériences
- S3 : politique réactive, file ajustée et polyvalence hypothétique.
- OPT_V1 : planificateur journalier CP-SAT V1 intact, marge 30 min.
- R1_equilibre : +10 % sur durées arrondies protégées, réserve de 45 min en fin
  de vacation, poids de pénalité tardive 2000, poids du pic SSPI prévu 2500.
- R2_prudence : +15 %, réserve 60 min, poids tardif 5000, pic SSPI 5000.
- S3_SSPI_plus2 : S3 à capacité SSPI supérieure de deux places PAR plateau
  (six places supplémentaires, pas deux au total), mêmes ressources bloc.
  Comparer directement à S3 pour mesurer l'interaction capacité/débit.
  Le coût des lits, personnel et logistique n'est pas modélisé.

R1/R2 sont des packages de paramètres : leurs différences ne permettent pas
d'isoler l'effet causal propre de chaque facteur. Les marges sont illustratives,
et non quantiles de sécurité calibrés. Si un dossier initialement <=9 h est
protégé, sa durée de planification est plafonnée à une vacation complète pour
éviter de créer artificiellement une exception long cas. Les vrais cas longs
gardent l'exception de début à l'ouverture, extension prévue <=2h.
Les mêmes hypothèses de polyvalence de salle, de cas-mix et de personnel
non modélisé que V1 demeurent.

## Fonction objectif
Pour chaque plateau et jour, sélectionner des dossiers électifs et des créneaux
dans les pools compatibles. Maximiser :
  1000 * somme(poids_i * sélection_i)
  - somme(début_i en slots)
  - lambda_t * somme(max(0, fin protégée_i - cible de fermeture))
  - lambda_p * pic simultané SSPI électif prévu
où poids_i = 100 + 2 min(age_jours,180).
La pénalité de fin tardive est une exposition prévisionnelle par rapport à
la fermeture moins réserve : pas la durée réelle hors vacation. Le pic SSPI
est prévisionnel, capacité Cumulative <= capacité physique moins marge urgente
(2 places adulte, 1 autres) ; pas une garantie de disponibilité réelle.
La fonction pondérée est un score abstrait, non un coût monétaire ou clinique.
La sélection des plus anciens dossiers est bornée à 8 candidats par salle
compatible, aucune garantie de délai maximum. Un plan glouton faisable sert
d'indication initiale et de repli explicite lorsque CP-SAT n'en améliore pas le
score. Le plan est vérifié indépendamment pour compatibilité, unicité,
capacité des pools et SSPI et domaines des créneaux.
OPTIMAL signifie optimum du sous-problème journalier, non l'optimum annuel.

## Exécution SimPy sans anticipation
Durées de simulation et arrivées restent celles de V3. Les marges sont
utilisées aux étapes de planification et de décision de démarrage, jamais pour
modifier le temps réalisé. Le programme électif reste gelé dans sa journée,
à l'exception d'un réordonnancement de dossiers déjà libérés dans le même pool,
parmi les 12 premiers, si la tête ne tient pas dans le temps restant.
Chaque dossier peut être contourné au plus trois fois sur tout l'horizon.
Pas de démarrage avant l'heure planifiée, pas de nouveau cas hors programme,
les urgences compatibles restent prioritaires et non préemptives.
Les dossiers non commencés sont remis en concurrence le lendemain.

## Sorties
replications.csv, synthese_ic95.csv et differences_appariees_ic95.csv :
moyennes et IC Student sur les différences par graine (vs S3 ou OPT_V1),
IC absent pour une seule réplication. Metadata : horizon, graine, scénarios,
empreintes données, statut en_cours/termine. Première réplication :
fichiers *_interventions.csv, *_salles.csv, *_sspi.csv, *_plan.csv et
*_solveurs.csv (pour CP-SAT). Plans : temps prévisionnel et protégé ; démarrage
réel si atteint. Diagnostics solveur : score, objectif glouton, borne,
exposition tardive et pic SSPI prévu pour chaque problème.
exemple_resultats/ : exemple local, une réplication, pas une preuve de gain.

Le tableau user_opt_v1_10reps.csv contient les agrégats des 10 réplications
mensuelles de l'utilisateur (un pilote dédupliqué). Les IC mesurent le seul
bruit Monte-Carlo de durées sur arrivées et mix fixes. Aucun test de supériorité
clinique ni de non-infériorité des urgences. Les demandes non commencées sont
censurées à l'horizon et non annulées. Les heures hors vacations ne sont pas
des heures de travail de personnel.

## Vérification et limites
17 tests unitaires (14 hérités + 3 nouveaux). Les ressources humaines,
compétences, réanimation et lits d'aval ne sont pas encore modélisés. Les
politiques doivent être évaluées sur plusieurs mois et sur paramètres
de demande/capacité alternatifs avant d'envisager leur transposition.
Le personnel n'est pas ajouté artificiellement sans spécification des équipes.
Une baisse d'occupation hors vacations peut simplement refléter un débit moindre :
examiner simultanément demandes non commencées, urgences et SSPI.

pareto_descriptif.csv (généré par robust.py) : écran de non-domination sur
moyennes des 5 critères minimisés (demandes non commencées, urgences non
commencées, P90 urgence, heures hors vacation, minutes blocage SSPI). Ne tient
pas compte des IC, ressources supplémentaires/coûts ni d'autres préférences.
Ce n'est pas une preuve de dominance statistique ou une recommandation.
