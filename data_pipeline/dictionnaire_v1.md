# Dictionnaire v1
Tous les identifiants, dates détaillées, horaires et durées sont fictifs. Durées exprimées en minutes. Convention temporelle : heure locale Europe/Zurich sans décalage explicite ; calendrier simplifié.
| Table | Champ | Définition |
|---|---|---|
| interventions | intervention_id | Identifiant synthétique unique |
| interventions | date_cible | Jour souhaité de programmation (urgence : jour de demande) |
| interventions | demande_disponible | Instant à partir duquel la demande est disponible pour le modèle ; électif : 08h du jour cible |
| interventions | specialite, zone | Famille chirurgicale et plateau de prise en charge supposé |
| interventions | urgence | 1 si demande urgente, 0 sinon |
| interventions | mode_sejour | ambulatoire/hospitalisation; hypothèse d'éligibilité, non décision clinique |
| interventions | type_salle_requis | standard, robot, hybride |
| interventions | duree_chirurgie_prevue_min | Durée de procédure estimée, entrée optimiseur |
| interventions | duree_chirurgie_tiree_min | Durée stochastique de procédure pour un tirage de simulation, non observée |
| interventions | duree_preparation_anesthesie_min | Durée stochastique en salle avant procédure |
| interventions | duree_reveil_salle_min | Durée stochastique en salle après procédure |
| interventions | duree_rotation_min | Temps technique de remise en état de salle après départ |
| interventions | destination_postop | SSPI ou soins intensifs directs |
| interventions | duree_sspi_tiree_min | Durée de SSPI tirée ; 0 pour soins intensifs directs |
| interventions | destination_apres_sspi | Domicile/hospitalisation, ou soins intensifs en cas de circuit direct |
| salles | salle_id | Identifiant unique de salle fictive |
| salles | zone, type_salle | Plateau et équipement |
| salles | usage | urgence_dediee ou mixte |
| vacations | vacation_id, salle_id | Identifiant de fenêtre et référence salle |
| vacations | date, ouverture, fermeture | Fenêtre de disponibilité théorique (fin exclue) |
| vacations | minutes_disponibles | Longueur de la fenêtre en minutes |
| vacations | usage | Usage prévu de la salle |
| capacites_sspi | zone, places_sspi, ouverture | Capacité et horaires théoriques par plateau |
| parametres_specialites | part_reference_pct, source_part | Part d'activité et provenance |
| parametres_specialites | zone, volume_cible | Zone et volume alloué |
| parametres_specialites | mediane_chirurgie_min, sigma_log_chirurgie | Paramètres lognormaux supposés |
| parametres_specialites | prob_urgence, poids_ambulatoire | Hypothèses de génération, poids ambulatoire relatif (pas une probabilité) |
| parametres_specialites | mediane_sspi_min, prob_soins_intensifs | Paramètres postopératoires supposés |
| tables concernées | origine | SYNTHETIQUE |
