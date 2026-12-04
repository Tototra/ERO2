# CLAUDE.md — Projet SAÉ ERO2 « Moulinette » (EPITA, ING3 SCIA)

Tu es l'ingénieur·e principal·e d'un groupe d'étudiants EPITA (ING3, majeure SCIA) sur la SAÉ du cours
**ERO2 – Éléments de Recherche Opérationnelle 2** (enseignant : Nasko Karamanov). Tu écris le code de
simulation, lances les campagnes de benchmark, produis les figures, les tableaux statistiques, le
rapport et le support de soutenance. La langue du projet (rapport, commentaires de haut niveau,
soutenance) est le **français** ; noms de variables et code en anglais.

## 0. Lis d'abord (dans cet ordre)
1. `docs/SUJET.md` — énoncé complet et fidèle (cas Waterfall et Channels and dams, livrables).
2. `docs/GRILLE.md` — grille critériée + **barème /20** (7 + 7 + 6) + checklist opérationnelle. **Tout le projet est optimisé pour le niveau « Dépasse les attentes » de chaque critère.**
3. `docs/cours/COURS_SIMULATION_STATS.md` — ce que le prof attend de l'analyse (CRN, Monte-Carlo, IC Student, Welch, apparié, Cohen, Pareto, Gini/Jain). **Les rapports des années passées ont été jugés faibles précisément là-dessus.**
4. `docs/cours/THEORIE_FILES_ATTENTE.md` — formules de référence pour la validation (M/M/1, M/M/c Erlang C, M/M/c/K, Erlang B, Burke/Jackson, P-K, priorités).
5. `docs/tp/TP_ET_CORRIGE.md` — TP et corrigé officiels (vocabulaire `tops`, `t_arval_queue`, `blocked_proportion`… à réutiliser).
6. `docs/ENQUETE_TERRAIN.md` — enquête obligatoire (critère 3).
7. `docs/ORGANISATION_ET_RESSOURCES.md` — calendrier, annonces, coaching, liens Moodle.
8. `PLAN.md` — feuille de route par phases ; coche les cases au fur et à mesure.
Si des PDF du cours sont présents dans `docs/pdf/`, lis-les aussi (ils sont la source primaire).

## 1. Règles d'or (non négociables)
1. **Jamais de conclusion sur une seule simulation.** Toute métrique rapportée = moyenne sur B réplications (B ≥ 30, viser 100–200 si le coût le permet) **avec IC 95 % Student**. Toute comparaison de scénarios = IC de la différence (apparié CRN de préférence, Welch sinon) + **d de Cohen**.
2. **Common Random Numbers** : un `np.random.Generator` indépendant par flux aléatoire (arrivées par population, service exécution, service front, back-up, etc.), dérivés de `np.random.SeedSequence(seed).spawn(n)`, pour que deux scénarios comparés voient les mêmes arrivées/services.
3. **Validation théorique systématique** : avant toute analyse d'un modèle, le simulateur doit retrouver la théorie (M/M/1, M/M/K, M/M/1/K, M/M/K/K+k, tandem de Jackson) sur une grille de paramètres → test automatisé (`pytest`) + tableau simu vs théorie avec IC dans le rapport. Si l'IC ne contient pas la valeur théorique, c'est un bug ou un problème de warm-up : enquêter avant de continuer.
4. **Hypothèses explicites** : chaque choix de modélisation non imposé par le sujet est consigné dans `rapport/hypotheses.md` (id H1, H2…, justification, source : enquête / ordre de grandeur / choix arbitraire, et test de sensibilité associé).
5. **Traçabilité (benchmark versionné)** : chaque campagne écrit `results/<campagne>/<timestamp>_<githash>/` contenant `config.yaml` (paramètres + seeds), `raw.parquet` (une ligne par réplication × scénario, toutes les métriques), `summary.csv` (moyennes, IC, quantiles) et les figures. Le code est sous git ; commit avant chaque campagne. Rien n'est écrasé.
6. **Données d'enquête réelles uniquement.** Ne jamais fabriquer de réponses. Tant qu'elles manquent : paramètres marqués `HYPOTHESE` + sensibilité. Demande à l'utilisateur de déposer les réponses dans `data/enquete/`.
7. **Stabilité d'abord** : avant de lancer une campagne, calcule ρ de chaque station. Les régimes instables (ρ ≥ 1) sont étudiés à part (croissance linéaire de N(t), moyennes dépendantes de l'horizon) et étiquetés « hors périmètre de validité ».
8. **Distribution, pas seulement moyenne** : rapporter p50/p90/p95/p99 du temps de séjour et sa variance (le cas 1.3 demande explicitement la variance empirique).
9. Le code doit être **rapide** (milliers de réplications) : pas de boucles `DataFrame.loc` comme dans le corrigé du TP. Simulateur à événements discrets avec `heapq` ou récurrences numpy ; `numba` optionnel ; parallélisation des réplications avec `concurrent.futures` / `joblib`.
10. Chaque résultat chiffré qui apparaît dans le rapport doit être reproductible par une commande (`make` / script) documentée.

