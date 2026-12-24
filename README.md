<div align="center">

<img src="assets/operating_room.png" alt="Illustration générée d'un bloc opératoire moderne, sans lien avec un établissement réel" width="720">

# HospitalFlow

### Simulation à événements discrets & optimisation des flux opératoires
*Operating Room Simulation & Optimization — Healthcare Operations Research*

**Hocine DRIOUECHE** · Statisticien hospitalier, Département d'information médicale

![Version](https://img.shields.io/badge/version-1.0.0-185774)
![Python](https://img.shields.io/badge/Python-3.12-3776AB)
![SimPy](https://img.shields.io/badge/Simulation-SimPy-007C88)
![CP-SAT](https://img.shields.io/badge/Optimization-OR--Tools-185774)
![SQL](https://img.shields.io/badge/Database-SQLite-4169E1)
![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B)
![Tests](https://img.shields.io/badge/tests-38%20passed-16836B)
![Data](https://img.shields.io/badge/data-synthetic-C56D56)

[Contexte HUG](#1-contexte-et-question-de-recherche) · [Workflow](#3-workflow-scientifique) · [Sources](#4-benchmark-et-calibration) · [Résultats](#7-résultats-expérimentaux) · [Démarrage](#9-installation-et-reproductibilité) · [Limites](#11-limites-et-transfert-en-pratique)

</div>

> [!IMPORTANT]
> HospitalFlow est un **démonstrateur indépendant de recherche opérationnelle hospitalière**, construit à partir de publications publiques et de données d'activité entièrement synthétiques. Il ne représente pas le fonctionnement réel des Hôpitaux universitaires de Genève (HUG), n'est ni affilié ni validé par ceux-ci et ne doit pas servir à programmer des soins réels. Aucun dossier patient ni document hospitalier interne n'est inclus.

## Résumé exécutif

HospitalFlow explore la manière dont la programmation élective, l'imprévisibilité des urgences, la compatibilité des salles et la capacité de réveil interagissent dans un système opératoire. Il articule **analyse de données, modélisation stochastique, simulation à événements discrets, optimisation sous contraintes et aide à la décision**.

| Demandes fictives annuelles | Spécialités | Salles modélisées | Couverture externe des durées chirurgicales | Tests réussis |
| :---: | :---: | :---: | :---: | :---: |
| 31 291 | 14 | 41 | 90,0 % | 38/38 |

**Principaux enseignements du modèle :**

- Sur 365 jours, la disponibilité urgente étendue de deux salles spécialisées existantes réduit de **48,13 minutes** la moyenne des P90 d'attente urgente (IC95 % apparié : −51,12 à −45,14 min). Faisabilité, coûts et personnel non évalués.
- Sur 30 jours, CP-SAT apporte **+16,9 parcours terminés** par rapport à S3, avec un IC95 % [−9,38 ; +43,18] : **aucune supériorité de débit statistiquement établie**. Le comparateur glouton est proche.
- Six places fictives de SSPI supplémentaires réduisent la durée de blocage en salle dans la campagne d'optimisation, mais sans gain moyen de débit observé.
- La sensibilité au niveau de demande et au cas-mix confirme qu'il faut analyser les flux et les contraintes locales conjointement, et non maximiser un unique indicateur.

Ces résultats ne sont pas des gains constatés aux HUG.

## 1. Contexte et question de recherche

### Pourquoi ce projet ?

Le pilotage des blocs opératoires exige de concilier disponibilité des salles, délais, variabilité des durées chirurgicales, activité urgente et élective, ainsi que l'occupation de la salle de surveillance post-interventionnelle (SSPI). Une moyenne globale d'occupation ne suffit pas pour localiser les contraintes.

**Question de recherche :** à demande et ressources synthétiques données, comment comparer différentes organisations de la programmation et de la capacité en tenant compte des aléas et des compromis entre débit, attente, dépassements de vacations et blocage en SSPI ?

### Ancrage documentaire : Hôpitaux universitaires de Genève

La phase de cadrage s'appuie sur les documents institutionnels publics suivants. Chaque information retenue est distinguée de sa traduction en hypothèse de modèle.

| Source institutionnelle | Éléments retenus | Traduction dans HospitalFlow |
|---|---|---|
| [Rapport de gestion HUG 2025, focus chirurgical, pp. 11–12](https://panorama.hug.ch/sites/default/files/2026-03/hug-rapport-gestion-2025.pdf) | 31 291 interventions ; 33 % de chirurgie ambulatoire ; progression de l'activité ; 29 salles centrales adultes | Cible de 31 291 demandes fictives, dont 10 326 ambulatoires, et ordre de grandeur du plateau adulte |
| [Rapport de gestion HUG 2024, pp. 12–13](https://panorama.hug.ch/sites/default/files/2025-03/hug-rapport-gestion-2024.pdf) | Répartition de l'activité par spécialité ; actions sur le lissage des programmes et les flux | Mix des spécialités 2024 appliqué à la cible 2025 ; comparaison de règles de programmation |
| [Dossier de presse AC10, 5 février 2025, pp. 8–9](https://www.hug.ch/sites/interhug/files/presse/2025.02.05_dossier_de_presse_ac10.pdf) | Réorganisation du plateau adulte, configurations robotique et hybride, maternité et pédiatrie ; configuration annoncée avec 41 salles hors CCAG | Trois zones fictives, 41 salles et contraintes de compatibilité technique ; pas de reconstitution de l'organisation réelle |
| [Centre de chirurgie ambulatoire de Genève — projet](https://www.hug.ch/construire-hopital-demain/construction-du-centre-chirurgie-ambulatoire-geneve) et [communiqué d'ouverture](https://www.hug.ch/medias/communique-presse/centre-chirurgie-ambulatoire-geneve-accueille-son-premier-patient) | Transformation du parcours ambulatoire en 2026 | Perspective pour un futur scénario de transfert, non simulé dans cette version |

Le modèle rapproche plusieurs années documentaires pour construire un périmètre stylisé ; il ne constitue donc pas une photographie de l'année 2025 ou 2026. La part urgente (16,7 %), les capacités SSPI, les vacations et leur organisation sont des hypothèses, non des mesures HUG. Les dix salles CCAG et les sept salles interventionnelles ne sont pas ajoutées au modèle.

[Dossier scientifique détaillé : sources, pages, choix et leurs limites →](docs/demarche_scientifique.md)

## 2. Périmètre et données

| Entité | Effectif ou périmètre | Provenance |
|---|---:|---|
| Demandes d'intervention | 31 291 | Générateur synthétique, cible publique 2025 |
| Ambulatoire | 10 326 | Cible 33 %, arrondie |
| Urgences | 5 216 | Hypothèse du générateur |
| Spécialités | 14 | Mix public, subdivisions hypothétiques |
| Salles | 41 | Configuration stylisée |
| Vacations | 11 117 | Calendrier fictif |
| Places SSPI | 36 (24/6/6) | Hypothèse par zone |

Le schéma relationnel comprend les demandes, les salles, les vacations, les capacités SSPI et les profils de durée. Chaque demande possède un identifiant synthétique, une date de disponibilité, une spécialité, un type de séjour, une urgence et des besoins techniques. Les durées prévues sont distinguées des durées réalisées simulées.

| Fichier | Usage |
|---|---|
| [interventions.csv](data_pipeline/data/interventions.csv) | Demandes, durées et provenance |
| [salles.csv](data_pipeline/data/salles.csv) | Zones et compatibilités |
| [vacations.csv](data_pipeline/data/vacations.csv) | Fenêtres de disponibilité |
| [capacites_sspi.csv](data_pipeline/data/capacites_sspi.csv) | Ressources de réveil |
| [benchmark_couverture.csv](data_pipeline/data/benchmark_couverture.csv) | Couverture des références |
| [Dictionnaires](data_pipeline/README.md) | Définitions et génération |

## 3. Workflow scientifique

```mermaid
flowchart TD
    A["Rapports HUG 2024–2025<br/>Programme AC10"] --> C["Cadrage : flux, périmètre et KPI"]
    B["Littérature scientifique<br/>Données publiques agrégées"] --> D["Calibration statistique V1 → V2 → V3"]
    C --> E["Population fictive et ressources<br/>Python · CSV · SQL"]
    E --> D
    D --> F["SIMPY<br/>Simulation événementielle de référence"]
    F --> G["Diagnostic des files, salles et SSPI"]
    G --> H["Politiques de programmation"]
    G --> I["OR-Tools CP-SAT<br/>et heuristique gloutonne"]
    H --> J["Exécution stochastique<br/>graines appariées"]
    I --> J
    J --> K["Analyse statistique<br/>IC95 %, sensibilité, compromis"]
    K --> L["Streamlit + SQLite<br/>Aide à la décision et exports"]
    K -. "réviser les hypothèses" .-> D
    classDef source fill:#EAF3FA,stroke:#185774,color:#17374B;
    classDef core fill:#E3F3F0,stroke:#007C88,color:#17374B;
    classDef result fill:#185774,stroke:#185774,color:#FFFFFF;
    class A,B,C,D,E source;
    class F,G,H,I,J core;
    class K,L result;
```

**Logique méthodologique :** comprendre le fonctionnement et la variabilité avant d'optimiser ; évaluer le plan par une simulation indépendante plutôt que confondre score du solveur et performance réalisée ; réexaminer les hypothèses dès qu'un résultat semble contre-intuitif.

## 4. Benchmark et calibration

### Références scientifiques et utilisation effective

| Étude ou référentiel | Contribution au projet |
|---|---|
| Korzhenevich & Zander (2024). [Leveraging the potential of the German operating room benchmarking initiative for planning: A ready-to-use surgical process data set](https://doi.org/10.1007/s10729-024-09672-9). *Health Care Management Science*, 27, 328–351. [Jeu de données Zenodo (2022)](https://doi.org/10.5281/zenodo.7147921). | Distributions publiées : 207 635 observations retenues, 1 685 groupes OPS, 8 425 distributions principales (cinq phases). Pondération par effectif, sélection du niveau de soins et du type de séjour. |
| Costa Jr. (2017). [Assessment of operative times of multiple surgical specialties in a public university hospital](https://doi.org/10.1590/S1679-45082017GS3902). *Einstein*, 15(2), 200–205. | Étude de 8 337 opérations : moyennes et écarts-types pour six spécialités supplémentaires ; contrôle externe du P80. Reconstruction de lois, pas d'ajustement à des observations individuelles. |
| Wickboldt et al. (2015). [A low observed-to-expected postoperative mortality ratio in a Swiss high-standard peri-operative care environment](https://doi.org/10.4414/smw.2015.14205). *Swiss Medical Weekly*, 145:w14205. [Archive UNIGE](https://archive-ouverte.unige.ch/unige:158520). | Tableau 2a : quartiles historiques SSPI adulte hospitalisé (95, 135, 194 min). Approximation lognormale avec troncature à 360 min. Pas d'estimation actuelle des capacités ni de cible clinique. |
| Roberts et al. [Time-motion study, chirurgie de la cataracte](https://ris.utwente.nl/ws/files/56267864/Time_Motion_2_.pdf). | Sensibilité au mélange de procédures courtes en ophtalmologie ambulatoire, sans supposer la proportion réelle de cataractes. |
| Monks et al. (2019). [Strengthening the reporting of empirical simulation studies: Introducing the STRESS guidelines](https://doi.org/10.1080/17477778.2018.1442155). *Journal of Simulation*, 13(1), 55–67. | Repères de documentation des entrées, ressources, scénarios, réplications et résultats ; pas de certification de conformité STRESS. |
| Sargent (2013). [Verification and validation of simulation models](https://doi.org/10.1057/jos.2012.20). *Journal of Simulation*, 7, 12–24. | Distinction entre vérification informatique, adéquation conceptuelle et validation opérationnelle. |

### Construction progressive de la base

| Version | Méthode | Cas avec référence de durée de chirurgie |
|---|---|---:|
| V1 | Population et durées initiales hypothétiques | 0 |
| V2 | Profils allemands et rapprochement de familles OPS | 18 462 |
| V3 | Ajout des statistiques agrégées de six spécialités | 28 162 (90,0 %) |

| Niveau de provenance V3 | Cas | Part |
|---|---:|---:|
| Correspondance de famille | 2 503 | 8 % |
| Proxy détaillé | 15 959 | 51 % |
| Proxy agrégé | 9 700 | 31 % |
| Hypothèse V1 | 3 129 | 10 % |

La calibration V2 contrôle les moments des lois lognormale, gamma et Weibull : les erreurs relatives numériques maximales constatées sur moyennes et variances sont de l'ordre de 10⁻¹⁴. En V3, la lognormale est reconstruite à partir de la moyenne et de l'écart-type publiés :

```math
\sigma^2 = \ln\left(1+\frac{s^2}{m^2}\right),\qquad
\mu = \ln(m)-\frac{\sigma^2}{2}
```

La couverture de 90 % concerne les **durées chirurgicales uniquement**. Elle ne signifie ni validation clinique, ni concordance CHOP–OPS individuelle, ni représentativité du cas-mix genevois. Les spécialités « autres », maxillofaciale et pédiatrie restent sur des hypothèses V1.

[Pipeline de génération](data_pipeline/README.md) · [Contrôles V2](data_pipeline/data/controle_v2.json) · [Contrôles V3](data_pipeline/data/controle_v3.json)

## 5. Simulation à événements discrets (SimPy)

```mermaid
flowchart LR
    A["Demande élective"] --> C["File / disponibilité"]
    B["Urgence"] --> C
    C --> D["Salle compatible"]
    D --> E["Préparation et anesthésie"]
    E --> F["Chirurgie"]
    F --> G["Réveil / transfert"]
    G --> H{"Place SSPI ?"}
    H -- Oui --> I["SSPI / sortie"]
    H -- Non --> J["Attente en salle<br/>salle indisponible"]
    J --> H
    G -. "Parcours sans SSPI" .-> K["Transfert direct"]
    I --> L["Fin du parcours"]
    K --> L
    H -- "Transfert effectué" --> M["Nettoyage<br/>salle libérée ensuite"]
    K --> M
```

Les événements représentent les demandes, les prises et libérations de ressources et les différentes phases périopératoires. Les urgences sont prioritaires mais n'interrompent pas les actes commencés. Lorsqu'une place de SSPI manque, la salle d'opération reste occupée jusqu'au transfert ; le nettoyage précède la disponibilité suivante.

| Politique | Mécanisme testé |
|---|---|
| S0 | File FIFO stricte, compatibilité et vacations |
| S1 | Recherche d'un cas compatible parmi les premiers dossiers |
| S2 | Mutualisation hypothétique de certaines salles spécialisées vers standard |
| S3 | S1 + S2 sans ressource supplémentaire |
| S0 astreinte | Accès urgent étendu à une salle robotique et une hybride existantes |
| SSPI +6 | Deux places supplémentaires dans chacune des trois zones |

[Moteur SimPy](engine/simulate.py) · [Contrat de simulation](docs/simulation.md) · [Politiques](docs/politiques.md)

## 6. Optimisation sous contraintes (OR-Tools CP-SAT)

Chaque matin, une planification à horizon glissant sélectionne les dossiers électifs disponibles et compatibles et répartit les débuts dans les créneaux de 15 minutes. Les durées prévues participent au calcul ; leurs réalisations futures restent inconnues du solveur.

- **Variables** : sélection des dossiers, choix de pool, début entier et intervalles optionnels.
- **Contraintes** : affectation unique, compatibilité technique, capacités cumulatives salle/SSPI, fenêtres de vacations, réserve de fin de journée.
- **Objectif** : score illustratif de sélection tenant compte de l'ancienneté, préférence pour les débuts précoces ; variantes R1/R2 avec marges et pénalités.
- **État résiduel** : capacité conservatrice sur les salles et places déjà occupées en début de journée ; pas de prévision de leur libération future.
- **Évaluation** : comparaison indépendante avec une heuristique gloutonne, puis exécution stochastique SimPy. Les urgences sont gérées à l'exécution.

Le score du solveur ne correspond ni à un coût en CHF ni à un bénéfice clinique. Le budget mural principal de 0,05 s par sous-problème est exploratoire ; un pilote de 0,25 s est également fourni. Pas de garantie d'optimalité annuelle. Les politiques R1/R2 à marges fixes ne constituent pas une optimisation robuste formelle.

[Études finales](engine/study.py) · [Optimisation historique](engine/optimize.py) · [Variantes](engine/robust.py)

## 7. Résultats expérimentaux

![Résultats des trois campagnes finales : P90 des urgences, différences appariées de débit et sensibilités](docs/figures/resultats.png)

*Figure calculée à partir des CSV de résultats inclus dans le dépôt. Les trois panneaux correspondent à des campagnes distinctes ; les horizons et nombres de réplications sont explicitement indiqués.*

### A · Accès urgent aux équipements spécialisés

365 jours, 10 réplications appariées ; accès aux urgences hors horaires mixtes sur deux salles existantes.

| Indicateur | S0 | Alternative | Écart |
|---|---:|---:|---:|
| Moyenne des P90 urgents (min) | 171,65 | 123,52 | −48,13 |
| Parcours terminés | 25 117,0 | 25 136,4 | +19,4 |
| Urgences non commencées | 0,3 | 0,3 | 0 |
| Attentes urgentes dont borne >24 h | 63,0 | 0,0 | −63,0 |
| Attentes urgentes dont borne >48 h | 21,0 | 0,0 | −21,0 |

IC95 % de l'écart P90 : **[−51,12 ; −45,14] minutes**, réduction de 28,0 % relativement à S0. Les attentes censurées sont analysées avec des bornes ; 24/48 h sont des repères descriptifs, pas des seuils cliniques. L'extension d'horaires modifie aussi les dénominateurs de disponibilité.

[Données de la campagne](results/release/urgences/replications.csv) · [Métadonnées](results/release/urgences/metadata.json)

### B · Programmation et goulot SSPI

30 jours, 10 réplications appariées par scénario, moyennes.

| Politique | Parcours terminés | Non commencés | Heures hors vacations | Blocage SSPI (h) |
|---|---:|---:|---:|---:|
| S3 | 2 369,5 | 269,1 | 86,36 | 19,99 |
| Glouton résiduel | 2 387,6 | 251,0 | 109,00 | 8,01 |
| CP-SAT final | 2 386,4 | 252,2 | 110,01 | 7,21 |
| R1 | 2 175,8 | 463,0 | 68,10 | 4,47 |
| R2 | 2 091,6 | 547,1 | 61,60 | 3,87 |
| S3 +6 SSPI | 2 369,5 | 269,1 | 86,30 | 4,35 |

**CP-SAT − S3** : +16,9 parcours (IC95 % [−9,38 ; +43,18]), +23,65 h hors vacations, −12,78 h de blocage SSPI.

Le débit de CP-SAT et du glouton est proche ; l'intervalle de confiance du gain CP-SAT inclut zéro. Les marges R1/R2 réduisent les dépassements au prix d'une file plus importante. L'augmentation de capacité SSPI réduit les blocages sans modifier le débit moyen dans cette campagne. Ces compromis motivent un arbitrage multicritère et non la sélection automatique d'un maximum.

[Données de la campagne](results/release/optimisation/replications.csv) · [Métadonnées](results/release/optimisation/metadata.json)

### C · Sensibilité aux hypothèses

30 jours, 20 réplications appariées.

| Variante | Demandes | Parcours terminés (moy.) | Taux terminé |
|---|---:|---:|---:|
| S3 | 2 641 | 2 367,50 | 89,64 % |
| Mix ophtalmologique court 25 % | 2 641 | 2 421,90 | 91,70 % |
| Mix court 50 % | 2 641 | 2 441,65 | 92,45 % |
| Mix court 75 % | 2 641 | 2 457,30 | 93,04 % |
| Mix court 100 % | 2 641 | 2 487,60 | 94,19 % |
| Demande ~−10 % | 2 359 | 2 290,35 | 97,09 % |
| Demande ~+10 % | 2 904 | 2 414,45 | 83,14 % |
| Durées non couvertes +20 % | 2 641 | 2 332,65 | 88,32 % |
| SSPI +6 | 2 641 | 2 369,25 | 89,71 % |

La hausse du taux de complétion dans le mix court extrême s'accompagne d'une hausse du blocage SSPI (47,32 h contre 23,22 h S3 dans cette campagne). Analyser conjointement volumes, taux et attentes. Les mélanges et variations de demande sont exploratoires, non estimés à partir des HUG.

[Données de la campagne](results/release/sensibilites/replications.csv) · [Métadonnées](results/release/sensibilites/metadata.json)

### Protocole et vérification statistique

- 8 campagnes, **436 lignes scénario–graine**, dont 296 nouvelles (les 140 lignes historiques WSL restent séparées).
- Graines communes entre scénarios d'une même campagne pour réduire le bruit Monte-Carlo ; IC95 % de Student sur les différences appariées. Les 436 lignes ne sont pas des observations indépendantes.
- Les IC quantifient le bruit Monte-Carlo conditionnel aux entrées et politiques, pas l'incertitude sur un hôpital réel.
- Démarrage sans file initiale ; cas en cours et en attente censurés en fin d'horizon.
- Comparaison uniquement à horizon et campagne identiques. Les historiques d'optimisation diffèrent des nouveaux scénarios par leur politique et leur budget de calcul ; ne pas agréger ni annualiser les résultats mensuels.

[Rapport de validation intégral](docs/validation_finale.md) · [Intégrité de la version](results/validation_integrite.json) · [Campagnes historiques](results/experiments/manifest.json)

## 8. Tableau de bord interactif

<table>
<tr><td width="45%"><img src="assets/recovery_unit.png" alt="Illustration générée d'une salle de réveil" width="100%"></td><td>

**Sept espaces d'analyse Streamlit**

1. Vue d'ensemble des indicateurs
2. Analyse des scénarios, IC95 %, compromis et exports
3. Activité, spécialités et benchmark
4. Flux, ressources, Gantt, plans et solveurs
5. Urgences et contraintes par équipement/zone
6. Exploration SQL (SQLite en mémoire)
7. Méthodologie, provenance et limites

</td></tr>
</table>

Le tableau de bord utilise les résultats déjà calculés. Il ne requiert pas de recalculer la simulation pour consulter les campagnes. Les illustrations ne sont pas des photographies des HUG.

## 9. Installation et reproductibilité

Python 3.12 est la version testée sur la version de référence. Depuis le répertoire du projet cloné ou décompressé, sous Linux / WSL :

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python verify_release.py
streamlit run app.py
```

Ouvrir **http://localhost:8501**. Le serveur est configuré pour rester local. Les fichiers d'entrée et les résultats des campagnes sont fournis.

### Tests

```bash
python -m unittest discover -s tests -v
(cd engine && python -m unittest discover -s tests -v)
```

La version de référence compte 38 tests réussis (22 moteur, 16 analytique/interface). [Journal moteur](results/tests_moteur.txt) · [Journal interface](results/tests_interface.txt). Les empreintes SHA-256 des entrées et du code moteur sont vérifiées par [verify_release.py](verify_release.py). Les versions directes constatées sont documentées dans [requirements-tested.txt](requirements-tested.txt), sans verrou transitif complet.

### Reproduire les études

Les commandes suivantes écrivent de nouvelles campagnes dans un dossier ignoré par Git. Une régénération du pipeline modifie les entrées : conserver une copie des données de référence et vérifier les empreintes avant comparaison.

```bash
# Données synthétiques et calibration V1–V3 (si régénération souhaitée)
python data_pipeline/generate.py

# Simulation annuelle
python engine/study.py --group urgences --days 365 --replications 10 --out results/runs/urgences

# Analyses de sensibilité
python engine/study.py --group sensibilites --days 30 --replications 20 --out results/runs/sensibilites

# Optimisation finale
python engine/study.py --group optimisation --days 30 --replications 10 --solver-seconds .05 --out results/runs/optimisation
```

Les budgets muraux du solveur peuvent produire des solutions différentes selon le matériel. Lancer les études est facultatif pour le tableau de bord. Pour régénérer uniquement le graphique de ce README, installer facultativement matplotlib puis lancer `python docs/figures/generate_figures.py`.

## 10. Architecture du dépôt

```text
HospitalFlow/
├── app.py                          # Interface Streamlit
├── analytics.py                    # Appariement, calculs et vérifications
├── verify_release.py               # Vérification des entrées et des campagnes
├── data_pipeline/
│   ├── generate.py                 # Orchestration de génération/calibration
│   ├── generate_v1.py
│   ├── calibrate.py
│   ├── calibrate_v3.py
│   ├── benchmark/                  # Source agrégée avec attribution
│   └── data/                       # Tables synthétiques et contrôles
├── engine/
│   ├── simulate.py                  # Simulation SimPy
│   ├── compare.py                   # Politiques et comparaison historique
│   ├── optimize.py                  # CP-SAT
│   ├── robust.py                    # Variantes à marges
│   ├── study.py                     # Campagnes finales
│   └── tests/
├── results/
│   ├── experiments/                 # Résultats historiques WSL
│   ├── demo30/                      # Démonstration historique indépendante
│   └── release/                     # Résultats, traces et métadonnées versionnés
├── docs/                           # Démarche, méthodes, validation et figures
├── assets/                         # Illustrations générées
├── tests/                          # Tests analytiques et interface
├── CITATION.cff
└── NOTICE.md
```

## 11. Limites et transfert en pratique

| Limite actuelle | Prolongement scientifique et opérationnel |
|---|---|
| Pas de validation sur données réelles locales | Définir les événements avec les équipes et valider sur période distincte |
| Proxies de durée et cas-mix incomplet, dépendances non observées | Calibrer par intervention et type de séjour à partir de données autorisées |
| Horizon initial vide et demande largement fixe | Modéliser backlog initial, saisonnalité et aléas d'arrivée |
| Capacité résiduelle conservatrice et budgets de calcul limités | Modéliser les libérations prévisionnelles et dimensionner les expériences |
| Absence de personnel, compétences, lits aval, coûts et risque clinique | Intégrer ces dimensions avec chirurgie, anesthésie, logistique et direction |
| Pas de process mining ni de Lean mis en œuvre ici | Étudier des traces autorisées et cartographier les processus en ateliers |

Les heures hors vacations correspondent à des **heures d'occupation de salle**, et non à des heures supplémentaires du personnel. Aucun retour sur investissement, bénéfice clinique ou préconisation institutionnelle n'est déduit.

## 12. Citation, attribution et auteur

**Hocine DRIOUECHE** — statisticien hospitalier, Département d'information médicale. Projet personnel de portfolio en ingénierie des flux et recherche opérationnelle appliquée aux soins.

```bibtex
@software{drioueche_hospitalflow_2026,
  author = {Drioueche, Hocine},
  title = {HospitalFlow: Simulation et optimisation des flux opératoires},
  year = {2026},
  version = {1.0.0}
}
```

[CITATION.cff](CITATION.cff) · [NOTICE — sources et droits](NOTICE.md)

Le classeur de référence de Korzhenevich, Zander et Bialas provient de Zenodo (licence CC BY 4.0, voir NOTICE). Les rapports HUG et les articles sont référencés, non redistribués. La licence du code n'est pas déclarée : aucun droit supplémentaire de réutilisation n'est présumé.

---

<div align="center">

**HospitalFlow** · Data science hospitalière · Simulation stochastique · Recherche opérationnelle  
*De la compréhension des flux à l'évaluation de scénarios d'aide à la décision.*

</div>
