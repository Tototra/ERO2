# Organisation du cours, calendrier, annonces et ressources Moodle

> Récupéré sur Moodle le 4 décembre 2026. Enseignant : **Nasko Karamanov**.
> Cours : « SAE Recherche Opérationnelle 2 », code 2627_I_INF_FISE_S09_ERO2_CN4, ING / FISE (promo 2027, S9).

## Calendrier connu

| Date | Événement |
|---|---|
| ~mi-oct. 2026 | CM1 (langage commun sur les files d'attente) — kickoff annoncé le 18/10 |
| sem. du 19/10 | TD1 : propriétés de la loi exponentielle |
| sem. du 26/10 | TD2 : files M/M/k, métriques pour valider le modèle de simulation |
| 30/10 → 06/11 | Évaluation formative 1 (notion de file d'attente, processus de naissance et de mort) |
| 02/11/2026 | CM2 « Simulation, benchmarking et démarche statistique » |
| ~sem. du 09/11 | TP simulation (corrigé publié le 14/11) |
| 10/11 (puis prolongé au 18/11) | Date limite de constitution des groupes (groupes de 5–6 visés ; 4–6 dans l'énoncé) |
| sem. du 16/11 | Dernier TD (files générales / CTMC, vidéo tuile 3) |
| 23/11 → **04/12/2026 16:42** | Évaluation formative 2 (générateur infinitésimal, mesures stationnaires) |
| **21/11 → 18/12/2026** | Période des 2 séances de **coaching** (30 min chacune) |
| ~10/01/2027 (à confirmer) | Rendu des travaux + communication des jurys |
| janvier 2027 (à confirmer) | Soutenances (30 min : ≤ 15 min de présentation + Q/R), avant le début des stages de fin d'études |

⚠ Les dates de rendu/soutenance affichées sur Moodle (10/01/2025, 06–31/01/2026) sont celles de l'an dernier : **à faire confirmer par l'enseignant**.

## Annonces de l'enseignant (texte intégral résumé fidèlement)

- **18/10 — Kickoff ERO2** : première séance = langage commun sur les files d'attente ; TD pour se familiariser avec le modèle mathématique ; vidéo tuile 2 à regarder.
- **25/10 — Vidéo et TD** : TD sur les propriétés de l'exponentielle fait ; la semaine suivante focus **M/M/k**, « analyse approfondie des métriques qui vous seront nécessaires pour **valider votre modèle de simulation** » ; vidéo tuile 2 (processus de naissance et de mort).
- **29/10 — Choix de groupe SAE, point sur l'évaluation** : groupes de **5 à 6** étudiants ; date limite 10/11 ; sujet et grille déjà accessibles ; **barème par critère joint** (voir `GRILLE.md` : 7/7/6) ; CM2 répondra à « C'est quoi une bonne simulation et quelle est la démarche nécessaire pour mener une analyse qualitative ? » ; TP = premières simulations et analyses.
- **30/10 — Évaluation formative 1** dispo jusqu'au 06/11.
- **14/11 — Point sur la SAE** : groupes finalisés ; « le sujet devient beaucoup plus concret après le TP » ; **« bien étudier la grille critériée d'évaluation qui vous donne les attendus »** ; coaching du 21/11 au 18/12 ; 1ʳᵉ séance réservée sur Moodle, la 2ᵉ fixée avec le coach ; dernier TD sur les files générales ; correction du TP dispo.
- **17/11 — Choix de groupes** : rejoindre un groupe de moins de 5, sinon en créer un.
- **23/11 — Évaluation formative 2** (CTMC, tuile 3).
- **27/11 (+30/11) — Coaching** : réservation dans la tuile « Évaluation en situation » ; privilégier son enseignant de TD ; **« il est nécessaire d'avoir bien avancé dans le projet et de s'être confronté aux difficultés. Les séances de coaching sont des séances d'accompagnement, de questionnement, de confrontation avec la grille d'évaluation, et pas des séances où le coach vous dit ce qu'il faut faire. Vous pouvez également vous autopositionner sur la grille d'évaluation avant ou pendant les séances. »** Créer un événement Outlook en invitant son coach, préciser présentiel/distanciel.

Le forum Q/R « Café de l'École » ne contient aucune discussion (au 04/12/2026).

## Structure du cours (tuiles Moodle)

1. **Les mots pour parler de files d'attente** — [CM] notation de Kendall ; [TD] Medley de lois exponentielles (lois sans mémoire, processus de Poisson). Vidéos IMT : Modeling the problem, Service durations, Servers and waiting buffer, A simple example of a queue, Service disciplines of queues, Kendall's notation.
2. **Analyser le comportement d'une file d'attente** — [Vidéo 1] Les mathématiques des files d'attente (métriques, files markoviennes) ; [TD] Files d'attente markoviennes (PASTA). Vidéos IMT : Introducing the M/M/1 queue, Steady state probabilities, Steady state analysis, Performance measures.
3. **Files d'attente dans tous leurs états** — [Vidéo 2] Files d'attente en général (CTMC, sauts de population > 1) + slides ; TD4.
4. **Simuler des files d'attente – démarche naïve** — TP M/M/1, M/M/1/K, D/D/1/K + corrigé (voir `tp/TP_ET_CORRIGE.md`).
5. **Simuler et analyser – une démarche d'ingénieur** — CM « Simulation, analyse et préconisation » + TD3 (voir `cours/COURS_SIMULATION_STATS.md`).
6. **Évaluations formatives** (quiz).
7. **Évaluation en situation** — énoncé, grille, choix de groupes, réservation coaching, soutenances.
8. Évaluation des enseignements.

## Fichiers Moodle (connexion EPITA requise) — à télécharger dans `docs/pdf/` pour que Claude Code puisse les lire

| Fichier | Lien |
|---|---|
| Grille critériée (PDF) | https://moodle.epita.fr/mod/resource/view.php?id=107937 |
| CM1 « Les mots pour parler de files d'attente » (1-AMPHI_DEFNQS.pdf) | https://moodle.epita.fr/mod/resource/view.php?id=107905 |
| TD1 « Medley de lois exponentielles » (2-TDP_POISSON.pdf) | https://moodle.epita.fr/mod/resource/view.php?id=107906 |
| Vidéo 1 « Les mathématiques des files d'attente » (Video1_ERO2_2627.pdf) | https://moodle.epita.fr/mod/resource/view.php?id=107916 |
| TD2 « Files d'attente markoviennes » (ERO2-TD2_MM1k.pdf) | https://moodle.epita.fr/mod/resource/view.php?id=107917 |
| Vidéo 2 « Files d'attente en général » (ERO2_video2.pdf) | https://moodle.epita.fr/mod/resource/view.php?id=107928 |
| Vidéo 2 slides (ERO2_Video2.pdf) | https://moodle.epita.fr/mod/resource/view.php?id=107930 |
| TD4 (ERO2_TD_4_ennonce.pdf) | https://moodle.epita.fr/mod/resource/view.php?id=116505 |
| TP notebook | https://moodle.epita.fr/mod/resource/view.php?id=107925 |
| TP corrigé notebook | https://moodle.epita.fr/mod/resource/view.php?id=107926 |
| CM « Simulation, benchmarking et démarche statistique » (9-AMPH.pdf) | https://moodle.epita.fr/mod/resource/view.php?id=112893 |
| TD3 (ERO2_TD3.pdf) | https://moodle.epita.fr/mod/resource/view.php?id=116084 |
| Réservation coaching | https://moodle.epita.fr/mod/scheduler/view.php?id=107942 |

Cours liés mobilisables : Probabilités et statistiques 1 (course id=1136), Probabilités et statistiques 2 (id=2998), ERO1.