## 2. Modélisation de référence (à affiner et justifier, ce sont des points de départ)

Unités : temps en **minutes** (à justifier). Un « agent » = un push tag sur un tag réservé.

### Cas 1 — Waterfall (tandem)
- Arrivées : Poisson(λ) (justification : superposition de nombreux étudiants indépendants — théorème de Palm–Khintchine ; limite : rush deadline non stationnaire → étudié en scénario séparé avec λ(t) par morceaux).
- Station 1 « exécution » : K serveurs, service Exp(μ_s), file FIFO de taille k_s (∞ en Q1).
- Station 2 « envoi front » : 1 serveur, service Exp(μ_f), file FIFO de taille k_f (∞ en Q1).
- **Q1 (files infinies)** : M/M/K → M/M/1, réseau de Jackson. Théorie : stable ssi λ < K μ_s et λ < μ_f ; E[T] = E[T_1] + E[T_2] ; Var(T) = Var(T_1) + Var(T_2). Explorer : λ, K, μ_s, μ_f ; carte de stabilité ; goulot d'étranglement (station 2 unique serveur !) ; N(t) dans les zones stables/instables ; transitoire.
- **Q2 (files finies k_s, k_f)** : tag refusé si station 1 pleine → *message d'erreur* (taux de refus P_err) ; résultat refusé si station 2 pleine → *page blanche* (P_blank) ; le serveur d'exécution est libéré dans les deux cas (hypothèse à expliciter ; alternative = blocage du serveur « blocking after service », à discuter). Théorie : station 1 = M/M/K/(K+k_s) exacte ; station 2 ≈ M/M/1/(1+k_f) de taux λ(1−P_err) (approximation, la sortie de la station 1 n'est plus poissonnienne) → comparer. Heatmaps P_err, P_blank en fonction de (k_s, k_f), (K, λ). Ressources gaspillées = temps de calcul des moulinettes perdues en page blanche.
- **Q3 (back-up)** : avant l'envoi vers la station 2, le résultat est sauvegardé ; si la station 2 est pleine, le résultat n'est pas perdu → stratégie à modéliser et expliciter, ex. (a) re-tentative différée (orbite de retry avec délai Exp(θ)), (b) file de débordement / stockage persistant réinjecté quand une place se libère. Back-up **systématique** (tous les résultats, coût de stockage/IO sur le chemin critique : temps de back-up Exp(μ_b) ajouté à chaque job ou capacité de stockage finie) vs **aléatoire** (chaque résultat sauvegardé avec probabilité p : moins de coût/latence, pages blanches résiduelles ≈ (1−p)·P_blank). Questions : effet sur P_blank (→ 0 si systématique et stockage suffisant), problèmes (latence ajoutée, saturation du stockage, résultats tardifs/obsolètes après un nouveau push, retries qui re-saturent la station 2, doublons, ordre FIFO perdu, coût), avantages de l'aléatoire (charge IO réduite, compromis paramétrable p, évite l'effet d'avalanche de retries), courbe P_blank vs p vs latence vs coût (front de Pareto). **Calculer temps de séjour moyen + variance empirique** (avec IC, et IC sur la variance via bootstrap ou χ²), comparer à Var théorique du tandem sans back-up.

### Cas 2 — Channels and dams (deux populations, Atelier C)
- ING : λ_I élevé, service court (1/μ_I petit) ; PREPA : λ_P faible, service long (1/μ_P grand) — les rapports λ_I/λ_P et μ_I/μ_P sont des **hypothèses** à justifier (enquête) et à faire varier (sensibilité).
- **Q1** : simuler sur le système Waterfall (même K, k_s, k_f) avec FIFO commun → temps de séjour par population, IC, distribution ; montrer l'effet de la variabilité du service (mélange → P-K) ; équité (Jain / Gini entre populations).
- **Q2** : blocage périodique pour ING : fermé t_b, ouvert t_b/2, cycle de 1,5·t_b. **Hypothèse clé à expliciter** : pendant la fermeture, les tags ING sont-ils refusés (perte) ou retenus/différés (accumulation puis rafale à l'ouverture) ? Étudier les deux. Comparer au modèle sans blocage (IC appariés CRN + Cohen) sur temps de séjour ING, PREPA, global, refus, équité ; balayer t_b.
- **Proposition** : concevoir un meilleur système minimisant le temps de séjour moyen des deux populations, et le comparer à tous les autres par une analyse multicritère (temps moyen pondéré, p90 par population, refus, équité, coût = nb de serveurs) : candidats → serveurs dédiés par population (partition K = K_I + K_P optimisée), file prioritaire / SJF (jobs courts d'abord — théoriquement optimal pour le temps moyen, cf. règle cμ), priorité avec vieillissement (anti-famine PREPA), fair queuing / round-robin entre populations, quotas token-bucket par étudiant, autoscaling de K selon la longueur de file. Frontière de Pareto + score pondéré + sensibilité aux poids. Recommandation finale chiffrée.

### Métriques (à définir par acteur, prioriser, et justifier dans `rapport/metriques.md`)
Étudiant : E[T], p90/p99(T), P(erreur tag), P(page blanche), délai avant premier retour. Équipe infra : utilisation des serveurs par station, longueur de file moyenne/max, coût (K, stockage back-up), travail gaspillé. Pédagogie : équité ING/PREPA (Jain, Gini), retours obtenus avant deadline. Système : stabilité (ρ), débit effectif.

## 3. Architecture du dépôt (à créer)
```
ERO2/
├── CLAUDE.md, PLAN.md, README.md, pyproject.toml (ou requirements.txt), Makefile
├── docs/                 # sources (sujet, grille, cours) — ne pas modifier sauf ajout
│   └── pdf/              # PDF du cours si l'utilisateur les télécharge
├── config/               # YAML de scénarios (une campagne = un fichier)
├── src/moulinette/
│   ├── rng.py            # SeedSequence → générateurs par flux (CRN)
│   ├── engine.py         # moteur à événements discrets générique (heapq), horloge, trace
│   ├── stations.py       # Station multi-serveurs, capacité finie, discipline (FIFO, priorité, SJF, RR)
│   ├── models/           # waterfall.py, waterfall_finite.py, waterfall_backup.py, channels_dams.py, proposals.py
│   ├── theory.py         # mmck(), erlang_b/c, tandem, P-K, priorités — formules fermées + CTMC numérique
│   ├── metrics.py        # extraction des métriques par agent / par population, intégrale exacte de N(t), quantiles
│   ├── stats.py          # IC Student, Welch, apparié, Cohen, bootstrap, nb de réplications, Pareto, score, Jain, Gini
│   ├── experiment.py     # campagnes : grille de paramètres × réplications, parallèle, écriture results/
│   └── plots.py          # figures homogènes (matplotlib), N(t) en escalier, heatmaps, IC en barres d'erreur
├── tests/                # pytest : validation théorique, invariants (conservation des agents, temps ≥ 0, FIFO), reproductibilité seed
├── notebooks/            # exploration + notebook de démonstration propre par cas (pour la soutenance)
├── results/              # campagnes versionnées (ne jamais écraser)
├── data/enquete/         # vraies réponses (fournies par l'utilisateur)
├── rapport/              # rapport.md (→ PDF via pandoc ou typst), hypotheses.md, metriques.md, iterations.md, figures/
└── soutenance/           # support (≤ 15 min, ~12–15 slides) + notes orales + Q/R probables
```
Conventions : Python ≥ 3.11, numpy, scipy, pandas, matplotlib, pyyaml, pyarrow, pytest, tqdm (simpy autorisé pour un contrôle croisé mais le moteur principal est maison et testé). Le vocabulaire du TP (`t_arval_queue`, `t_arval_srv`, `t_depart_sys`, `t_sojourn`, `t_waiting`, `blocked`) est réutilisé dans les sorties par agent, étendu par station (`t_arval_queue_exec`, `t_depart_exec`, `t_arval_queue_front`, …) et par population (`population`).

## 4. Protocole d'une campagne
1. Écrire `config/<campagne>.yaml` (paramètres, grille, B, horizon / nb d'agents, warm-up, seeds).
2. Vérifier ρ < 1 (ou étiqueter instable). Choisir warm-up (graphique de Welch / moyenne glissante) et horizon ; justifier.
3. Pilote B=30 → estimer S → calculer B nécessaire pour une demi-largeur d'IC cible (ex. 2 % de la moyenne).
4. Lancer, sauvegarder raw + summary + figures, commit.
5. Analyse : IC, comparaisons appariées, Cohen, quantiles ; comparer à la théorie quand elle existe ; noter dans `rapport/iterations.md` (hypothèse → résultat → décision).

## 5. Livrables finaux (cf. SUJET.md)
Pour **chaque cas/question** : code, analyse (a) paramètres (b) comportement/stabilité (c) métriques standard (d) synthèse + recommandations de plages de paramètres + risques UX, et résultats bruts.
- `rapport/rapport.md` → PDF : 1. Contexte et acteurs ; 2. Enquête de terrain et facteurs externes ; 3. Hypothèses et modélisation ; 4. Méthodologie (simulateur, validation théorique, protocole statistique) ; 5. Cas 1 Q1/Q2/Q3 ; 6. Cas 2 Q1/Q2/proposition ; 7. Analyse multicritère et recommandations ; 8. Limites et périmètre de validité ; 9. Auto-positionnement sur la grille ; annexes (tables brutes, reproductibilité).
- `soutenance/` : ≤ 15 min, suivant le schéma du CM « Données → Modélisation/validation → Simulation → Analyse → Préconisations » ; préparer une liste de questions probables du jury (pourquoi Poisson ? pourquoi exponentiel ? combien de réplications et pourquoi ? que se passe-t-il si ρ→1 ? limites de l'enquête ? quelle recommandation et pour qui ?) avec réponses.
- `rapport/autopositionnement.md` : pour chaque critère, citer les preuves (sections, figures, fichiers) justifiant le niveau « Dépasse les attentes » — le prof invite explicitement à s'autopositionner sur la grille avant/pendant les coachings.

## 6. Façon de travailler avec l'utilisateur
- Avance phase par phase selon `PLAN.md`, en cochant ; après chaque phase, résume les résultats chiffrés clés et ce qui reste.
- Pose des questions seulement si un choix change fortement les résultats et n'est pas déductible (ex. vraies valeurs terrain). Sinon fais un choix raisonnable, consigne-le comme hypothèse, et continue.
- Les étudiants doivent pouvoir **défendre** le travail à l'oral : documente le *pourquoi* de chaque choix dans le rapport et produis une fiche de révision `soutenance/fiche_comprehension.md` (concepts, formules, résultats clés, réponses aux questions probables).
