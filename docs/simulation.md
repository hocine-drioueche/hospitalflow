# HospitalFlow-sim-v1 — moteur SimPy, scénario S0

Démonstrateur indépendant, non affilié aux HUG, sans données patient réelles.
Le générateur V3 est un projet séparé, dont les CSV et le classeur de benchmark
public restent inchangés. Cette simulation vérifie le comportement du modèle
synthétique, pas les performances d'un hôpital réel.

## Démarrage WSL
Décompresser l'archive à côté de HospitalFlow-data-v3, déjà généré.

```bash
cd ~/HospitalFlow-sim-v1
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
python simulate.py --data ../HospitalFlow-data-v3/data --days 30 --out results/s0_30j
python simulate.py --data ../HospitalFlow-data-v3/data --days 365 --out results/s0_annuel
```

Pour 10 réplications de l'année (graines 20270101 à 20270110) :
```bash
python simulate.py --data ../HospitalFlow-data-v3/data --replications 10 --out results/s0_rep10
```
Le premier tirage seulement exporte les journaux détaillés ; chaque réplication
exporte les agrégats. Les quantiles de réplications sont descriptifs, ne sont
PAS un intervalle de confiance de la moyenne. La variabilité correspond aux durées
conditionnelles, non au volume ni au mix des demandes, fixés. Pour comparer des
scénarios, utiliser les mêmes graines, jours et données, puis calculer les
différences appariées. Les IC de ces différences seront ajoutés à l'analyse
comparative avec un nombre de réplications suffisant.

## Contrat de modèle S0

- Année synthétique 2025, minutes depuis le 1er janvier 00h00, horizon fixe.
  Les demandes électives deviennent disponibles à 08h du jour cible ;
  les urgences arrivent selon les instants déjà synthétisés. Pas de temps d'attente
  avant ce jour cible (pas une liste d'attente clinique), pas d'état initial.
- 41 salles de V3, trois zones, types standard/robot/hybride strictement égaux,
  pas de substitution entre équipements ni zones. Les salles d'urgence dédiées
  n'acceptent pas d'électif. Les urgences peuvent utiliser une salle mixte compatible.
  Les urgences passent avant l'électif en file, FIFO dans chaque catégorie,
  pas d'interruption d'une intervention commencée. Les salles d'urgence sont
  examinées d'abord. Ce n'est pas une règle d'urgence clinique validée.
- Calendrier V3 : salles mixtes 08h–17h lundi-vendredi, urgence dédiée 24h/24.
  Les urgences peuvent démarrer dans une vacation ouverte même si elles la
  dépassent. En S0, l'électif en tête ne démarre que si son temps prévu total
  (préparation + chirurgie + réveil + rotation) tient dans le reste de la vacation.
  Exception : premier cas à l'ouverture dont la durée prévue dépasse une vacation
  complète. Aucun contournement du premier électif en file ; choix délibérément simple.
  Une salle occupée par un cas en cours n'est pas préemptée à la fermeture.
- Préparation/anesthésie, chirurgie et réveil occupent la salle séquentiellement.
  La sortie du patient vers SSPI attend une place (FIFO). Pendant cette attente
  la salle est bloquée. Le nettoyage commence après sortie de salle. La SSPI
  fonctionne en parallèle ; une place est libérée en fin de réveil SSPI.
  Soins intensifs directs : disponibilité supposée immédiate, sans capacité aval.
- SSPI : 24/6/6 places (adulte/pédiatrie/maternité), 24h/24. Aucun personnel,
  matériel mobile, brancardier, lit d'hospitalisation ni ambulatoire aval n'est
  modélisé séparément. Pas de gravité différenciée des urgences.
- Pas de drain après l'horizon. Statuts finaux exclusifs : attente_salle,
  en_salle, attente_sspi, en_sspi, termine. « termine » = parcours patient
  modélisé fini, rotation éventuellement encore en cours ; les patients
  non commencés ne sont ni annulés ni perdus. Les temps d'attente des non commencés
  sont censurés à droite ; le champ attente_salle_borne_min est une borne inférieure.
- Aucun gain opérationnel ni taux HUG actuel ne peut être extrapolé de ce scénario.

## Durées aléatoires
Le cas-mix (dont les profils OPS générés) et la demande sont fixés. À chaque
réplication, tirer de nouveau les phases du benchmark allemand, en conditionnant
sur l'OPS et la strate déjà sélectionnés, puis la durée chirurgicale agrégée V3
ou l'hypothèse V1 conditionnelle à la durée prévue. Les autres phases V1 gardent
les lois et bornes du générateur. Le proxy SSPI HUG 2015 est tronqué à 360 min
comme en V2. Les tirages sont indépendants conditionnellement au profil, sans
corrélation additionnelle supposée. Les flux sont identiques entre scénarios ;
les générateurs individuels par cas et phase garantissent des nombres aléatoires
communs. --replay rejoue les durées V3 pour un test de débogage uniquement.

Les options --short-opht (tous les ambulatoires ophtalmologiques assimilés
à la cataracte courte, scénario extrême) et --pacu-add N (N places ajoutées
dans CHAQUE zone) sont des variantes exploratoires et non des solutions validées.
Le moteur ne fait pas encore d'optimisation.

## Sorties
- resultats.json, replications.csv : effectifs, attente P90 des cas commencés,
  backlog final, blocages SSPI, occupation et heures en dehors des vacations.
- interventions_simulees.csv : une ligne par demande, timestamps en minutes,
  temps d'attente et statut final. Les événements non atteints restent vides.
- salles_simulees.csv : occupation = minutes de salle occupée (rotation et attente
  SSPI incluses) à l'intérieur des fenêtres / minutes de vacation théorique.
  Les minutes occupées hors fenêtres figurent séparément (pas des heures de personnel).
- sspi_simulee.csv : pic simultané, capacité, utilisation = minutes-place occupées
  / minutes-place théoriques sur l'horizon 24h/24.
- diagnostic_zone_equipement.csv : répartition du backlog et occupation par plateau/type.
- journal_evenements.csv : trace du passage des patients et de la libération de salle.
- resume_replications.csv si plusieurs tirages : moyenne, écart-type, quantiles 2,5/97,5.
- exemple_resultats/ : S0 annuel exécuté, seed 20270101 ; un tirage, pas un résultat robuste.

Le P90 SSPI ne concerne que les patients admis en SSPI dans l'horizon ; le temps
de blocage cumulé inclut les blocages encore actifs à l'horizon. Le P90 salle
des cas commencés sous-estime potentiellement l'attente de l'ensemble des demandes.
Le backlog et les reports doivent toujours être présentés à côté.
Tous les indicateurs sont de définition locale à ce démonstrateur.

## Vérification
5 tests unitaires : priorité urgente simultanée, blocage SSPI, salles dédiées,
dépassement hors vacation et censure de fin d'horizon. Assertions de non-chevauchement
des salles, capacité SSPI, conservation des cas, compatibilité initiale,
durées et calendriers. Exemple annuel : 31 291 demandes, 25 028 commencées,
25 024 parcours finis, 6 263 non commencées (tous électifs, adulte standard),
occupation globale 49,95 %, P90 attente urgente commencée 168 minutes.
Ce déséquilibre est le symptôme combiné de l'allocation synthétique des ressources,
du case-mix et de la règle S0 (pas une mesure HUG). Le P90 électif est très long,
et ne doit pas être pris pour un délai clinique réel.
Prochaine étape : diagnostic et scénarios de réallocation/compatibilité,
programmation avec OR-Tools, réplications appariées, analyses de sensibilité.
