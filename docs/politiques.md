# HospitalFlow-sim-v2 — diagnostic charge/capacité et politiques

Démonstrateur indépendant, sans données réelles de patient, ni validation
clinique ou organisationnelle HUG. Cette version ne contient pas encore
d'optimiseur OR-Tools : on isole d'abord les effets des hypothèses et des
politiques de programmation pour choisir ce que l'optimiseur devra résoudre.
Le moteur simulate.py V1 est inchangé ; compare.py ajoute des scénarios
via une sous-classe. La V3 data n'est jamais modifiée.

## Installation WSL
Décompresser à côté de HospitalFlow-data-v3, déjà généré.

```bash
cd ~/HospitalFlow-sim-v2
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
```

D'abord vérifier sur un mois, deux réplications :
```bash
python compare.py --data ../HospitalFlow-data-v3/data --days 30 --replications 2 --out results/pilot30j
```

Puis comparer les politiques sur l'année, 10 réplications par scénario :
```bash
python compare.py --data ../HospitalFlow-data-v3/data --days 365 --replications 10 --scenarios S0 S1_ajustement_file S2_polyvalence S3_combine --out results/politiques
```

Séparément, sensibilités d'hypothèses :
```bash
python compare.py --data ../HospitalFlow-data-v3/data --days 365 --replications 10 --scenarios S0 H1_opht_court H2_sspi_plus2 --out results/sensibilites
```

Même graine initiale 20270101 que V1 ; demande, calendrier et tirages par cas
et par phase identiques pour les politiques (sauf durée ophtalmologique dans
H1). S0 obligatoire pour calculer les différences appariées. Chaque résultat
est écrit progressivement dans replications.csv ; le fichier metadata.json
reste en_cours si la comparaison est interrompue ; relancer dans un dossier
distinct ou après sauvegarde. Un scénario utilise exactement les 41 salles de
V3, y compris les quatre salles dédiées 24/24.

## Scénarios
- S0 : FIFO, priorité urgente, compatibilité stricte, identique V1.
- S1 : recherche parmi les 12 premiers électifs du groupe si la tête ne tient
  pas dans le temps de vacation restant ; un dossier peut être dépassé au plus
  trois fois par cette règle sur tout l'horizon. Pas de modification des
  priorités urgentes. Heuristique illustrative, pas un plan optimal.
- S2 : une salle adulte mixte robotique/hybride peut recevoir un cas standard
  si elle n'a pas d'urgence propre en attente, en gardant la priorité urgente
  sur l'électif et en privilégiant sa file propre à priorité égale. Le cas
  standard reste standard (aucun robot utilisé). Jamais de conversion inverse,
  de changement de zone ni d'utilisation élective d'une salle dédiée.
  Cette polyvalence est une hypothèse : équipements disponibles, personnel
  qualifié, nettoyage, compatibilité réglementaire et équipes non vérifiés.
- S3 : combinaison S1+S2 ; mêmes capacités globales.
- H1 : sensibilité extrême de cas-mix ophtalmologique, tous les ambulatoires
  assimilés à des cataractes courtes ; pas une politique ni un gain réalisable.
- H2 : sensibilité à deux places SSPI supplémentaires dans chacune des trois
  zones (six places supplémentaires, pas deux au total), sans coût ni personnel
  supplémentaire modélisé. Pas d'affirmation que cette extension est nécessaire.

Les cas en attente longue ne sont pas annulés. Les règles mêmes de FIFO et
le nombre limité de contournements sont des hypothèses. Le P90 des seuls cas
commencés peut sélectionner les cas plus rapides : on publie aussi le P90
des bornes inférieures d'attente de tous les cas électifs (non commencés
censurés à l'horizon). Ce P90 de bornes n'est pas le vrai P90 des délais complets.
L'état initial est vide, pas de régime stationnaire. Horaires, volumes et
mix ne sont pas rejoués aléatoirement. Toutes les limitations V1 restent
valables (README_v1.md).

## Fichiers
- diagnostic_charge_capacite_annuel.csv : bilan prévu annuel V3, même pour un
  test sur 30 jours ; distingue charge urgente/élective, capacité mixte/dédiée.
  Les minutes prévues ne correspondent pas aux minutes réellement consommées.
- replications.csv : une ligne par scénario et graine ; tous les KPI.
- synthese_ic95.csv : moyenne et IC95 Student des KPI d'un scénario.
- differences_appariees_ic95.csv : scénario moins S0 à graine identique ;
  moyenne de la différence et IC95 Student, non une différence d'intervalles.
  IC vide pour un seul tirage ; pour petits échantillons, interpréter avec
  prudence, particulièrement les comptages rares et bornés.
- metadata.json : paramètres, graines, empreintes SHA-256 des fichiers d'entrée,
  statut du calcul.
- *_file_par_mois.csv : situation de file par groupe tous les 30 jours et en
  fin d'horizon, première réplication.
- *_salles.csv, *_sspi.csv, *_diagnostic_specialites.csv : première réplication.
  Les diagnostics par spécialité sont agrégés par type REQUIS, pas par salle
  effectivement utilisée. Les occupations, elles, sont par salle RÉELLEMENT
  utilisée. Le nombre de cas standard en salles spécialisées est suivi.

Les IC mesurent uniquement l'incertitude Monte-Carlo conditionnelle à la
demande fixe, pas l'incertitude des hypothèses de ressources ni du benchmark.
Les mêmes graines entre scénarios permettent de réduire la variance des
différences. Ne pas traiter les milliers d'interventions comme des réplications
indépendantes. Évaluer les compromis, pas seulement la quantité : urgences,
backlog, dépassements, blocages SSPI, distribution des attentes, charge
des équipes non modélisée. Les résultats d'une seule réplication annuelle
d'exemple servent à vérifier le lancement, pas à décider de la meilleure stratégie.

## Tests
5 tests V1 + 5 tests politiques/IC. Contrôles de compatibilité, priorité urgente,
nombre de dépassements de file borné, IC absent pour une réplication, conservation
des cas et occupations. S0 doit reproduire les agrégats de V1 à graine identique.
Une fois le diagnostic terminé, construire un optimiseur de programmation et
évaluer le planning dans SimPy avec des scénarios appariés.
