# HospitalFlow — dossier scientifique et méthodologique
**Hocine DRIOUECHE · Ingénierie des flux opératoires · 24 décembre 2026**

Projet de portfolio indépendant, construit sans données de patients ni informations internes du CHFQ. Les données de demande et de ressources sont synthétiques. Les publications institutionnelles et scientifiques servent à définir un scénario documenté, non à reconstituer le fonctionnement réel des HUG.

## 1. Enjeu institutionnel et question d'étude

La lecture des rapports de gestion et du programme AC10 situe le projet dans un contexte de hausse d'activité, de modernisation des plateaux, de diversification des équipements et de transformation ambulatoire. Le rapport 2024 fait notamment état de travaux sur les flux et le lissage de la programmation ; celui de 2025 relève la progression de l'activité et le transfert ambulatoire prévu pour 2026.

**Question :** à demande et ressources synthétiques identiques, quels compromis entre parcours terminés, délais, backlog, dépassements de vacations et encombrement de la SSPI obtient-on en faisant évoluer les règles de programmation ? L'ajout d'une capacité de réveil est-il aussi efficace qu'une meilleure organisation des files et des salles ?

Le projet ne présume pas que ces difficultés existent aux HUG au niveau calculé. Il montre une démarche transposable de diagnostic et d'aide à la décision, à valider avec les équipes.

## 2. Lecture des sources institutionnelles et emploi dans le modèle

