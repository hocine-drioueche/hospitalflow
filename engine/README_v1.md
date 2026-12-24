# HospitalFlow-opt-v1 — optimisation CP-SAT & validation stochastique

Démonstrateur indépendant non affilié aux HUG, sans donnée patient réelle, non
qualifié pour un usage clinique. Les données V3, ressources et hypothèses de
HospitalFlow-sim-v1/v2 sont inchangées. Ce premier optimiseur est une politique
journalière glissante, pas un plan annuel statique ni un optimum global.

## Lancer sous WSL
Décompresser à côté de HospitalFlow-data-v3. Aucune modification des autres dossiers.
```bash
cd ~/HospitalFlow-opt-v1
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
python optimize.py --data ../HospitalFlow-data-v3/data --days 7 --out results/pilot7
python optimize.py --data ../HospitalFlow-data-v3/data --days 30 --replications 1 --out results/pilot30
```
Puis 10 répétitions appariées, même demande, mêmes lois, mêmes graines :
```bash
python optimize.py --data ../HospitalFlow-data-v3/data --days 30 --replications 10 --out results/rep10
```
Le calcul annuel est possible (--days 365), mais potentiellement long (jusqu'à
trois résolutions CP-SAT par jour ouvré, par réplication). Commencer sur 30 jours.
--solver-seconds .5 fixe une limite murale par problème. Le solveur peut s'arrêter
sur une solution faisable et non prouvée optimale. La limite murale peut faire
varier légèrement la solution selon le matériel. --reserve-min 0/15/30/45/60,
--strict pour interdire la polyvalence de l'optimiseur (S3 reste le comparateur
polyvalent ; interpréter la comparaison en conséquence).

## Architecture
S0 FIFO et S3 (file ajustée + hypothèse de polyvalence) sont les comparateurs du
même horizon, mêmes seeds. OPT résout à chaque matin 08 h, après réception
des demandes du jour, les affectations électives et heures prévues
pour la vacation. L'ensemble des interventions futures, les durées réalisées,
les urgences futures et les tirages de SSPI sont inconnus du planificateur.
Il utilise seulement les durées prévues V3, les paramètres de durée SSPI,
les files actuelles et les ressources théoriquement ouvertes.
Chaque plateau résolu séparément ; les salles identiques sont représentées
par un pool (capacités cumulatives), pas une affectation à une salle nominative.
Candidats : jusqu'à 8 dossiers les plus anciens par salle compatible, par
type requis ; le modèle n'optimise pas toute la liste d'attente. La sélection
des candidats est donc une heuristique. L'âge améliore la priorité, sans
garantie de délai maximum. Aucune priorité clinique élective n'est connue.

## Formulation
Unité = 15 minutes ; durées prévues arrondies au-dessus, phase SSPI estimée
à partir du proxy historique/adulte ou de la loi V1 du groupe.
Pour chaque dossier i, choix binaire x(i,k) du pool k (ou non sélectionné),
début s(i), intervalle d'occupation de salle d(i) et intervalle de SSPI prévu
décalé de préparation+chirurgie+réveil. Contraintes :
- somme des x(i,k) <= 1, compatibilité zone/type, aucune salle dédiée à l'électif.
- Cumulative sur les intervalles optionnels de chaque pool, capacité = salles
  mixtes ouvertes. Grille 08-17, réserve terminale nominale 30 min.
- Si un cas ne tient pas dans la fenêtre avec réserve mais tient dans une
  vacation entière, départ à l'ouverture possible. Cas de durée >9h :
  départ à l'ouverture, extension prévue au maximum 2h ; dans la V3 les
  prévisions électives sont <=547 min. Pas de dépassement planifié ordinaire.
- Cumulative SSPI élective sur le plateau : capacité physique moins 2 places
  adultes, moins 1 en maternité/pédiatrie, minimum 1. C'est une marge prévue
  pour les urgences, pas une réservation réelle ni la prise en compte du
  niveau d'occupation réel de la SSPI à 08h.
