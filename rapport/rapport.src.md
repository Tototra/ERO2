---
title: "SAÉ ERO2 — La moulinette comme système d'attente"
subtitle: "Simulation, validation théorique, benchmark statistique et préconisations"
date: "Rapport de groupe — ING3 SCIA, 2026–2027 (enseignant : N. Karamanov)"
lang: fr
margin:
  x: 1.8cm
  y: 2cm
header-includes:
  - |
    ```{=typst}
    #show figure: set block(breakable: true)
    #show table: set text(size: 7pt)
    #set table(inset: (x: 3pt, y: 2.5pt))
    #show figure.where(kind: table): set figure.caption(position: top)
    ```
---

# Résumé exécutif

Nous modélisons la moulinette EPITA comme un réseau de files d'attente : un tag réservé est exécuté par l'un des K runners, puis son résultat est envoyé au front par un serveur unique. Nous l'étudions avec un simulateur à événements discrets écrit pour ce projet. Le simulateur est **validé contre la théorie** : 44 IC 95 % sur 45 contiennent la valeur exacte (M/M/c, M/M/c/K, Erlang B, tandem de Jackson, CTMC exacte du tandem fini, Pollaczek-Khinchine, Cobham). Il est ensuite **benchmarké** : chaque chiffre est une moyenne sur B = 200 réplications avec IC 95 % de Student, et chaque comparaison est une différence appariée par nombres aléatoires communs (CRN), avec un d de Cohen.