| Document public | Élément retenu / section | Utilisation concrète et limites |
|---|---|---|
| [Rapport de gestion HUG 2025](https://panorama.hug.ch/sites/default/files/2026-03/hug-rapport-gestion-2025.pdf) | Focus chirurgical, pp. 11–12 : 31 291 opérations, 33 % ambulatoire, 38 % orthopédie + viscérale, 29 salles centrales adultes | Cible V1 de 31 291 demandes fictives (et non résultat de production), 10 326 ambulatoires après arrondi, mix cohérent avec les deux spécialités majoritaires. |
| [Rapport de gestion HUG 2024](https://panorama.hug.ch/sites/default/files/2025-03/hug-rapport-gestion-2024.pdf) | Graphique de répartition par spécialité, focus chirurgical ; lissage et optimisation des flux | Parts 2024 appliquées à la cible 2025 : orthopédie 24 %, viscérale 14 %, ophtalmologie 11 %, gynécologie 9 %, ORL 8 %, urologie 6 %, neurochirurgie 4 %, obstétrique 4 %, autres 20 %. Les subdivisions de « autres » sont hypothétiques. |
| [Dossier AC10 du 5 février 2025](https://www.hug.ch/sites/interhug/files/presse/2025.02.05_dossier_de_presse_ac10.pdf) | Sections III–IV, pp. 8–9 : 29 salles adultes, configuration annoncée avec 6 maternité et 6 pédiatrie ; blocs conventionnels, robotiques, hybrides ; SSPI/SINPI | Configuration stylisée de 41 salles, trois zones, compatibilité technique. Le document distingue le périmètre annoncé à l'ouverture du CCAG en 2026 et ses 10 salles ambulatoires ; ni les 7 salles interventionnelles ni les 10 salles du CCAG ne sont ajoutées au modèle actuel. Les capacités et volumes ne décrivent donc pas une même année observée. |
| [Ouverture du CCAG, HUG](https://www.hug.ch/medias/communique-presse/centre-chirurgie-ambulatoire-geneve-accueille-son-premier-patient) · [Construction du centre](https://www.hug.ch/construire-hopital-demain/construction-du-centre-chirurgie-ambulatoire-geneve) | Ouverture en juin 2026, objectif d'accueil d'environ 10 000 patients la première année | Contexte stratégique ; futur scénario de transfert, pas un volume ajouté aux 31 291 demandes ni un résultat simulé. |

**Lecture critique :** les 60 % d'admissions aiguës par les urgences cités par le rapport 2025 ne sont pas un taux d'urgences chirurgicales. Les 5 216 urgences du générateur constituent une hypothèse (environ 16,7 %). Les 41 salles, les 11 117 vacations, les 36 places de SSPI (24/6/6), les plages mixtes 08h–17h, les quatre salles dédiées 24/24, le mix d'équipements et la répartition des urgences sont des paramètres fictifs ou stylisés. Aucune valeur n'est présentée comme une mesure de performance des HUG actuels.

## 3. Benchmark scientifique : pourquoi et comment

| Référence | Ce qui est effectivement utilisé | Ce qui ne peut pas être affirmé |
|---|---|---|
| Korzhenevich & Zander, 2024, [article HCMS 27:328–351](https://link.springer.com/article/10.1007/s10729-024-09672-9) ; [classeur Zenodo, 2022](https://doi.org/10.5281/zenodo.7147921), CC BY 4.0 | 207 635 observations retenues, 139 hôpitaux, 1 685 groupes OPS, 8 425 distributions principales (cinq phases). Pondération par effectif et sélection par niveau de soin et ambulatoire/hospitalisé. | Pas de correspondance individuelle CHOP–OPS ; pas de transfert direct des pratiques allemandes à Genève. |
| Costa Jr., 2017, [article intégral](https://pmc.ncbi.nlm.nih.gov/articles/PMC5609617/), [DOI](https://doi.org/10.1590/S1679-45082017GS3902), tables 1–2 | 8 337 opérations observées en 2011–2012 ; moyenne et écart-type de durée opératoire pour six spécialités supplémentaires. P80 confronté à la loi reconstruite. | Pas de données individuelles, pas de cas-mix HUG ni de validation de la queue de distribution. |
| Wickboldt et al., 2015, [publication HUG/UNIGE](https://archive-ouverte.unige.ch/unige:158520), [PDF, tableau 2a](https://access.archive-ouverte.unige.ch/access/metadata/4abb8f18-2ec1-4e4e-824a-8a11d0f419e4/download), DOI 10.4414/smw.2015.14205 | Durée SSPI classique des adultes hospitalisés (Q1 95, médiane 135, Q3 194 min), cohorte historique 2008–2011. Approximation lognormale tronquée à 360 min. | Pas de capacité actuelle SSPI ni de cible clinique de sortie ; exclusion des ambulatoires et autres zones de cette calibration. |
| Roberts et al., [étude time-motion cataracte NHS](https://ris.utwente.nl/ws/files/56267864/Time_Motion_2_.pdf) | Durée courte de chirurgie de cataracte non combinée sous anesthésie locale, scénario H1 exploratoire appliqué à 2 146 ambulatoires ophtalmologiques fictifs. | La part de cataractes réelles aux HUG n'est pas connue ; scénario extrême, pas une recommandation. |

### V1 — construire une population de demandes
Le générateur emploie la graine 20251224, attribue les spécialités, modes de séjour, jours cibles, urgences et besoins en équipements, et construit le calendrier des salles. Les données sont reliées par identifiants ; des contrôles de volumes et de cohérence structurelle sont exécutés. Voir `data_pipeline/generate_v1.py`, les dictionnaires et `controle.json`.

### V2 — calibrer à partir des distributions publiées
Normaliser la casse des groupes OPS, rapprocher les cinq phases, vérifier les paramètres et moments des lois lognormale, gamma et Weibull. ORL → famille correspondante ; orthopédie → Trauma, viscérale → General, gynécologie et obstétrique → Gyn & Obstetrics (proxies). Sélectionner le niveau universitaire quand disponible, puis les niveaux de repli documentés. Tirer un profil avec une probabilité proportionnelle à son effectif ; utiliser le même profil pour les phases, conditionnellement indépendantes faute de covariance connue. On garde l'espérance en durée prévue, distincte du tirage réalisé. Le nettoyage externe est un proxy composite ; l'intervalle fermeture-incision n'est pas ajouté une deuxième fois.

Le contrôle informatique retrouve les moments publiés avec une erreur relative maximale de l'ordre de 10⁻¹⁴ ; cela valide le calcul des moments, pas le transport des lois vers Genève. 18 462 cas couverts, 2 503 par correspondance de famille et 15 959 par proxy. Voir `calibrate.py`, `controle_v2.json`, `benchmark_profils.csv`.

### V3 — compléter le benchmark par des statistiques agrégées
À partir d'une moyenne m et d'un écart-type s, la lognormale est reconstruite par :
- sigma² = ln(1 + (s/m)²)
- mu = ln(m) − sigma²/2.

La loi garantit des durées positives et une asymétrie à droite ; elle reproduit les moments choisis mais ne constitue pas un ajustement sur données individuelles. Le P80 publié est un contrôle externe de distribution. Les 9 700 nouvelles durées concernent cardiothoracique, neurochirurgie, ophtalmologie, plastie, urologie et vasculaire. Le fort écart ophtalmologique V1/V3 (34,4 vs 110,9 min en moyenne) motive une analyse de sensibilité distincte plutôt qu'une affirmation clinique.

Bilan : 28 162 / 31 291 = 90,0 % de cas avec référence externe de durée de chirurgie, dont 2 503 correspondances de famille, 15 959 proxies détaillés, 9 700 proxies agrégés ; 3 129 hypothèses V1 (autres, maxillofacial, pédiatrie). Ce taux ne couvre pas toutes les phases ni la capacité. Voir `calibrate_v3.py`, `controle_v3.json`, `benchmark_profils_agreges.csv`, `comparaison_durees_v3.csv`.

## 4. Workflow de bout en bout
1. **Cadrer** la question, le périmètre et les KPI ; lire les rapports HUG et le dossier AC10.
2. **Structurer** les demandes, ressources, vacations et capacités SSPI en tables et clés ; intégrer les références publiques et conserver les sources des paramètres.
3. **Calibrer** les lois de durée en trois versions, comparer les distributions par spécialité et identifier les inconnues.
4. **Simuler** une politique de référence pour identifier les contraintes de flux dans un système dynamique.
5. **Comparer** les variantes de file, compatibilité des salles et capacité ; isoler les hypothèses sensibles.
6. **Optimiser** la sélection et la programmation des électifs avec CP-SAT ; exécuter le programme avec SimPy, sans connaître à l'avance les durées aléatoires réalisées.
7. **Évaluer** sur dix réplications appariées par scénario, analyser les compromis et la sensibilité ; conserver les résultats et les traces.
8. **Restituer** par Streamlit et SQL : lecture exécutive, comparaison, provenance, exploration détaillée et exports.

**Lien technique :** rapports / articles → Python + CSV + SQL → génération V1/V2/V3 → SimPy et politiques → OR-Tools CP-SAT → SimPy stochastique → résultats / IC95 → Streamlit. Le retour des résultats vers les hypothèses est une boucle d'amélioration continue. Aucun branchement à un DPI ou à TimeWise n'est réalisé ni supposé.

## 5. Pourquoi la simulation à événements discrets (SimPy) ?
Les moyennes de durée et le taux global d'occupation ne représentent ni les délais d'attente ni la concurrence pour les ressources. La simulation fait avancer le temps aux événements : demande disponible, prise de salle, préparation/anesthésie, chirurgie, réveil en salle, transfert, nettoyage, sortie de SSPI. Les ressources et les files évoluent selon leurs calendriers.

Si la SSPI est complète, la salle reste immobilisée tant que le patient ne peut pas être transféré ; le nettoyage attend la sortie. Les patients urgents sont prioritaires mais n'interrompent pas les actes commencés. En S0, les électifs sont FIFO avec contrôle du temps de vacation restant ; les salles dédiées refusent les électifs. Le transfert direct en soins intensifs est modélisé sans contrainte de disponibilité aval. Le démarrage de l'horizon est vide, pas un état stationnaire.

Les durées sont rééchantillonnées par cas et phase à chaque réplication, tandis que demandes et calendriers restent fixes. La politique de décision exploite le prévu, pas les tirages futurs. Voir `engine/simulate.py` et [contrat de simulation](simulation.md).

## 6. Pourquoi plusieurs politiques avant l'optimisation ?
- **S0** : référence stricte FIFO, compatibilité stricte ; permet d'observer les files.
- **S1** : cherche un cas compatible qui tient dans la vacation parmi les 12 premiers, limite à trois dépassements par dossier ; teste le remplissage des créneaux.
- **S2** : polyvalence hypothétique de salles adultes mixtes spécialisées vers standard, jamais l'inverse ; teste une fragmentation de capacité.
- **S3** : combine S1 et S2, sans ajouter de ressources.
- **H1** : scénario extrême de durée courte en ophtalmologie ambulatoire, teste le cas-mix.
- **H2** / **S3_SSPI_plus2** : deux places SSPI supplémentaires dans chacune des trois zones (= six au total), teste le goulot aval, sans en chiffrer le coût.

Le diagnostic charge/capacité et la comparaison par zone/équipement sont indispensables : un taux d'occupation global faible peut coexister avec une file importante et des contraintes locales. Voir `engine/compare.py` et [politiques](politiques.md).

## 7. Pourquoi OR-Tools CP-SAT et comment fonctionne l'optimisation ?
On ne cherche pas un planning annuel figé à partir de durées moyennes. Chaque matin sur un horizon glissant, le solveur sélectionne des candidats électifs parmi les files disponibles (par zone et équipement), décide du pool et d'un début en pas de 15 minutes. Les durées prévues sont arrondies en slots ; les actes urgents restent gérés dynamiquement à l'exécution.

Variables : choix binaire de chaque cas/pool, activation, heure de début entière, intervalles optionnels en salle et SSPI. Contraintes : affectation unique, compatibilité, capacités cumulatives par pool et SSPI, plages de vacation et réserve de fin de journée, exception encadrée de cas longs. Le plan est vérifié indépendamment et comparé à une solution gloutonne ; en absence de meilleure solution admissible, celle-ci est conservée. Le solveur est limité à 0,5 s par défaut par sous-problème, donc pas de garantie globale d'optimalité.

**OPT V1 :** maximiser un score illustratif de sélection tenant compte de l'ancienneté (poids 100 + 2 × min(âge en jours, 180)), et favoriser les débuts précoces. Réserve de deux slots (30 min). **R1 & R2 :** ajout de marges de durée, pénalités d'exposition tardive et de pic SSPI prévu. Les marges protègent la construction du plan, pas la réalisation des durées. Les poids sont des préférences exploratoires, pas des coûts en CHF.

| Politique | Marge durée | Réserve | Pénalité retard / pic SSPI |
|---|---:|---:|---:|
| OPT V1 | 0 % | 30 min | aucune |
| R1 équilibre | 10 % | 45 min | 2 000 / 2 500 |
| R2 prudence | 15 % | 60 min | 5 000 / 5 000 |

R1/R2 réordonnent au plus trois fois un dossier dépassé (parmi les 12 premières réservations admissibles). Au quotidien, les urgences et la SSPI effective peuvent modifier ce plan. L'objectif optimisé est un score, non une promesse de débit. L'évaluation indépendante est faite par simulation. Voir `engine/optimize.py`, `engine/robust.py`.

## 8. Indicateurs et protocole expérimental
| KPI | Définition / précaution |
|---|---|
| Parcours terminés | Patients dont le parcours modélisé est fini avant l'horizon, rotation potentiellement en cours. |
| Demandes non commencées | File à l'horizon ; ni annulations ni patients perdus. |
| Attente P90 élective/urgente | 90e percentile du délai disponibilité–début, pour les cas commencés ; biais de sélection possible. |
| P90 de borne inférieure élective | Inclut les non commencés avec attente tronquée à l'horizon ; pas le vrai P90 des délais complets. |
| Occupation des vacations | Minutes d'occupation dans les fenêtres / minutes de vacation théorique ; inclut rotation et blocage SSPI. |
| Heures hors vacations | Minutes de salle occupée hors fenêtre / 60 ; pas heures supplémentaires du personnel. |
| Blocage SSPI | Minutes cumulées où le transfert est impossible, incluant l'attente encore active à l'horizon. |
| Reports électifs | Électifs effectivement commencés après leur jour cible, comptés une seule fois ; les dossiers encore en file sont exclus. Pas un nombre cumulé de jours de report. |

Trois campagnes historiques WSL (les scénarios S3 mensuels partagent les mêmes graines et résultats) : 365 jours, six scénarios ; 30 jours, trois scénarios d'optimisation V1 ; 30 jours, cinq scénarios multicritères. Chacune comporte 10 réplications, graines 20270101–20270110. Comparaison des différences à graine commune : moyenne et IC95 Student (d̄ ± t(0,975,n−1) × s(d)/√n). L'appariement réduit le bruit entre politiques ; les IC décrivent uniquement l'incertitude Monte-Carlo conditionnelle. Il faut d'autres réplications pour les événements rares et tester l'incertitude des hypothèses. Les horizons ne sont pas directement comparables.

Les 140 lignes historiques de résultats agrégés sont issues des journaux WSL transmis par l'auteur, sans reconstruction de métriques absentes. Le détail des événements accessible dans le dashboard vient d'une réplication locale séparée de 30 jours : il ne représente pas les traces WSL. Les résultats d'optimisation peuvent varier légèrement avec le temps de calcul machine.

## 9. Lecture des résultats et décision multicritère
Le passage de S0 à S3 en annuel montre l'intérêt de tester les règles de programmation et la mutualisation plutôt que de conclure à un manque de salles à partir du backlog seul.
Sur 30 jours dans la campagne multicritère, OPT V1 vs S3 apporte en moyenne 107,4 parcours supplémentaires (IC95 apparié ≈ [80,8 ; 134,0]) et 47,4 h de salle hors vacances. R1 réduit ces heures d'environ 40,5 % par rapport à OPT V1 mais termine 217,5 parcours en moins. S3 avec six places SSPI supplémentaires réduit le blocage de l'ordre de 78 % sans modifier le débit moyen dans ce scénario. 
L'analyse ne recommande pas automatiquement le débit maximal ou la marge la plus forte. Identifier la frontière de Pareto (durées, activité, backlog), défendre les compromis et soumettre les poids aux parties prenantes. Les contraintes de personnel, la sécurité, les coûts et les conséquences de reports doivent être évalués avec les équipes avant tout arbitrage opérationnel.

## 10. Vérification, validation et transfert vers un contexte réel
- Vérification du générateur : volumes, identifiants, ressources, moments des lois, provenance.
- Vérification du moteur : priorités, compatibilité, blocage SSPI, censure, respect des contraintes du plan et du réordonnancement. 17 tests du moteur historique, complétés par les tests de version finale.
- Vérification de l'interface : tests analytiques/UI, navigation, appariements et filtres ; voir validation_finale.md. Ce n'est pas une validation clinique.
- Validation externe souhaitée auprès d'un établissement : définitions d'événements et qualité de collecte, cartographie de processus avec anesthésie/chirurgie/SSPI/logistique, comparaison des distributions et flux par code ou groupe et type de séjour, taux de dépassements et régimes de charge ; calibration puis validation sur une période distincte ; ateliers d'arbitrage.
- Prolongements : équipes et compétences, lits aval, matériel mobile, urgences par niveau de priorité, calendrier réel, dépendances entre phases, variabilité des demandes, équité des reports, coût et conditions de travail. Process mining et Lean pourraient compléter le diagnostic avec des traces autorisées ; ils ne sont pas implémentés ici.
- Aucune recommandation clinique, aucun objectif de rendement ni retour sur investissement réel n'est déduit.

**Confidentialité et reproductibilité :** les sources publiques sont référencées par URL et le classeur sous licence CC BY 4.0 est inclus avec son attribution. Les données d'intervention sont entièrement fictives. Les documents internes ne figurent pas dans l'archive. Les commandes de génération, de simulation et de tests sont dans le README principal. Les photos de l'interface sont générées et ne représentent pas des sites HUG ; l'identité visuelle indépendante s'inspire uniquement des tonalités institutionnelles publiées.

## 11. Version finale : corrections et expériences supplémentaires

Voir [validation finale](validation_finale.md) : contrôles de contrat de données, diagnostic urgent ventilé/censuré, scénario d’astreinte spécialisée, capacité résiduelle conservatrice, glouton indépendant, sensibilité du mix, de la demande, des durées non couvertes et de la capacité SSPI. Les résultats WSL historiques sont séparés des campagnes locales finales. Les moyennes de P90 ne constituent pas une validation clinique.

## 12. Références de qualité méthodologique
- [Monks et al. — STRESS-DES](https://doi.org/10.1080/17477778.2018.1442155) : logique, données, expérimentation, implémentation et disponibilité documentées ; checklist de transparence, pas certification.
- [Sargent — vérification et validation des modèles](https://doi.org/10.1057/jos.2012.20) : distinguer validité conceptuelle et des données, vérification du code, validation opérationnelle à réaliser avec les équipes.