- Objectif maximal : somme 1000*(100+2*min(age_jours,180))*sélection -
  somme des débuts en slots, pour valoriser débit et anciens dossiers.
  Les pondérations sont des hypothèses et non des utilités cliniques.
  Contraintes et objectif ne représentent ni les chirurgiens ni le personnel.

Greedy construit une solution initiale faisable, CP-SAT tente de l'améliorer ;
si le solveur ne retourne pas de solution au moins aussi bonne, la solution
greedy vérifiée est utilisée et identifiée FALLBACK_GREEDY. Les plans sont
vérifiés indépendamment (unicité, compatibilité, chevauchement, capacité SSPI
et domaines temporels). Statuts OPTIMAL, FEASIBLE, FALLBACK_GREEDY, EMPTY,
objectifs, bornes et temps de résolution sont écrits séparément.
OPTIMAL signifie optimal pour le sous-problème journalier et ses candidats,
pas optimal pour l'année ou le fonctionnement réel.

## Exécution stochastique
Les cas choisis sont libérés à partir du début prévu avec priorité aux urgences
éligibles, sans interruption d'une chirurgie. Dans un pool, le premier cas du
programme attend une salle disponible ; si le temps prévu restant ne suffit
plus, le cas n'est pas commencé. Le plan du jour est abandonné après fermeture,
les cas restants sont remis en concurrence le lendemain (pas d'annulation).
Pas de remplissage hors programme. On peut donc observer moins d'actes qu'en
politique réactive S3. Une affectation prévue répétée plusieurs jours compte
plusieurs fois : affectations_planifiees n'est pas le nombre de patients uniques.
Les contraintes de disponibilité et chevauchement réelles sont gérées par SimPy,
y compris la SSPI, les urgences et la rotation ; les prévisions ne sont pas
substituées aux durées tirées. Les comparaisons utilisent des flux aléatoires
communs conditionnels au même cas. Le P90 des seuls cas commencés est sélectif,
complété par P90 de la borne inférieure d'attente élective censurée à l'horizon.

La polyvalence reste une hypothèse (personnel, équipements, réglementations
non validés). Pas d'équipe chirurgicale/anesthésie ni de lit aval modélisés,
état initial vide, aucune caractérisation réelle HUG. Une baisse de blocage
SSPI peut aussi provenir d'un débit inférieur. Comparer les volumes à côté
de la SSPI, des urgences et des dépassements. Aucune conclusion clinique.

## Sorties
- metadata.json : paramètres, empreintes de données et statut du calcul.
- replications.csv : S0, S3, OPT par graine ; indicateurs, appels solveur,
  repli glouton, respect du programme (affectations démarrées le jour prévu).
- differences_appariees_ic95.csv : delta scénario moins S0 ou S3, intervalle
  Student à partir des différences par graine (vide si un seul tirage).
- OPT_plan_repN.csv : programme quotidien par pool, début prévu, durée prévue,
  démarrage effectif le jour prévu et début réel ; lignes non démarrées conservées.
- OPT_solveurs_repN.csv : problèmes journaliers par plateau, taille, statut,
  objectifs (dans une unité de score abstraite), borne du solveur quand disponible.
- *_interventions.csv, *_salles.csv, *_sspi.csv : première réplication.
- exemple_resultats : exemple local, un tirage seulement. Ne pas traiter les
  milliers d'interventions comme des réplications indépendantes.

La version suivante devra étudier l'interaction polyvalence × capacité SSPI
ainsi que la réserve, une meilleure politique de reprogrammation et une
évaluation 10+ réplications. Un modèle à horizon plusieurs jours et des
contraintes de personnels/compétences sont nécessaires avant de prétendre
à une planification opérationnelle.

diagnostic_annuel_v2_10_reps.csv : agrégats des 10 réplications annuelles
V2 transmises par l'utilisateur (S0 dupliqué et identique dans les deux séries,
dédupliqué). Les autres fichiers d'exemple proviennent du test OPT local
de 30 jours et ne doivent pas être comparés directement aux chiffres annuels.