Principaux résultats, avec les paramètres de référence (hypothèses H1 à H19, en attente de l'enquête de terrain) :

1. **Le goulot est le front, pas les runners.** À λ = 7, E[T] plafonne à 3,0 min dès K ≈ 24 : au-delà, ajouter des runners ne change plus rien. Accélérer l'unique serveur front est le levier, et sa saturation (λ ≥ μ_f) borne le périmètre de stabilité.
2. **Les files finies sous-dimensionnées détruisent l'expérience.** Avec (k_s, k_f) = (10, 5) en pointe, 3,7 % des tags sont refusés et 9,7 % des résultats deviennent des pages blanches, ce qui gaspille 9 % du calcul. Pour respecter P_err ≤ 1 % et P_blank ≤ 0,1 %, il faut k_s ≥ 26 et k_f ≥ 52. Ce dimensionnement est trouvé par CTMC exacte et confirmé par simulation.
3. **Le back-up remplace la perte par du délai.** En systématique, P_blank = 0, mais E[T] augmente de +0,8 min et la variance de +22 % (overflow) à +61 % (retry). Le back-up aléatoire est un compromis réglable par p. Le back-up ne crée pas de capacité.
4. **Atelier C : le mélange ING/PREPA double l'attente.** Le coefficient de variation du service est C_s² = 3,5. Les ING, dont les jobs sont courts, en paient le prix.
5. **Le barrage t_b / t_b/2 est rejeté.** En perte, il refuse 2/3 des tags ING. En rétention, il multiplie le séjour ING par 10 à t_b = 30.
6. **Recommandation pour l'Atelier C : priorité ING avec vieillissement (Δ ≈ 5 à 10 min), plus un serveur si possible.** Avec un budget constant, la priorité aux jobs courts réduit E[T] par tag de 17 %. Le vieillissement borne la famine des PREPA en pointe, que la priorité stricte provoque (+60 % pour les PREPA à ρ = 0,95).
7. **Le facteur humain peut faire s'effondrer le système.** Si la moitié des étudiants re-taguent après 10 min d'attente, une charge de pointe (λ = 7,5) provoque un effondrement métastable : E[T] passe de 5,5 à 576 min. Le **dédoublonnage des tags** en attente est une recommandation prioritaire et sans coût.

La démarche suit le schéma du CM « Données → Modélisation/validation → Simulation → Analyse → Préconisations ». Tous les résultats sont régénérables : `make all` relance les campagnes, et chaque campagne est versionnée dans `results/<campagne>/<date>_<githash>/`.

# 1. Contexte et acteurs

La moulinette exécute des test-suites sur le code poussé par les étudiants quand ils posent un tag réservé. Trois familles d'acteurs ont des attentes différentes, parfois contradictoires :

- **Les étudiants** (ING, PREPA, en particulier en première année) veulent un retour rapide et prévisible, sans tag refusé ni page blanche. Leur comportement modifie aussi la charge : rush avant la deadline, re-tag quand le résultat tarde.
- **L'équipe pédagogique** veut des retours avant la deadline et une équité entre populations (cas 2).
- **L'équipe infra** veut maîtriser le coût (nombre de runners, capacité du front, mémoire des buffers, stockage de back-up) et éviter le travail gaspillé.

Le sujet ne fournit aucune donnée chiffrée. Nous construisons donc un modèle paramétré, dont chaque hypothèse est explicitée (`rapport/hypotheses.md`, H1 à H19), et nous qualifions la sensibilité des conclusions à chaque paramètre.

# 2. Enquête de terrain et facteurs externes

**État au moment de ce rapport.** Le questionnaire de 15 questions (`docs/ENQUETE_TERRAIN.md`) et la grille d'interview des assistants sont prêts. Le script de dépouillement `src/analysis/enquete.py` (`make enquete`) est écrit et testé. Il lit l'export brut du formulaire, produit les distributions (tolérance à l'attente, profil temporel des tags, comportement de re-tag, expérience des refus et des pages blanches) et génère `config/parametres_terrain.yaml`. Ce fichier **surcharge automatiquement** les hypothèses de `config/base.yaml` dans toutes les campagnes. **Aucune réponse n'a été inventée.** Tant que l'enquête n'est pas dépouillée, les paramètres comportementaux sont étiquetés `HYPOTHESE`, et leur effet est mesuré par des analyses de sensibilité.

**Des facteurs externes aux paramètres du modèle.**

| Facteur externe (source) | Paramètre ou métrique | Impact mesuré | Section |
|---|---|---|---|
| Rush avant la deadline (Q4) | profil λ(t) ×1,5 pendant 1 h | Avec la configuration actuelle : 11 % de pages blanches et 12 % de refus pendant le rush | §7.2 |
| Croissance des effectifs | λ ×1,5, ×2 | ×1,5 sans renforcer le front : p90 = 25 min ; ×2 : il faut K = 32 et un front ×2 | §7.2 |
| Tolérance à l'attente (Q7–Q8) | seuils UX : 5 min (gênant), 15 min (inacceptable) | contraintes de dimensionnement (p90, P(T > 15)) | §5, §7 |
| Re-tag des impatients (Q9) | patience, probabilité de re-tag | effondrement métastable près de la saturation | §7.3 |
| Refus ou page blanche ? (Q10–Q12) | pondération P_err contre P_blank | la page blanche est jugée pire (silencieuse, gaspille le calcul) | §5.2 |
| Préférences d'organisation (Q13) | quotas, créneaux, file prioritaire | candidats du cas 2 | §6.3 |
| Population et atelier (Q1–Q2) | λ_I/λ_P, s_I/s_P | sensibilité du cas 2 | §6.1 |
| Interview infra | K, μ_s, μ_f, coûts | dimensionnement | §5 |

**Scénarios tirés du terrain** (cf. `docs/ENQUETE_TERRAIN.md`) : S1 journée calme, S2 rush deadline, S3 Atelier C (nominal et pointe), S4 croissance des effectifs. Ils sont joués sur la configuration actuelle et sur les configurations recommandées (§7).

**Limites de l'enquête, à rappeler lors de la soutenance** : auto-sélection des répondants, mémoire déclarative (le « pire temps d'attente » est surestimé), petit échantillon par population. Les paramètres issus de l'enquête doivent donc eux aussi faire l'objet d'une analyse de sensibilité. C'est déjà prévu, puisque les campagnes balaient chaque paramètre.

# 3. Hypothèses et modélisation

## 3.1 Le modèle « Waterfall » (cas 1)

![Carte de stabilité max(ρ1, ρ2) du tandem en fonction de (λ, K), et E[T] simulé (IC 95 %) comparé à Jackson.](figures/case1_q1_stabilite.png){width=100%}

- Arrivées de Poisson de taux λ (H2). Station 1 « exécution » : K serveurs, service Exp(μ_s), file FIFO de k_s places (infinie au Q1). Station 2 « front » : 1 serveur, service Exp(μ_f), file de k_f places.
- **Notation de Kendall** : au Q1, M/M/K → M/M/1, soit un réseau de Jackson en tandem. Au Q2, M/M/K/(K+k_s) → ·/M/1/(1+k_f) (H4 : k_s et k_f comptent les places d'attente).
- Le tag est refusé si la station 1 est pleine (message d'erreur). Le résultat est perdu si la station 2 est pleine (page blanche), et le runner est libéré (H6).
- Point de référence : λ = 6/min, K = 16, 1/μ_s = 2 min, 1/μ_f = 7,5 s. On a alors ρ1 = ρ2 = 0,75. En pointe, λ = 7,5 donne ρ = 0,94.

**Paramètres en jeu** : λ, K, μ_s, μ_f (Q1) ; k_s, k_f (Q2) ; stratégie, p, coût IO, délai de re-tentative, stockage (Q3).

## 3.2 Le modèle « Channels and dams » (cas 2)

Deux populations partagent le même tandem (K = 10, μ_f = 8). ING : λ_I = 5/min, service moyen 1 min. PREPA : λ_P = 0,5/min, service moyen 7 min (H11). On a ρ1 = 0,85 : les PREPA font 9 % des tags mais 41 % de la charge d'exécution. Le service global est un **mélange d'exponentielles** (hyperexponentielle), de C_s² = 3,5. Barrage (H12) : fermé pendant t_b, ouvert pendant t_b/2, en mode perte ou rétention.

## 3.3 Un seul simulateur pour tous les cas

`src/moulinette/models/tandem.py` est un simulateur à événements discrets (échéancier `heapq`). Il couvre tous les cas par configuration : files finies ou infinies, back-up retry ou overflow (systématique ou aléatoire), populations multiples, disciplines (FIFO, priorité, round-robin, vieillissement, SJF, serveurs dédiés), barrage, profil λ(t), re-tag. Il reprend le vocabulaire du TP (`t_arval_queue`, `t_arval_srv`, `t_depart_sys`, `t_sojourn`, `blocked`…), étendu par station. Contrairement au corrigé du TP, il n'utilise aucune boucle `DataFrame.loc`. Une réplication de 3000 minutes, soit environ 18 000 tags, prend ~0,05 s, et les réplications sont exécutées en parallèle. Cela permet les plus de 40 000 réplications de ce rapport.

# 4. Méthodologie

## 4.1 Protocole statistique (CM « Simulation, benchmarking et démarche statistique »)

- **Réplications Monte-Carlo** : B = 200 par scénario (50 à 100 pour les grilles exploratoires). Chaque métrique est rapportée avec son **IC 95 % de Student** : moyenne ± t_{0,975;B−1}·S/√B.
- **Nombres aléatoires communs (CRN)** : un générateur `numpy` indépendant par flux (arrivées par population, exécution, front, décision de back-up, durée de back-up, re-tag, re-tentatives). Ces générateurs sont dérivés de `SeedSequence([seed, b]).spawn(...)`. Deux scénarios comparés voient exactement les mêmes pushs et les mêmes durées. C'est vérifié par un test (`test_crn_memes_arrivees_entre_scenarios`).
- **Comparaisons** : IC de la différence appariée D_b = W_{2,b} − W_{1,b}. La différence est significative si l'IC exclut 0. On donne aussi le **d de Cohen** (négligeable < 0,2 ≤ faible < 0,5 ≤ moyen < 0,8 ≤ important). On utilise Welch quand l'appariement n'a pas de sens.
- **Distribution** : p50, p90, p95, p99 et variance empirique, et pas seulement la moyenne.
- **Warm-up et horizon** : méthode graphique de Welch (moyenne glissante du temps de séjour par date d'arrivée, moyennée sur 200 réplications partant à vide). On écarte 300 min sur un horizon de 3000 min, puis le système est vidé : les tags arrivés dans la fenêtre sont tous suivis jusqu'au bout, sans censure.
- **Benchmark versionné** : `results/<campagne>/<date>_<githash>/` contient `config.yaml` (paramètres, graines, B, version), `raw.parquet` (une ligne par réplication et par scénario, toutes les métriques) et `summary.csv`, plus les figures. Rien n'est écrasé.

![À gauche : l'exemple du CM rejoué (M/M/1 μ=6 contre M/M/2 μ=3, λ=5). 40 % des paires de runs isolés concluent à tort que la M/M/2 est meilleure. À droite : l'IC apparié CRN exclut 0 et contient Δ = 1/11.](figures/cm_exemple_mm1_mm2.png){width=100%}

<!-- table: cm_exemple -->

## 4.2 Combien de réplications, quel warm-up ?

![Méthode de Welch : le régime stationnaire est atteint en ~20 min à ρ = 0,75, mais en ~165 min à ρ = 0,94. Le warm-up retenu (300 min) couvre la pointe.](figures/warmup_welch.png){width=100%}

<!-- table: warmup -->

<!-- table: horizon_reps -->

![Demi-largeur de l'IC en fonction de B : décroissance en 1/√B. Multiplier B par 4 divise l'erreur par 2.](figures/precision_vs_B.png){width=55%}

Près de la saturation (ρ = 0,94), les réplications sont très variables, et un horizon court biaise E[T] vers le bas (−8 % à 250 min). D'où le choix d'un horizon de 3000 min et de la formule B ≈ (t·S/ε)² calculée sur un pilote.

## 4.3 Validation théorique du simulateur

<!-- table: validation_theorie | Modèle, Référence, Métrique, Théorie, Simulation (IC 95 %), Écart rel. (%), IC ∋ théorie | .4g -->

**44 IC sur 45 contiennent la valeur théorique.** C'est la couverture attendue d'un IC à 95 %, avec 2 à 3 échecs attendus par hasard. Chaque cas utilise une graine indépendante : avec les CRN, les tests seraient corrélés (itération M2). Le seul échec (Var(T) de M/M/8, z = −2,2) est compatible avec le hasard. Les tests `pytest` reprennent ces contrôles à 99,9 %, avec 40 tests verts.

**Approximation contre modèle exact (tandem fini).** La sortie d'une file finie n'est pas poissonnienne. L'approximation classique « station 2 = M/M/1/(1+k_f) de taux λ(1−P_err) » est donc fausse en toute rigueur. Nous avons résolu la **CTMC exacte** sur les états (n1, n2) en résolvant πQ = 0 : la simulation la retrouve, et l'approximation surestime P_blank de 1 à 2,3 %.

<!-- table: validation_approx_tandem_fini | λ, k_s, k_f, P_blank CTMC exacte, P_blank approx. M/M/1/(1+k_f), Erreur approx. (%), P_blank simulé (IC 95 %), IC ∋ exact | .4g -->

# 5. Cas 1 — Waterfall

## 5.1 Q1 : files infinies

**(a) Paramètres** : λ, K, μ_s, μ_f. **(b) Stabilité** : le système est stable si et seulement si λ < Kμ_s **et** λ < μ_f. La carte (§3.1) montre deux régions. Pour K < μ_f/μ_s = 16, le goulot est l'exécution. Pour K ≥ 16, c'est le front. À λ = 7, passer de K = 16 à K = 24 fait encore gagner 0,51 min (la station d'exécution reste chargée, ρ1 = 0,875), puis E[T] plafonne à 3,01 min, le plancher 1/μ_s + 1/(μ_f − λ) = 3 fixé par le front. Doubler μ_f (8 → 16) fait gagner 0,90 min.

<!-- table: case1_q1_reference | métrique, théorie, simulation, ± IC95, IC ∋ théorie | .4g -->

![Gauche : λ = 7, E[T] en fonction de K. Dès K ≈ 24, on atteint le plancher fixé par le front. Centre : accélérer le front est le vrai levier. Droite : sensibilité à la durée des test-suites.](figures/case1_q1_goulot.png){width=100%}

![Distribution du temps de séjour : la queue est exponentielle, et la théorie (T1 ⊥ T2, réversibilité) est retrouvée jusqu'au p99.](figures/case1_q1_distribution.png){width=100%}

**Comportement en dehors du périmètre de validité.** Près de ρ = 1, la relaxation vers le régime stationnaire est très lente : à ρ = 0,975, N(t) n.atteint E[N] = 89 qu.après ~600 min. Pour ρ ≥ 1, N(t) croît linéairement avec une pente λ − 8 = 1/min. La « moyenne » mesurée ne converge pas : elle dépend de l'horizon simulé.

![N(t) en régimes stable, critique et instable (1 run et moyenne de 50 runs).](figures/case1_q1_trajectoires.png){width=100%}

<!-- table: case1_q1_instable_horizon -->

**(c) Métriques standard** : voir les tableaux (E[N1], E[N2], U, E[T], quantiles, Var). **(d) Synthèse** : avec les paramètres de référence, le système est stable jusqu'à λ ≈ 8. E[T] dépasse le seuil « gênant » de 5 min dès λ ≈ 7,5 (E[T] = 5,5). Il faut dimensionner sur μ_f : pour garder ρ2 ≤ 0,8 à la pointe λ = 7,5, il faut μ_f ≥ 9,4/min. Côté UX, la queue de distribution est longue, avec p99 ≈ 4 × E[T] : un étudiant sur 100 attend 10 min même lorsque la moyenne est de 2,6 min.

## 5.2 Q2 : files finies (refus et pages blanches)

![Grille (k_s, k_f) à la pointe λ = 7,5, avec B = 50 par case. P_err ne dépend que de k_s. P_blank dépend surtout de k_f, et faiblement de k_s : plus de places en exécution laissent passer plus de résultats vers le front saturé.](figures/case1_q2_heatmaps_buffers.png){width=100%}

![P_err et P_blank en fonction de (K, λ) pour (k_s, k_f) = (10, 5).](figures/case1_q2_heatmaps_charge.png){width=80%}

![Gauche : refus en fonction de la charge (simulation, CTMC exacte, approximation). Centre : les buffers bornent le temps de séjour, un faux bon résultat obtenu au prix des pertes. Droite : le compromis k_f entre pages blanches et attente.](figures/case1_q2_courbes.png){width=100%}

<!-- table: case1_q2_compromis_kf -->

**Dimensionnement recommandé.** Ce sont les plus petits buffers qui respectent P_err ≤ 1 % et P_blank ≤ 0,1 %, calculés par CTMC exacte puis vérifiés par simulation (B = 200) :

<!-- table: case1_q2_dimensionnement | λ, K, ρ1, ρ2, k_s min, k_f min, P_err simulé, P_blank simulé, ± IC95 P_blank, p90(T) simulé | .3g -->

**Synthèse et risques UX.**

- **Biais de survie.** Des buffers trop petits *améliorent* le temps de séjour des tags livrés (E[T] = 2,5 min avec k_f = 0), au prix de 46 % de pages blanches. Il ne faut jamais juger une configuration sur E[T] seul.
- **Page blanche et refus.** Une page blanche est pire qu'un refus : elle est silencieuse, elle arrive après l'attente, et elle gaspille une exécution (9 % du calcul avec (10, 5)). k_f coûte peu (des messages en mémoire) et doit être large : k_f ≥ 53 à la pointe. k_s ≥ 26 suffit à K = 16. Avec K = 20, k_s = 5 suffit : un runner de plus remplace beaucoup de buffer.
- **Saturation du front.** Quand ρ2 → 1, k_f nécessaire explose (90 à λ = 7,8). Le levier reste μ_f.
- **Variante non simulée : blocage après service.** Un runner garderait son résultat tant que le front est plein. Il n'y aurait pas de page blanche, mais le runner resterait immobilisé, d'où plus de refus en amont. Le back-up overflow du Q3 obtient le même effet sans immobiliser de runner.

## 5.3 Q3 : back-up des résultats

**Modélisation (H7 à H10).** Juste avant la station 2, un résultat est sauvegardé (écriture Exp de moyenne 3 s, sur le chemin critique). S'il trouve la file du front pleine, il n'est pas perdu. Deux stratégies : **retry** (nouvelle tentative après Exp de moyenne 30 s) ou **overflow** (stockage FIFO réinjecté dès qu'une place se libère). Variante **systématique** (p = 1) ou **aléatoire** (sauvegarde avec probabilité p). Point de fonctionnement : pointe λ = 7,5, (k_s, k_f) = (10, 5).

![Effet de la probabilité de back-up p : pages blanches, E[T] et variance empirique (IC 95 %).](figures/case1_q3_vs_p.png){width=100%}

<!-- table: case1_q3_strategies | stratégie, P_blank, E[T], ±E[T], Var(T), p95, taux de back-up (IO), re-tentatives/job, stockage max, ΔE[T] vs sans (IC95), d Cohen | .3g -->

**Quel changement sur la proportion de pages blanches ?** En systématique avec un stockage suffisant, P_blank = 0. En aléatoire, P_blank décroît avec p, mais **moins vite que (1−p)·P_blank(sans)** : les résultats sauvegardés occupent les places du front et augmentent la perte des résultats non sauvegardés (retry à p = 0,5 : 7,0 % au lieu de 4,8 %). Avec un stockage borné à 20 résultats, P_blank = 0,5 %.

**Quels problèmes ?**

1. **Latence.** Les résultats sauvés attendent, et E[T] augmente de +0,80 min (d = 7, effet important).
2. **Variance.** Var(T) augmente de +22 % en overflow et de +61 % en retry, et le retry à délai long donne Var = 10,3. Le temps de retour devient moins prévisible.
3. **Saturation du stockage.** Il faut 46 résultats en pointe, et le stockage croît sans limite si λ ≥ μ_f.
4. **Résultats obsolètes.** Un résultat livré après que l'étudiant a poussé une nouvelle version est inutile : P(T > 15 min) est multiplié par 1,7 (overflow) ou 5,6 (retry).
5. **Coût IO.** Il y a une écriture par résultat, et le retry fait 1,3 tentative par job (11,8 avec un délai de 3 s).
6. **Ordre FIFO perdu en retry.** Un résultat plus récent peut passer devant un résultat plus ancien.
7. **Le back-up ne crée pas de capacité** (figure ci-dessous) : il transforme une perte en délai.

![Back-up en fonction de la charge : les pages blanches disparaissent, mais le temps de séjour et le stockage explosent à l'approche de μ_f.](figures/case1_q3_charge.png){width=100%}

<!-- table: case1_q3_charge -->

**Avantages d'un back-up aléatoire.** La charge d'écriture est réduite d'un facteur p, le surcoût de latence aussi (+0,08 min à p = 0,5 en overflow, contre +0,80 à p = 1), et la variance reste celle du système sans back-up. Le compromis est réglable : p permet de choisir un point du front de Pareto (pages blanches, p95, IO). Enfin, cela évite l'effet d'avalanche des retries quand le front sature.

![Front de Pareto des stratégies (P_blank, p95, coût IO).](figures/case1_q3_pareto.png){width=70%}

**Temps de séjour moyen et variance empirique dans ce modèle** (IC de Student sur la moyenne des variances par réplication, et IC bootstrap percentile) :

<!-- table: case1_q3_variance | .4g -->

En comparaison, la variance exacte du tandem de Jackson sans back-up et à files infinies est Var(T) = Var(T1) + Var(T2) = 4,34 à λ = 6 (T1 et T2 sont indépendants par réversibilité, ce que nous vérifions empiriquement : corr(T1, T2) = 0,006). À la pointe λ = 7,5, elle vaut 11,7. Les files finies *réduisent* la variance (4,29) en éliminant les longues attentes, au prix des pertes. Le back-up systématique la ramène vers celle d'un système sans perte (5,2 à 6,9), sans atteindre la valeur du tandem infini, car k_s borne toujours l'amont.

**Recommandation Q3.** Back-up **overflow systématique**, avec un stockage dimensionné à au moins 50 résultats en pointe, plus des buffers dimensionnés (§5.2) et un front renforcé. Le **retry** est à éviter : il est plus variable, il interroge le front en boucle et il perd l'ordre FIFO. Le **back-up aléatoire** (p ≈ 0,5 à 0,75) est un bon compromis si l'IO est coûteux.

# 6. Cas 2 — Channels and dams (Atelier C)

## 6.1 Q1 : deux populations en FIFO

<!-- table: case2_q1_populations | métrique, moyenne, ± IC95 | .3g -->

![Gauche : avec FIFO, les deux populations ont la même attente, mais des séjours très différents. Centre : à charge constante, l'attente croît avec la variabilité du service (approximation d'Allen-Cunneen). Droite : le ralentissement des ING croît avec la durée des jobs PREPA.](figures/case2_q1_populations.png){width=100%}

<!-- table: case2_q1_variabilite -->

**Lecture.** Avec FIFO, l'attente W est la même pour tous (Gini(W) ≈ 0). Mais le mélange de services courts et longs (C_s² = 3,5) **double** l'attente par rapport à un système homogène de même charge (+0,52 min, IC de Welch [0,48 ; 0,57]). C'est l'effet Pollaczek-Khinchine, et le cas M/H2/1 est validé exactement au §4.3. Ce sont les ING qui en paient le prix relatif : leur séjour vaut 2,5 fois leur temps de service, contre 1,2 fois pour les PREPA. Le phénomène observé dans l'énoncé (« certaines populations ont des temps d'attente plus élevés ») est ainsi reproduit en attente *relative*. L'approximation d'Allen-Cunneen surestime l'effet quand C_s² est grand, ce qui est une limite connue des approximations M/G/c.

<!-- table: case2_q1_part_prepa -->

## 6.2 Q2 : barrage t_b fermé / t_b/2 ouvert pour les ING

![Temps de séjour ING et PREPA, et refus ING, en fonction de t_b. Bande grise : FIFO sans barrage (IC 95 %).](figures/case2_q2_barrage.png){width=100%}

![Mode rétention, t_b = 30 : la rafale de tags ING libérée à chaque ouverture (« le barrage qui se vide »).](figures/case2_q2_dynamique.png){width=100%}

<!-- table: case2_q2_scenarios -->

Différences appariées (CRN) par rapport à FIFO, avec le d de Cohen :

<!-- table: case2_q2_apparie | scénario, métrique, Δ vs FIFO, IC95 bas, IC95 haut, significatif, d Cohen, effet | .3g -->

**Comparaison au modèle précédent.**

- **Barrage avec perte** : les ING sont ouverts 1/3 du temps, donc **2/3 de leurs tags sont refusés** quel que soit t_b. Les ING acceptés et les PREPA vont plus vite (−1,1 min pour les PREPA), mais seulement parce que la charge a été divisée par 3. Ce n'est pas un gain de conception : c'est un rationnement inacceptable côté UX.
- **Barrage avec rétention** : aucun refus, mais le séjour ING augmente d'environ t_b/3 (rétention moyenne), plus le temps de vidage de la rafale (≈ λ_I·t_b·s_I/K). On passe de 2,5 à 24 min à t_b = 30 (d = 57). Les PREPA arrivés juste après une ouverture subissent la rafale (+7,1 min). Toutes les différences sont statistiquement significatives et d'effet important.
- **Conclusion** : le barrage dégrade le séjour (rétention) ou l'accès (perte) des ING sans améliorer celui des PREPA d'une façon qu'une discipline de file n'obtiendrait pas mieux. Nous le **rejetons**.

## 6.3 Proposition : un meilleur système d'attente

**Candidats.**

- FIFO de référence.
- Barrages (meilleur t_b).
- **Priorité aux ING** : règle cμ, « jobs courts d'abord », optimale pour le temps moyen (Cobham, validé au §4.3).
- Priorité aux PREPA.
- **Priorité avec vieillissement** : on sert la tête de file qui maximise attente + bonus, avec un bonus Δ pour les ING. Δ = 0 donne FIFO, Δ = ∞ la priorité stricte.
- Round-robin entre populations.
- **Serveurs dédiés** (partition K = K_I + K_P).
- SJF sur la durée réelle, qui sert de borne (oracle, non implémentable, H17).
- **Ajout de serveurs** (K = 11, 12), pour arbitrer avec le coût.

**Critères à minimiser** : E[T] ING, E[T] PREPA (« le temps de séjour moyen pour les deux populations »), refus, inéquité (Gini du ralentissement), coût K. **Seuils d'admissibilité (H16)** : refus ≤ 1 %, E[T] PREPA ≤ 1,25 × FIFO (anti-famine). Méthode du CM : front de Pareto parmi les candidats admissibles, puis score pondéré (normalisation min-max **sur le front**) selon quatre profils d'acteurs, et analyse de sensibilité sur 20 000 jeux de poids tirés selon une loi de Dirichlet.

![Gauche : vieillissement, le continuum de FIFO (Δ=0) à la priorité stricte (Δ=∞). Droite : les candidats dans le plan (E[T] ING, E[T] PREPA). Contour noir : Pareto.](figures/case2_proposal.png){width=100%}

<!-- table: case2_proposal_multicritere | candidat, E[T] ING, E[T] PREPA, E[T] par tag, p90 PREPA, refus, Gini(ralentissement), coût K, admissible, Pareto, score étudiants, score équité pédagogique, score infra (coût) | .3g -->

<!-- table: case2_proposal_sensibilite_poids | .3f -->

![Robustesse du classement aux poids et à la définition de l'équité.](figures/case2_proposal_poids.png){width=85%}

**Analyse.**

1. **À budget constant (K = 10)**, le front de Pareto est un continuum. À un bout, la priorité PREPA (ou le round-robin, équivalent ici) ; à l'autre, la **priorité ING**, qui réduit E[T] par tag de 3,07 à 2,54 min (−17 %) et E[T] ING de 28 %, au prix de +15 % pour les PREPA. Le vieillissement parcourt ce front continûment.
2. **Le classement dépend de la définition de l'équité.** Avec l'équité relative (ralentissement), la priorité ING gagne 74 % des jeux de poids. Avec l'équité en attente absolue (Gini(W), définition du CM), FIFO gagne 66 %. C'est un choix de valeurs, que l'équipe pédagogique doit trancher : nous le présentons explicitement.
3. **Les serveurs dédiés sont un contre-exemple instructif.** La partition 6+4 perd la mutualisation (E[T] PREPA = 18 min, inadmissible). Même avec 12 serveurs, la meilleure partition (6+6) est dominée par FIFO K=12.
4. **Un serveur de plus, bien utilisé** : « vieillissement Δ=5, K=11 » domine FIFO K=10 sur E[T] ING (−36 %), E[T] PREPA (−4 %) et l'équité relative.

**Recommandation (cas 2).** Nous recommandons la **priorité aux ING avec vieillissement**, Δ ≈ 5 à 10 min. Elle conserve l'essentiel du gain de la règle cμ et garantit qu'un PREPA ne voit jamais un ING arrivé plus de Δ minutes après lui passer devant. Si le budget le permet, ajouter **un serveur** (K = 11). La robustesse est testée au §7.2 : en pointe, la priorité stricte affame les PREPA, alors que le vieillissement + K = 11 tient.

# 7. Analyse multicritère, robustesse et recommandations

## 7.1 Lois non exponentielles

<!-- table: robustesse_lois | loi d'exécution, E[T], ± IC95, attente exécution, Allen-Cunneen Wq·(1+cv²)/2, p95(T), Var(T), écart E[T] à Jackson (%) | .3g -->

L'hypothèse exponentielle (H3) influence peu E[T] (de −3 % à +8 % pour cv de 0 à 3), parce que l'attente ne pèse que 4 % du séjour à ρ1 = 0,75. En revanche, elle influence beaucoup la variance et les quantiles (p95 de 3,5 à 9,0 min). Les recommandations fondées sur E[T] sont robustes. Celles fondées sur le p90 doivent être recalibrées dès que l'interview infra fournira la vraie distribution des durées.

## 7.2 Scénarios terrain (S1 à S4) et rush deadline

![Rush deadline (λ ×1,5 pendant 1 h) : la configuration actuelle « paraît » rapide parce qu'elle perd 11 % des résultats et refuse 12 % des tags. La configuration recommandée ne perd rien, et le renforcement du front ramène E[T] sous 5 min.](figures/robustesse_rush.png){width=100%}

<!-- table: robustesse_rush -->

<!-- table: robustesse_scenarios | scénario, configuration, E[T], ± IC95, p90(T), P(T>15), P_err, P_blank, U2, stockage max | .3g -->

<!-- table: robustesse_cas2 | scénario, politique, E[T] ING, ± ING, E[T] PREPA, ± PREPA, p90 PREPA, Gini(ralentissement) | .3g -->

## 7.3 Rétroaction humaine : le re-tag des impatients

<!-- table: robustesse_retag | scénario, configuration, E[T], ± IC95, p90(T), U1, U2, doublons re-tag / tag | .4g -->

<!-- table: robustesse_retag_apparie -->

**Effondrement métastable.** Un étudiant qui re-tague parce que son résultat tarde ajoute une moulinette, ce qui rallonge l'attente de tous et provoque d'autres re-tags. Loin de la saturation (λ = 6, patience de 10 min), l'effet est négligeable : +0,5 % de charge. Mais à la pointe (λ = 7,5), la boucle de rétroaction fait basculer le système dans un régime saturé où E[T] dépasse 9 h. Avec une patience de 5 min, même la charge normale s'effondre. C'est le facteur externe au plus fort impact de toute l'étude. La parade est **organisationnelle et gratuite** : **dédoublonner les tags** (un tag poussé alors qu'une moulinette du même étudiant est déjà en file la remplace au lieu de s'ajouter), afficher la position dans la file et une estimation d'attente pour éviter les re-tags inutiles, ou appliquer un quota par étudiant (Q13). Avec le dédoublonnage, le système est par construction celui sans re-tag.

## 7.4 Recommandations finales (plages de paramètres et risques)

| # | Recommandation | Plage ou valeur | Gain attendu (simulé, IC 95 %) | Risque / condition de validité | Acteur |
|---|---|---|---|---|---|
| R1 | Dimensionner le **front** avant les runners | ρ2 ≤ 0,8 en pointe, soit μ_f ≥ 1,25 λ_pointe (front ×1,5 aux paramètres de référence) | En pointe stationnaire, E[T] passe de 4,6 à 3,1 min. Le front ×1,5 absorbe une croissance ×1,5 (p90 de 25 à 7,5 min). | Coût du front ; ρ2 à suivre en production | Infra |
| R2 | Buffers : k_s ≥ 26 (K = 16) ou k_s ≥ 5 (K = 20) ; k_f ≥ 53 | P_err ≤ 1 %, P_blank ≤ 0,1 % à λ = 7,5 | P_blank passe de 9,7 % à 0,1 % (CTMC + simulation) | Valable pour ρ2 ≤ 0,94 ; au-delà, k_f explose | Infra, étudiants |
| R3 | Back-up **overflow systématique**, stockage ≥ 50 (200 par sécurité) | — | P_blank = 0 ; +0,8 min à la pointe sous-dimensionnée, quasi nul une fois R1 et R2 appliquées | Le stockage croît sans limite si λ ≥ μ_f : alerter sur la taille du stockage | Infra, étudiants |
| R4 | Atelier C : **priorité ING avec vieillissement** Δ ≈ 5 à 10 min | K = 10, ou K = 11 si budget | E[T] ING −17 à −24 % à K = 10 ; avec K = 11 : ING −36 %, PREPA −4 % | Δ trop grand revient à la priorité stricte, qui affame les PREPA en pointe (+60 %) | Étudiants, pédagogie |
| R5 | **Ne pas** mettre en place le barrage t_b / t_b/2 | — | Évite 2/3 de refus ING (perte) ou un séjour ×10 (rétention) | — | Pédagogie |
| R6 | **Dédoublonner les tags** et afficher la position dans la file | — | Supprime l'effondrement métastable (E[T] de 576 à 5,5 min à λ = 7,5) | Nécessite d'identifier l'étudiant et l'exercice dans le tag | Infra, étudiants |
| R7 | Croissance ×2 des effectifs | K = 32, front ×2 | p90 de 28 à 4,9 min | Revalider avec les vraies durées | Infra |

# 8. Limites et périmètre de validité

- **Paramètres non encore calibrés sur le terrain.** λ, μ_s, μ_f et les comportements sont des hypothèses en attente de l'enquête. Chaque conclusion a été testée en sensibilité. Les conclusions *qualitatives* (goulot front, back-up = délai, mélange = attente doublée, barrage rejeté, priorité courte + vieillissement, re-tag dangereux) sont robustes sur toutes les plages testées. Les valeurs chiffrées (k_s, k_f, Δ) sont à recalculer avec `make enquete && make all`.
- **Périmètre de stabilité.** Toutes les moyennes ne sont valables que si ρ1 < 1 et ρ2 < 1. Près de ρ = 1, la relaxation est lente et les IC s'élargissent : il faut augmenter l'horizon et B (§4.2).
- **Modèle markovien.** Exponentielles et Poisson : §7.1 pour les lois de service. Les arrivées groupées (un groupe qui tague en même temps, cf. TD4) et les corrélations ne sont pas modélisées.
- **Front à un serveur.** « Front ×1,5 » modélise une accélération (μ_f), pas un second serveur (M/M/2). Les deux ont des effets proches à charge égale.
- **Re-tag.** Le modèle est simple : une seule re-tentative, l'original continue. Le phénomène de métastabilité est robuste, mais son seuil exact dépend de la patience réelle (Q9).
- **Équité.** Deux définitions donnent des recommandations différentes. C'est un choix de valeurs, laissé à l'équipe pédagogique.
- **Le back-up n'a pas de coût de stockage monétaire explicite.** Le coût est mesuré en volume (stockage max) et en IO (taux de back-up).

# 9. Auto-positionnement sur la grille

Voir `rapport/autopositionnement.md` : pour chaque critère, les preuves (sections, figures, fichiers) qui justifient le niveau visé.

# Annexes

## A. Reproductibilité

```
make setup        # environnement (uv) + dépendances
make test         # 40 tests : validation théorique, invariants, stats, enquête
make validate     # tableau simu vs théorie, exemple du CM, warm-up, B
make case1 case2  # campagnes des cas 1 et 2
make robustness   # scénarios terrain, lois, re-tag
make enquete      # dès que data/enquete/reponses.csv existe
make report       # ce rapport (tableaux injectés depuis rapport/tables/*.csv)
```

Chaque campagne produit `results/<campagne>/<date>_<githash>/{config.yaml, raw.parquet, summary.csv, *.png, *.csv}`. Les graines (`seed = 2027`, CRN `SeedSequence([seed, b])`) rendent chaque chiffre bit à bit reproductible.

## B. Fichiers du dépôt

`src/moulinette/` : `rng.py` (CRN), `engine.py` (échéancier), `stations.py` (disciplines), `models/tandem.py` (simulateur), `theory.py` (formules et CTMC), `metrics.py`, `stats.py`, `experiment.py`, `plots.py`, `campaigns/*.py`. `tests/` : 40 tests. `rapport/` : ce rapport, hypothèses, métriques, journal d'itérations, auto-positionnement. `soutenance/` : support, notes, Q/R, fiche de compréhension.
