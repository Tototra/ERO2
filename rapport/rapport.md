<!-- Fichier GÉNÉRÉ par `make report` depuis rapport.src.md : ne pas éditer -->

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

| Méthode                            |      Δ |   IC bas |   IC haut |   d Cohen |
|:-----------------------------------|-------:|---------:|----------:|----------:|
| Welch, runs courts indépendants    | 0.102  |   0.0153 |    0.189  |     0.231 |
| Apparié CRN, runs courts           | 0.092  |   0.087  |    0.097  |     0.214 |
| Apparié CRN, runs longs (2000 min) | 0.0908 |   0.09   |    0.0915 |     0.761 |

## 4.2 Combien de réplications, quel warm-up ?

![Méthode de Welch : le régime stationnaire est atteint en ~20 min à ρ = 0,75, mais en ~165 min à ρ = 0,94. Le warm-up retenu (300 min) couvre la pointe.](figures/warmup_welch.png){width=100%}

|   λ |   ρ max |   E[T] théorie |   date à partir de laquelle la moyenne glissante est à ±2 % (min) |
|----:|--------:|---------------:|------------------------------------------------------------------:|
| 6   |   0.75  |           2.6  |                                                                20 |
| 7.5 |   0.938 |           5.46 |                                                               165 |

|   horizon (min) |   E[T] simulé |   demi-largeur IC |   écart à la théorie (%) |   S (entre réplications) |   B requis pour ±1 % |
|----------------:|--------------:|------------------:|-------------------------:|-------------------------:|---------------------:|
|         250     |          5.02 |            0.208  |                   -8.03  |                    1.49  |             3.12e+03 |
|         500     |          5.41 |            0.216  |                   -0.865 |                    1.55  |             3.37e+03 |
|           1e+03 |          5.54 |            0.189  |                    1.52  |                    1.36  |             2.58e+03 |
|           3e+03 |          5.56 |            0.112  |                    1.81  |                    0.805 |           909        |
|           6e+03 |          5.49 |            0.0722 |                    0.599 |                    0.518 |           377        |

![Demi-largeur de l'IC en fonction de B : décroissance en 1/√B. Multiplier B par 4 divise l'erreur par 2.](figures/precision_vs_B.png){width=55%}

Près de la saturation (ρ = 0,94), les réplications sont très variables, et un horizon court biaise E[T] vers le bas (−8 % à 250 min). D'où le choix d'un horizon de 3000 min et de la formule B ≈ (t·S/ε)² calculée sur un pilote.

## 4.3 Validation théorique du simulateur

| Modèle                             | Référence           | Métrique    |   Théorie | Simulation (IC 95 %)   |   Écart rel. (%) | IC ∋ théorie   |
|:-----------------------------------|:--------------------|:------------|----------:|:-----------------------|-----------------:|:---------------|
| M/M/1 λ=5 μ=6 (ρ=0.83)             | Erlang C            | T_mean      |   1       | 0.9986 ± 0.0096        |        -0.1394   | oui            |
| M/M/1 λ=5 μ=6 (ρ=0.83)             | Erlang C            | W_exec_mean |   0.8333  | 0.8318 ± 0.0095        |        -0.1816   | oui            |
| M/M/1 λ=5 μ=6 (ρ=0.83)             | Erlang C            | N1          |   5       | 4.994 ± 0.05           |        -0.1175   | oui            |
| M/M/1 λ=5 μ=6 (ρ=0.83)             | Erlang C            | T_var       |   1       | 0.9853 ± 0.03          |        -1.473    | oui            |
| M/M/1 λ=5 μ=6 (ρ=0.83)             | Erlang C            | U1          |   0.8333  | 0.8339 ± 0.00096       |         0.07277  | oui            |
| M/M/2 λ=5 μ=3 (ρ=0.83)             | Erlang C            | T_mean      |   1.091   | 1.097 ± 0.0093         |         0.559    | oui            |
| M/M/2 λ=5 μ=3 (ρ=0.83)             | Erlang C            | W_exec_mean |   0.7576  | 0.7635 ± 0.0091        |         0.7766   | oui            |
| M/M/2 λ=5 μ=3 (ρ=0.83)             | Erlang C            | N1          |   5.455   | 5.485 ± 0.049          |         0.5655   | oui            |
| M/M/2 λ=5 μ=3 (ρ=0.83)             | Erlang C            | T_var       |   1.052   | 1.071 ± 0.031          |         1.775    | oui            |
| M/M/2 λ=5 μ=3 (ρ=0.83)             | Erlang C            | U1          |   0.8333  | 0.8338 ± 0.00099       |         0.05478  | oui            |
| M/M/8 λ=7.2 μ=1 (ρ=0.90)           | Erlang C            | T_mean      |   1.877   | 1.87 ± 0.015           |        -0.3722   | oui            |
| M/M/8 λ=7.2 μ=1 (ρ=0.90)           | Erlang C            | W_exec_mean |   0.8769  | 0.8698 ± 0.015         |        -0.8149   | oui            |
| M/M/8 λ=7.2 μ=1 (ρ=0.90)           | Erlang C            | N1          |  13.51    | 13.47 ± 0.11           |        -0.3499   | oui            |
| M/M/8 λ=7.2 μ=1 (ρ=0.90)           | Erlang C            | T_var       |   2.423   | 2.358 ± 0.058          |        -2.692    | NON            |
| M/M/8 λ=7.2 μ=1 (ρ=0.90)           | Erlang C            | U1          |   0.9     | 0.9003 ± 0.00085       |         0.02787  | oui            |
| M/M/16 λ=7.2 μ=0.5 (ρ=0.90)        | Erlang C            | T_mean      |   2.739   | 2.733 ± 0.015          |        -0.2328   | oui            |
| M/M/16 λ=7.2 μ=0.5 (ρ=0.90)        | Erlang C            | W_exec_mean |   0.7392  | 0.7341 ± 0.015         |        -0.6865   | oui            |
| M/M/16 λ=7.2 μ=0.5 (ρ=0.90)        | Erlang C            | N1          |  19.72    | 19.68 ± 0.12           |        -0.2103   | oui            |
| M/M/16 λ=7.2 μ=0.5 (ρ=0.90)        | Erlang C            | T_var       |   5.302   | 5.263 ± 0.065          |        -0.728    | oui            |
| M/M/16 λ=7.2 μ=0.5 (ρ=0.90)        | Erlang C            | U1          |   0.9     | 0.8995 ± 0.00088       |        -0.05139  | oui            |
| M/M/1/3 (TP)                       | M/M/c/K             | p_err       |   0.025   | 0.025 ± 0.00012        |        -0.009794 | oui            |
| M/M/1/3 (TP)                       | M/M/c/K             | N1          |   0.45    | 0.4499 ± 0.00052       |        -0.02484  | oui            |
| M/M/1/3 (TP)                       | M/M/c/K             | T_mean      |   0.04615 | 0.04612 ± 4.1e-05      |        -0.07866  | oui            |
| M/M/6/6 Erlang B                   | M/M/c/K             | p_err       |   0.3898  | 0.3898 ± 0.00049       |         0.02509  | oui            |
| M/M/6/6 Erlang B                   | M/M/c/K             | N1          |   4.882   | 4.882 ± 0.0018         |        -0.006914 | oui            |
| M/M/6/6 Erlang B                   | M/M/c/K             | T_mean      |   1       | 1 ± 0.00095            |         0.02892  | oui            |
| M/M/16/26 (station 1, k_s=10)      | M/M/c/K             | p_err       |   0.03733 | 0.03746 ± 0.00043      |         0.3368   | oui            |
| M/M/16/26 (station 1, k_s=10)      | M/M/c/K             | N1          |  16.96    | 16.97 ± 0.024          |         0.04921  | oui            |
| M/M/16/26 (station 1, k_s=10)      | M/M/c/K             | T_mean      |   2.35    | 2.352 ± 0.0033         |         0.08672  | oui            |
| Tandem Jackson M/M/16→M/M/1 λ=6    | Burke/Jackson       | T_mean      |   2.602   | 2.603 ± 0.0057         |         0.02698  | oui            |
| Tandem Jackson M/M/16→M/M/1 λ=6    | Burke/Jackson       | T_var       |   4.342   | 4.342 ± 0.016          |         0.00984  | oui            |
| Tandem Jackson M/M/16→M/M/1 λ=6    | Burke/Jackson       | T_p50       |   2.047   | 2.048 ± 0.0059         |         0.03062  | oui            |
| Tandem Jackson M/M/16→M/M/1 λ=6    | Burke/Jackson       | T_p90       |   5.312   | 5.312 ± 0.011          |         0.007428 | oui            |
| Tandem Jackson M/M/16→M/M/1 λ=6    | Burke/Jackson       | T_p99       |   9.918   | 9.913 ± 0.023          |        -0.04428  | oui            |
| Tandem Jackson M/M/16→M/M/1 λ=6    | Burke/Jackson       | N1          |  12.61    | 12.63 ± 0.03           |         0.1308   | oui            |
| Tandem Jackson M/M/16→M/M/1 λ=6    | Burke/Jackson       | N2          |   3       | 2.99 ± 0.025           |        -0.3264   | oui            |
| Tandem fini λ=7.5 k_s=10 k_f=5     | CTMC exacte (n1,n2) | p_err       |   0.03733 | 0.03716 ± 0.00057      |        -0.4508   | oui            |
| Tandem fini λ=7.5 k_s=10 k_f=5     | CTMC exacte (n1,n2) | p_blank     |   0.09678 | 0.09715 ± 0.00055      |         0.3824   | oui            |
| Tandem fini λ=7.5 k_s=10 k_f=5     | CTMC exacte (n1,n2) | N1          |  16.96    | 16.96 ± 0.033          |        -0.0392   | oui            |
| Tandem fini λ=7.5 k_s=10 k_f=5     | CTMC exacte (n1,n2) | N2          |   2.599   | 2.598 ± 0.0055         |        -0.03062  | oui            |
| Tandem fini λ=7.5 k_s=10 k_f=5     | CTMC exacte (n1,n2) | U2          |   0.8118  | 0.8116 ± 0.00068       |        -0.01985  | oui            |
| M/H2/1 (2 populations FIFO)        | Pollaczek-Khinchine | W_exec_mean |   1.96    | 1.956 ± 0.015          |        -0.2237   | oui            |
| M/H2/1 (2 populations FIFO)        | Pollaczek-Khinchine | T_mean      |   2.869   | 2.865 ± 0.016          |        -0.1565   | oui            |
| M/H2/1 priorité non préemptive I>P | Cobham              | T_mean_I    |   2       | 2 ± 0.0085             |        -0.02117  | oui            |
| M/H2/1 priorité non préemptive I>P | Cobham              | T_mean_P    |   6.8     | 6.793 ± 0.034          |        -0.09775  | oui            |

**44 IC sur 45 contiennent la valeur théorique.** C'est la couverture attendue d'un IC à 95 %, avec 2 à 3 échecs attendus par hasard. Chaque cas utilise une graine indépendante : avec les CRN, les tests seraient corrélés (itération M2). Le seul échec (Var(T) de M/M/8, z = −2,2) est compatible avec le hasard. Les tests `pytest` reprennent ces contrôles à 99,9 %, avec 40 tests verts.

**Approximation contre modèle exact (tandem fini).** La sortie d'une file finie n'est pas poissonnienne. L'approximation classique « station 2 = M/M/1/(1+k_f) de taux λ(1−P_err) » est donc fausse en toute rigueur. Nous avons résolu la **CTMC exacte** sur les états (n1, n2) en résolvant πQ = 0 : la simulation la retrouve, et l'approximation surestime P_blank de 1 à 2,3 %.

|   λ |   k_s |   k_f |   P_blank CTMC exacte |   P_blank approx. M/M/1/(1+k_f) |   Erreur approx. (%) | P_blank simulé (IC 95 %)   | IC ∋ exact   |
|----:|------:|------:|----------------------:|--------------------------------:|---------------------:|:---------------------------|:-------------|
| 6   |     2 |     1 |               0.2242  |                         0.2267  |               1.103  | 0.2241 ± 0.00056           | oui          |
| 6   |    10 |     5 |               0.05014 |                         0.0506  |               0.9104 | 0.05027 ± 0.00049          | oui          |
| 7   |     2 |     1 |               0.2429  |                         0.2466  |               1.495  | 0.2426 ± 0.00054           | oui          |
| 7   |    10 |     5 |               0.08298 |                         0.08466 |               2.018  | 0.08316 ± 0.00053          | oui          |
| 7.5 |     2 |     1 |               0.2464  |                         0.2503  |               1.586  | 0.2464 ± 0.00058           | oui          |
| 7.5 |    10 |     5 |               0.09678 |                         0.099   |               2.288  | 0.09695 ± 0.00057          | oui          |
| 8   |     2 |     1 |               0.2468  |                         0.2508  |               1.617  | 0.2469 ± 0.0006            | oui          |
| 8   |    10 |     5 |               0.1065  |                         0.1089  |               2.234  | 0.1064 ± 0.00058           | oui          |
| 9   |     2 |     1 |               0.2411  |                         0.2448  |               1.549  | 0.241 ± 0.00054            | oui          |
| 9   |    10 |     5 |               0.1132  |                         0.1149  |               1.533  | 0.1133 ± 0.00062           | oui          |

# 5. Cas 1 — Waterfall

## 5.1 Q1 : files infinies

**(a) Paramètres** : λ, K, μ_s, μ_f. **(b) Stabilité** : le système est stable si et seulement si λ < Kμ_s **et** λ < μ_f. La carte (§3.1) montre deux régions. Pour K < μ_f/μ_s = 16, le goulot est l'exécution. Pour K ≥ 16, c'est le front. À λ = 7, passer de K = 16 à K = 24 fait encore gagner 0,51 min (la station d'exécution reste chargée, ρ1 = 0,875), puis E[T] plafonne à 3,01 min, le plancher 1/μ_s + 1/(μ_f − λ) = 3 fixé par le front. Doubler μ_f (8 → 16) fait gagner 0,90 min.

| métrique      |   théorie |   simulation |   ± IC95 | IC ∋ théorie   |
|:--------------|----------:|-------------:|---------:|:---------------|
| E[T] (min)    |     2.602 |       2.605  | 0.006376 | oui            |
| Var(T) (min²) |     4.342 |       4.347  | 0.01765  | oui            |
| p50(T)        |     2.047 |       2.05   | 0.00647  | oui            |
| p90(T)        |     5.312 |       5.316  | 0.01239  | oui            |
| p95(T)        |     6.699 |       6.701  | 0.01456  | oui            |
| p99(T)        |     9.918 |       9.919  | 0.02365  | oui            |
| E[N1]         |    12.61  |      12.64   | 0.0319   | oui            |
| E[N2]         |     3     |       3.003  | 0.02719  | oui            |
| U1 = ρ1       |     0.75  |       0.7511 | 0.00121  | oui            |
| U2 = ρ2       |     0.75  |       0.7503 | 0.001254 | oui            |
| E[T1]         |     2.102 |       2.105  | 0.004201 | oui            |
| E[T2]         |     0.5   |       0.4999 | 0.004185 | oui            |

![Gauche : λ = 7, E[T] en fonction de K. Dès K ≈ 24, on atteint le plancher fixé par le front. Centre : accélérer le front est le vrai levier. Droite : sensibilité à la durée des test-suites.](figures/case1_q1_goulot.png){width=100%}

![Distribution du temps de séjour : la queue est exponentielle, et la théorie (T1 ⊥ T2, réversibilité) est retrouvée jusqu'au p99.](figures/case1_q1_distribution.png){width=100%}

**Comportement en dehors du périmètre de validité.** Près de ρ = 1, la relaxation vers le régime stationnaire est très lente : à ρ = 0,975, N(t) n.atteint E[N] = 89 qu.après ~600 min. Pour ρ ≥ 1, N(t) croît linéairement avec une pente λ − 8 = 1/min. La « moyenne » mesurée ne converge pas : elle dépend de l'horizon simulé.

![N(t) en régimes stable, critique et instable (1 run et moyenne de 50 runs).](figures/case1_q1_trajectoires.png){width=100%}

|   horizon (min) |   E[T] « mesuré » |   ± IC95 |
|----------------:|------------------:|---------:|
|             100 |              10.9 |    0.725 |
|             200 |              18.9 |    1.14  |
|             400 |              33.6 |    1.57  |
|             800 |              61.4 |    2.14  |

**(c) Métriques standard** : voir les tableaux (E[N1], E[N2], U, E[T], quantiles, Var). **(d) Synthèse** : avec les paramètres de référence, le système est stable jusqu'à λ ≈ 8. E[T] dépasse le seuil « gênant » de 5 min dès λ ≈ 7,5 (E[T] = 5,5). Il faut dimensionner sur μ_f : pour garder ρ2 ≤ 0,8 à la pointe λ = 7,5, il faut μ_f ≥ 9,4/min. Côté UX, la queue de distribution est longue, avec p99 ≈ 4 × E[T] : un étudiant sur 100 attend 10 min même lorsque la moyenne est de 2,6 min.

## 5.2 Q2 : files finies (refus et pages blanches)

![Grille (k_s, k_f) à la pointe λ = 7,5, avec B = 50 par case. P_err ne dépend que de k_s. P_blank dépend surtout de k_f, et faiblement de k_s : plus de places en exécution laissent passer plus de résultats vers le front saturé.](figures/case1_q2_heatmaps_buffers.png){width=100%}

![P_err et P_blank en fonction de (K, λ) pour (k_s, k_f) = (10, 5).](figures/case1_q2_heatmaps_charge.png){width=80%}

![Gauche : refus en fonction de la charge (simulation, CTMC exacte, approximation). Centre : les buffers bornent le temps de séjour, un faux bon résultat obtenu au prix des pertes. Droite : le compromis k_f entre pages blanches et attente.](figures/case1_q2_courbes.png){width=100%}

|   k_f |   P_blank |        ± |   E[T] |   p90(T) |   p99(T) |   travail gaspillé |
|------:|----------:|---------:|-------:|---------:|---------:|-------------------:|
|     0 |  0.456    | 0.000579 |   2.5  |     5.17 |     9.75 |           0.465    |
|     2 |  0.204    | 0.000599 |   2.61 |     5.29 |     9.88 |           0.201    |
|     5 |  0.0969   | 0.00057  |   2.77 |     5.45 |    10.1  |           0.0915   |
|    10 |  0.0396   | 0.000495 |   2.99 |     5.68 |    10.3  |           0.0359   |
|    20 |  0.00935  | 0.000331 |   3.27 |     6.03 |    10.6  |           0.00823  |
|    40 |  0.000774 | 0.000108 |   3.48 |     6.4  |    11    |           0.00067  |
|    80 |  3.41e-06 | 5.46e-06 |   3.52 |     6.52 |    11.1  |           4.02e-06 |

**Dimensionnement recommandé.** Ce sont les plus petits buffers qui respectent P_err ≤ 1 % et P_blank ≤ 0,1 %, calculés par CTMC exacte puis vérifiés par simulation (B = 200) :

|   λ |   K |    ρ1 |    ρ2 |   k_s min |   k_f min |   P_err simulé |   P_blank simulé |   ± IC95 P_blank |   p90(T) simulé |
|----:|----:|------:|------:|----------:|----------:|---------------:|-----------------:|-----------------:|----------------:|
| 6   |  16 | 0.75  | 0.75  |         6 |        17 |        0.00941 |         0.000832 |         8.15e-05 |            5.19 |
| 6   |  20 | 0.6   | 0.75  |         0 |        17 |        0.00983 |         0.000805 |         8.24e-05 |            5.12 |
| 7   |  16 | 0.875 | 0.875 |        15 |        31 |        0.00922 |         0.00101  |         0.000116 |            6.07 |
| 7   |  20 | 0.7   | 0.875 |         3 |        31 |        0.00989 |         0.00104  |         0.000118 |            5.68 |
| 7.5 |  16 | 0.938 | 0.938 |        26 |        52 |        0.00995 |         0.00103  |         0.000149 |            7.81 |
| 7.5 |  20 | 0.75  | 0.938 |         5 |        53 |        0.00986 |         0.00109  |         0.000172 |            6.84 |
| 7.8 |  16 | 0.975 | 0.975 |        45 |        90 |        0.0101  |         0.00106  |         0.000212 |           11.7  |
| 7.8 |  20 | 0.78  | 0.975 |         7 |        96 |        0.00853 |         0.00113  |         0.000236 |            9.88 |

**Synthèse et risques UX.**

- **Biais de survie.** Des buffers trop petits *améliorent* le temps de séjour des tags livrés (E[T] = 2,5 min avec k_f = 0), au prix de 46 % de pages blanches. Il ne faut jamais juger une configuration sur E[T] seul.
- **Page blanche et refus.** Une page blanche est pire qu'un refus : elle est silencieuse, elle arrive après l'attente, et elle gaspille une exécution (9 % du calcul avec (10, 5)). k_f coûte peu (des messages en mémoire) et doit être large : k_f ≥ 53 à la pointe. k_s ≥ 26 suffit à K = 16. Avec K = 20, k_s = 5 suffit : un runner de plus remplace beaucoup de buffer.
- **Saturation du front.** Quand ρ2 → 1, k_f nécessaire explose (90 à λ = 7,8). Le levier reste μ_f.
- **Variante non simulée : blocage après service.** Un runner garderait son résultat tant que le front est plein. Il n'y aurait pas de page blanche, mais le runner resterait immobilisé, d'où plus de refus en amont. Le back-up overflow du Q3 obtient le même effet sans immobiliser de runner.

## 5.3 Q3 : back-up des résultats

**Modélisation (H7 à H10).** Juste avant la station 2, un résultat est sauvegardé (écriture Exp de moyenne 3 s, sur le chemin critique). S'il trouve la file du front pleine, il n'est pas perdu. Deux stratégies : **retry** (nouvelle tentative après Exp de moyenne 30 s) ou **overflow** (stockage FIFO réinjecté dès qu'une place se libère). Variante **systématique** (p = 1) ou **aléatoire** (sauvegarde avec probabilité p). Point de fonctionnement : pointe λ = 7,5, (k_s, k_f) = (10, 5).

![Effet de la probabilité de back-up p : pages blanches, E[T] et variance empirique (IC 95 %).](figures/case1_q3_vs_p.png){width=100%}

| stratégie                 |   P_blank |   E[T] |   ±E[T] |   Var(T) |   p95 |   taux de back-up (IO) |   re-tentatives/job |   stockage max | ΔE[T] vs sans (IC95)    | d Cohen           |
|:--------------------------|----------:|-------:|--------:|---------:|------:|-----------------------:|--------------------:|---------------:|:------------------------|:------------------|
| sans back-up              |   0.0969  |   2.77 | 0.0051  |     4.29 |  6.84 |                   0    |              0      |           0    | nan                     | nan               |
| retry p=0.1               |   0.0926  |   2.79 | 0.00506 |     4.31 |  6.86 |                   0.1  |              0.0172 |           3.61 | +0.020 [+0.019; +0.020] | 0.54 (moyen)      |
| retry p=0.25              |   0.0852  |   2.82 | 0.00514 |     4.33 |  6.9  |                   0.25 |              0.0496 |           6.14 | +0.053 [+0.053; +0.054] | 1.46 (important)  |
| retry p=0.5               |   0.0699  |   2.9  | 0.00524 |     4.41 |  7.01 |                   0.5  |              0.134  |          11    | +0.129 [+0.128; +0.131] | 3.49 (important)  |
| retry p=0.75              |   0.0471  |   3.04 | 0.00592 |     4.63 |  7.24 |                   0.75 |              0.322  |          18.7  | +0.268 [+0.265; +0.270] | 6.75 (important)  |
| retry p=0.9               |   0.0249  |   3.23 | 0.00897 |     5.14 |  7.65 |                   0.9  |              0.63   |          29.7  | +0.459 [+0.453; +0.466] | 8.78 (important)  |
| retry p=1.0               |   0       |   3.59 | 0.022   |     6.91 |  8.61 |                   1    |              1.29   |          45.9  | +0.821 [+0.800; +0.842] | 7.16 (important)  |
| overflow p=0.1            |   0.0949  |   2.78 | 0.00504 |     4.29 |  6.85 |                   0.1  |              0      |           2.93 | +0.012 [+0.011; +0.012] | 0.33 (faible)     |
| overflow p=0.25           |   0.0908  |   2.8  | 0.00509 |     4.3  |  6.87 |                   0.25 |              0      |           4.89 | +0.032 [+0.031; +0.032] | 0.87 (important)  |
| overflow p=0.5            |   0.081   |   2.85 | 0.00519 |     4.31 |  6.92 |                   0.5  |              0      |           8.93 | +0.079 [+0.078; +0.080] | 2.14 (important)  |
| overflow p=0.75           |   0.061   |   2.95 | 0.00545 |     4.36 |  7.03 |                   0.75 |              0      |          16.1  | +0.181 [+0.179; +0.183] | 4.79 (important)  |
| overflow p=0.9            |   0.0352  |   3.13 | 0.00771 |     4.5  |  7.25 |                   0.9  |              0      |          26.7  | +0.361 [+0.356; +0.366] | 7.70 (important)  |
| overflow p=1.0            |   0       |   3.57 | 0.0221  |     5.23 |  7.97 |                   1    |              0      |          45.9  | +0.802 [+0.781; +0.823] | 6.98 (important)  |
| overflow p=1 stockage=5   |   0.0394  |   3.04 | 0.00552 |     4.37 |  7.12 |                   1    |              0      |           5    | +0.267 [+0.265; +0.269] | 7.01 (important)  |
| overflow p=1 stockage=20  |   0.00487 |   3.41 | 0.0106  |     4.73 |  7.58 |                   1    |              0      |          20    | +0.639 [+0.630; +0.647] | 10.74 (important) |
| overflow p=1 stockage=100 |   0       |   3.57 | 0.0221  |     5.23 |  7.97 |                   1    |              0      |          45.9  | +0.802 [+0.781; +0.823] | 6.98 (important)  |
| retry p=1 délai=0.05      |   0       |   3.57 | 0.0222  |     6.37 |  8.39 |                   1    |             11.8    |          46    | +0.803 [+0.782; +0.824] | 6.95 (important)  |
| retry p=1 délai=2.0       |   0       |   3.83 | 0.0238  |    10.3  |  9.99 |                   1    |              0.461  |          47.7  | +1.064 [+1.042; +1.087] | 8.62 (important)  |
| overflow p=1 sans coût IO |   0       |   3.52 | 0.0221  |     5.23 |  7.92 |                   1    |              0      |          45.9  | +0.752 [+0.731; +0.773] | 6.54 (important)  |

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

|   λ |   P_blank sans |   E[T] sans |   P_blank retry |   E[T] retry |   P_blank overflow |   E[T] overflow |   stockage max overflow |   re-tentatives/job retry |
|----:|---------------:|------------:|----------------:|-------------:|-------------------:|----------------:|------------------------:|--------------------------:|
| 6   |         0.0502 |        2.42 |               0 |         2.63 |                  0 |            2.62 |                    19   |                     0.225 |
| 7   |         0.083  |        2.63 |               0 |         3.14 |                  0 |            3.12 |                    33.5 |                     0.711 |
| 7.5 |         0.0969 |        2.77 |               0 |         3.58 |                  0 |            3.56 |                    45.5 |                     1.27  |
| 7.8 |         0.103  |        2.85 |               0 |         3.93 |                  0 |            3.91 |                    54.1 |                     1.77  |
| 8.2 |         0.109  |        2.96 |               0 |         4.59 |                  0 |            4.56 |                    68.8 |                     2.81  |
| 9   |         0.113  |        3.15 |               0 |         7.19 |                  0 |            7.16 |                   116   |                     7.56  |

**Avantages d'un back-up aléatoire.** La charge d'écriture est réduite d'un facteur p, le surcoût de latence aussi (+0,08 min à p = 0,5 en overflow, contre +0,80 à p = 1), et la variance reste celle du système sans back-up. Le compromis est réglable : p permet de choisir un point du front de Pareto (pages blanches, p95, IO). Enfin, cela évite l'effet d'avalanche des retries quand le front sature.

![Front de Pareto des stratégies (P_blank, p95, coût IO).](figures/case1_q3_pareto.png){width=70%}

**Temps de séjour moyen et variance empirique dans ce modèle** (IC de Student sur la moyenne des variances par réplication, et IC bootstrap percentile) :

| stratégie                            |   E[T] (min) | IC95 E[T]      |   Var(T) (min²) | IC95 Student Var   | IC95 bootstrap Var   |   écart-type (min) |
|:-------------------------------------|-------------:|:---------------|----------------:|:-------------------|:---------------------|-------------------:|
| sans back-up                         |        2.769 | [2.764; 2.774] |           4.291 | [4.278; 4.304]     | [4.279; 4.304]       |              2.072 |
| retry p=1.0                          |        3.59  | [3.568; 3.612] |           6.907 | [6.735; 7.079]     | [6.744; 7.081]       |              2.628 |
| overflow p=1.0                       |        3.571 | [3.549; 3.593] |           5.235 | [5.164; 5.306]     | [5.168; 5.307]       |              2.288 |
| retry p=0.5                          |        2.899 | [2.894; 2.904] |           4.408 | [4.395; 4.421]     | [4.395; 4.421]       |              2.1   |
| overflow p=0.5                       |        2.848 | [2.843; 2.853] |           4.311 | [4.298; 4.324]     | [4.298; 4.323]       |              2.076 |
| théorie Jackson files infinies λ=7.5 |        5.46  | nan            |          11.71  | nan                | nan                  |              3.422 |
| théorie Jackson files infinies λ=6.0 |        2.602 | nan            |           4.342 | nan                | nan                  |              2.084 |

En comparaison, la variance exacte du tandem de Jackson sans back-up et à files infinies est Var(T) = Var(T1) + Var(T2) = 4,34 à λ = 6 (T1 et T2 sont indépendants par réversibilité, ce que nous vérifions empiriquement : corr(T1, T2) = 0,006). À la pointe λ = 7,5, elle vaut 11,7. Les files finies *réduisent* la variance (4,29) en éliminant les longues attentes, au prix des pertes. Le back-up systématique la ramène vers celle d'un système sans perte (5,2 à 6,9), sans atteindre la valeur du tandem infini, car k_s borne toujours l'amont.

**Recommandation Q3.** Back-up **overflow systématique**, avec un stockage dimensionné à au moins 50 résultats en pointe, plus des buffers dimensionnés (§5.2) et un front renforcé. Le **retry** est à éviter : il est plus variable, il interroge le front en boucle et il perd l'ordre FIFO. Le **back-up aléatoire** (p ≈ 0,5 à 0,75) est un bon compromis si l'IO est coûteux.

# 6. Cas 2 — Channels and dams (Atelier C)

## 6.1 Q1 : deux populations en FIFO

| métrique                       |   moyenne |   ± IC95 |
|:-------------------------------|----------:|---------:|
| E[T] ING                       |     2.53  | 0.047    |
| E[T] PREPA                     |     8.47  | 0.0647   |
| E[T] global                    |     3.07  | 0.0491   |
| p90 ING                        |     5.46  | 0.136    |
| p90 PREPA                      |    17.9   | 0.13     |
| attente W ING                  |     1.08  | 0.0453   |
| attente W PREPA                |     1.07  | 0.0473   |
| ralentissement E[T]/E[S] ING   |     2.52  | 0.0464   |
| ralentissement E[T]/E[S] PREPA |     1.21  | 0.00647  |
| Jain sur T                     |     0.773 | 0.00254  |
| Jain sur W                     |     0.999 | 0.000135 |
| utilisation exécution          |     0.852 | 0.00211  |
| utilisation front              |     0.688 | 0.00125  |

![Gauche : avec FIFO, les deux populations ont la même attente, mais des séjours très différents. Centre : à charge constante, l'attente croît avec la variabilité du service (approximation d'Allen-Cunneen). Droite : le ralentissement des ING croît avec la durée des jobs PREPA.](figures/case2_q1_populations.png){width=100%}

| système                               |   attente station 1 W (min) |   ± IC95 |   théorie |   C_s² |
|:--------------------------------------|----------------------------:|---------:|----------:|-------:|
| homogène M/M/10 (simulé)              |                       0.552 |   0.0141 |     0.546 |   1    |
| mélange ING+PREPA FIFO (simulé)       |                       1.08  |   0.0454 |     1.23  |   3.49 |
| différence (Welch) mélange − homogène |                       0.525 |   0.0475 |     0.68  | nan    |

**Lecture.** Avec FIFO, l'attente W est la même pour tous (Gini(W) ≈ 0). Mais le mélange de services courts et longs (C_s² = 3,5) **double** l'attente par rapport à un système homogène de même charge (+0,52 min, IC de Welch [0,48 ; 0,57]). C'est l'effet Pollaczek-Khinchine, et le cas M/H2/1 est validé exactement au §4.3. Ce sont les ING qui en paient le prix relatif : leur séjour vaut 2,5 fois leur temps de service, contre 1,2 fois pour les PREPA. Le phénomène observé dans l'énoncé (« certaines populations ont des temps d'attente plus élevés ») est ainsi reproduit en attente *relative*. L'approximation d'Allen-Cunneen surestime l'effet quand C_s² est grand, ce qui est une limite connue des approximations M/G/c.

|   part de la charge PREPA |   E[T] ING |   E[T] PREPA |   attente W |   ± IC95 W |   C_s² du mélange |
|--------------------------:|-----------:|-------------:|------------:|-----------:|------------------:|
|                      0.2  |       2.84 |         8.73 |        0.67 |     0.0237 |              2.65 |
|                      0.41 |       2.53 |         8.48 |        1.08 |     0.0454 |              3.49 |
|                      0.6  |       2.81 |         8.79 |        1.53 |     0.0735 |              3.47 |
|                      0.8  |       3.25 |         9.25 |        2.05 |     0.117  |              2.65 |

## 6.2 Q2 : barrage t_b fermé / t_b/2 ouvert pour les ING

![Temps de séjour ING et PREPA, et refus ING, en fonction de t_b. Bande grise : FIFO sans barrage (IC 95 %).](figures/case2_q2_barrage.png){width=100%}

![Mode rétention, t_b = 30 : la rafale de tags ING libérée à chaque ouverture (« le barrage qui se vide »).](figures/case2_q2_dynamique.png){width=100%}

| scénario          | E[T] ING      | E[T] PREPA   | E[T] global (livrés)   | p90 ING      | p90 PREPA    | refus ING       | Jain(W)         |
|:------------------|:--------------|:-------------|:-----------------------|:-------------|:-------------|:----------------|:----------------|
| FIFO sans barrage | 2.53 ± 0.047  | 8.47 ± 0.065 | 3.07 ± 0.049           | 5.46 ± 0.14  | 17.9 ± 0.13  | 0 ± 0           | 0.999 ± 0.00013 |
| loss t_b=5        | 1.34 ± 0.0047 | 7.25 ± 0.028 | 2.7 ± 0.01             | 2.75 ± 0.011 | 16.3 ± 0.08  | 0.667 ± 0.00053 | 0.931 ± 0.0051  |
| loss t_b=10       | 1.48 ± 0.0064 | 7.29 ± 0.028 | 2.83 ± 0.011           | 3.03 ± 0.015 | 16.4 ± 0.082 | 0.666 ± 0.00053 | 0.887 ± 0.0046  |
| loss t_b=20       | 1.66 ± 0.0096 | 7.34 ± 0.028 | 2.97 ± 0.013           | 3.37 ± 0.023 | 16.4 ± 0.08  | 0.666 ± 0.0005  | 0.851 ± 0.0047  |
| loss t_b=30       | 1.77 ± 0.014  | 7.37 ± 0.029 | 3.06 ± 0.017           | 3.6 ± 0.036  | 16.4 ± 0.08  | 0.666 ± 0.00057 | 0.837 ± 0.0042  |
| loss t_b=60       | 1.97 ± 0.024  | 7.42 ± 0.032 | 3.23 ± 0.024           | 4.05 ± 0.063 | 16.5 ± 0.085 | 0.667 ± 0.00059 | 0.82 ± 0.0041   |
| loss t_b=120      | 2.14 ± 0.037  | 7.47 ± 0.033 | 3.38 ± 0.035           | 4.49 ± 0.1   | 16.6 ± 0.086 | 0.667 ± 0.00058 | 0.81 ± 0.004    |
| hold t_b=5        | 5.68 ± 0.048  | 9.52 ± 0.067 | 6.03 ± 0.05            | 8.72 ± 0.13  | 19.1 ± 0.14  | 0 ± 0           | 0.899 ± 0.0029  |
| hold t_b=10       | 9.52 ± 0.05   | 10.9 ± 0.071 | 9.64 ± 0.052           | 12.8 ± 0.12  | 20.9 ± 0.13  | 0 ± 0           | 0.862 ± 0.0025  |
| hold t_b=20       | 16.9 ± 0.053  | 13.3 ± 0.075 | 16.6 ± 0.054           | 21.5 ± 0.089 | 24.1 ± 0.15  | 0 ± 0           | 0.829 ± 0.0019  |
| hold t_b=30       | 24.1 ± 0.057  | 15.6 ± 0.085 | 23.3 ± 0.058           | 30.5 ± 0.062 | 28 ± 0.14    | 0 ± 0           | 0.816 ± 0.0018  |
| hold t_b=60       | 45.6 ± 0.081  | 23.3 ± 0.12  | 43.5 ± 0.081           | 58.6 ± 0.056 | 43 ± 0.14    | 0 ± 0           | 0.812 ± 0.0017  |
| hold t_b=120      | 88.9 ± 0.13   | 39.5 ± 0.2   | 84.4 ± 0.13            | 115 ± 0.085  | 76.3 ± 0.2   | 0 ± 0           | 0.818 ± 0.0016  |

Différences appariées (CRN) par rapport à FIFO, avec le d de Cohen :

| scénario    | métrique             |   Δ vs FIFO |   IC95 bas |   IC95 haut | significatif   |   d Cohen | effet       |
|:------------|:---------------------|------------:|-----------:|------------:|:---------------|----------:|:------------|
| loss t_b=5  | E[T] ING             |     -1.19   |    -1.23   |     -1.15   | oui            |    -4.97  | important   |
| loss t_b=5  | E[T] PREPA           |     -1.23   |    -1.27   |     -1.18   | oui            |    -3.44  | important   |
| loss t_b=5  | E[T] global (livrés) |     -0.366  |    -0.408  |     -0.325  | oui            |    -1.44  | important   |
| loss t_b=5  | p90 ING              |     -2.71   |    -2.84   |     -2.58   | oui            |    -3.91  | important   |
| loss t_b=5  | p90 PREPA            |     -1.57   |    -1.67   |     -1.48   | oui            |    -2.04  | important   |
| loss t_b=30 | E[T] ING             |     -0.761  |    -0.801  |     -0.72   | oui            |    -3.05  | important   |
| loss t_b=30 | E[T] PREPA           |     -1.11   |    -1.15   |     -1.06   | oui            |    -3.08  | important   |
| loss t_b=30 | E[T] global (livrés) |     -0.0087 |    -0.0472 |      0.0298 | non            |    -0.033 | négligeable |
| loss t_b=30 | p90 ING              |     -1.87   |    -1.99   |     -1.74   | oui            |    -2.61  | important   |
| loss t_b=30 | p90 PREPA            |     -1.44   |    -1.52   |     -1.35   | oui            |    -1.86  | important   |
| hold t_b=5  | E[T] ING             |      3.15   |     3.14   |      3.16   | oui            |     9.25  | important   |
| hold t_b=5  | E[T] PREPA           |      1.05   |     1.04   |      1.06   | oui            |     2.21  | important   |
| hold t_b=5  | E[T] global (livrés) |      2.96   |     2.95   |      2.97   | oui            |     8.34  | important   |
| hold t_b=5  | p90 ING              |      3.26   |     3.23   |      3.28   | oui            |     3.39  | important   |
| hold t_b=5  | p90 PREPA            |      1.2    |     1.16   |      1.24   | oui            |     1.26  | important   |
| hold t_b=30 | E[T] ING             |     21.6    |    21.5    |     21.6    | oui            |    57.5   | important   |
| hold t_b=30 | E[T] PREPA           |      7.12   |     7.07   |      7.16   | oui            |    13.1   | important   |
| hold t_b=30 | E[T] global (livrés) |     20.2    |    20.2    |     20.3    | oui            |    52.7   | important   |
| hold t_b=30 | p90 ING              |     25      |    25      |     25.1    | oui            |    33     | important   |
| hold t_b=30 | p90 PREPA            |     10.1    |    10      |     10.2    | oui            |    10.4   | important   |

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

| candidat                |   E[T] ING |   E[T] PREPA |   E[T] par tag |   p90 PREPA |   refus |   Gini(ralentissement) |   coût K | admissible   | Pareto   |   score étudiants |   score équité pédagogique |   score infra (coût) |
|:------------------------|-----------:|-------------:|---------------:|------------:|--------:|-----------------------:|---------:|:-------------|:---------|------------------:|---------------------------:|---------------------:|
| FIFO (référence)        |       2.53 |         8.47 |           3.07 |        17.9 |   0     |                 0.174  |       10 | oui          | oui      |             0.375 |                      0.467 |                0.239 |
| barrage loss t_b=5      |       1.34 |         7.25 |           2.7  |        16.3 |   0.606 |                 0.0632 |       10 | non          | non      |           nan     |                    nan     |              nan     |
| barrage hold t_b=5      |       5.68 |         9.52 |           6.03 |        19.1 |   0     |                 0.306  |       10 | oui          | non      |           nan     |                    nan     |              nan     |
| priorité ING (cμ)       |       1.82 |         9.72 |           2.54 |        20.7 |   0     |                 0.0672 |       10 | oui          | oui      |             0.359 |                      0.276 |                0.238 |
| priorité PREPA          |       3.18 |         7.52 |           3.57 |        16.6 |   0     |                 0.242  |       10 | oui          | oui      |             0.4   |                      0.6   |                0.25  |
| round-robin ING/PREPA   |       3.16 |         7.55 |           3.56 |        16.6 |   0     |                 0.24   |       10 | oui          | oui      |             0.399 |                      0.596 |                0.25  |
| vieillissement Δ=0.5    |       2.46 |         8.62 |           3.02 |        18.1 |   0     |                 0.164  |       10 | oui          | oui      |             0.378 |                      0.453 |                0.242 |
| vieillissement Δ=1      |       2.4  |         8.75 |           2.98 |        18.2 |   0     |                 0.156  |       10 | oui          | oui      |             0.379 |                      0.439 |                0.244 |
| vieillissement Δ=2      |       2.3  |         8.94 |           2.9  |        18.5 |   0     |                 0.141  |       10 | oui          | oui      |             0.379 |                      0.414 |                0.245 |
| vieillissement Δ=5      |       2.09 |         9.31 |           2.74 |        19.2 |   0     |                 0.109  |       10 | oui          | oui      |             0.375 |                      0.357 |                0.244 |
| vieillissement Δ=10     |       1.92 |         9.57 |           2.62 |        20   |   0     |                 0.0833 |       10 | oui          | oui      |             0.366 |                      0.308 |                0.241 |
| vieillissement Δ=20     |       1.83 |         9.7  |           2.55 |        20.7 |   0     |                 0.0692 |       10 | oui          | oui      |             0.36  |                      0.279 |                0.238 |
| dédiés 6+4              |       1.99 |        18    |           3.46 |        38   |   0     |                 0.0586 |       10 | non          | non      |           nan     |                    nan     |              nan     |
| dédiés 6+6 (K=12)       |       1.99 |         7.87 |           2.53 |        17.2 |   0     |                 0.139  |       12 | oui          | non      |           nan     |                    nan     |              nan     |
| dédiés 7+5 (K=12)       |       1.56 |         9.12 |           2.25 |        19.5 |   0     |                 0.0459 |       12 | oui          | oui      |             0.32  |                      0.247 |                0.647 |
| dédiés 8+4 (K=12)       |       1.46 |        18    |           2.97 |        37.9 |   0     |                 0.125  |       12 | non          | non      |           nan     |                    nan     |              nan     |
| SJF oracle              |       1.65 |         8.7  |           2.29 |        19.4 |   0     |                 0.0699 |       10 | non          | non      |           nan     |                    nan     |              nan     |
| FIFO K=11               |       1.79 |         7.76 |           2.33 |        16.9 |   0     |                 0.117  |       11 | oui          | oui      |             0.162 |                      0.244 |                0.318 |
| FIFO K=12               |       1.55 |         7.54 |           2.1  |        16.6 |   0     |                 0.0903 |       12 | oui          | oui      |             0.125 |                      0.192 |                0.513 |
| vieillissement Δ=5 K=11 |       1.63 |         8.1  |           2.22 |        17.4 |   0     |                 0.0839 |       11 | oui          | oui      |             0.162 |                      0.189 |                0.322 |

| candidat                |   budget libre — équité = Gini(ralentissement) |   budget libre — équité = Gini(W) |   budget constant K=10 — équité = Gini(ralentissement) |   budget constant K=10 — équité = Gini(W) |
|:------------------------|-----------------------------------------------:|----------------------------------:|-------------------------------------------------------:|------------------------------------------:|
| priorité ING (cμ)       |                                          0.319 |                             0.049 |                                                  0.742 |                                     0.189 |
| FIFO K=12               |                                          0.293 |                             0.332 |                                                  0.000 |                                     0.000 |
| vieillissement Δ=5 K=11 |                                          0.153 |                             0.012 |                                                  0.000 |                                     0.000 |
| priorité PREPA          |                                          0.116 |                             0.062 |                                                  0.246 |                                     0.122 |
| dédiés 7+5 (K=12)       |                                          0.069 |                             0.000 |                                                  0.000 |                                     0.000 |
| FIFO K=11               |                                          0.049 |                             0.282 |                                                  0.000 |                                     0.000 |
| FIFO (référence)        |                                          0.002 |                             0.254 |                                                  0.011 |                                     0.661 |
| round-robin ING/PREPA   |                                          0.000 |                             0.009 |                                                  0.001 |                                     0.027 |

![Robustesse du classement aux poids et à la définition de l'équité.](figures/case2_proposal_poids.png){width=85%}

**Analyse.**

1. **À budget constant (K = 10)**, le front de Pareto est un continuum. À un bout, la priorité PREPA (ou le round-robin, équivalent ici) ; à l'autre, la **priorité ING**, qui réduit E[T] par tag de 3,07 à 2,54 min (−17 %) et E[T] ING de 28 %, au prix de +15 % pour les PREPA. Le vieillissement parcourt ce front continûment.
2. **Le classement dépend de la définition de l'équité.** Avec l'équité relative (ralentissement), la priorité ING gagne 74 % des jeux de poids. Avec l'équité en attente absolue (Gini(W), définition du CM), FIFO gagne 66 %. C'est un choix de valeurs, que l'équipe pédagogique doit trancher : nous le présentons explicitement.
3. **Les serveurs dédiés sont un contre-exemple instructif.** La partition 6+4 perd la mutualisation (E[T] PREPA = 18 min, inadmissible). Même avec 12 serveurs, la meilleure partition (6+6) est dominée par FIFO K=12.
4. **Un serveur de plus, bien utilisé** : « vieillissement Δ=5, K=11 » domine FIFO K=10 sur E[T] ING (−36 %), E[T] PREPA (−4 %) et l'équité relative.

**Recommandation (cas 2).** Nous recommandons la **priorité aux ING avec vieillissement**, Δ ≈ 5 à 10 min. Elle conserve l'essentiel du gain de la règle cμ et garantit qu'un PREPA ne voit jamais un ING arrivé plus de Δ minutes après lui passer devant. Si le budget le permet, ajouter **un serveur** (K = 11). La robustesse est testée au §7.2 : en pointe, la priorité stricte affame les PREPA, alors que le vieillissement + K = 11 tient.

# 7. Analyse multicritère, robustesse et recommandations

## 7.1 Lois non exponentielles

| loi d'exécution   |   E[T] |   ± IC95 |   attente exécution |   Allen-Cunneen Wq·(1+cv²)/2 |   p95(T) |   Var(T) |   écart E[T] à Jackson (%) |
|:------------------|-------:|---------:|--------------------:|-----------------------------:|---------:|---------:|---------------------------:|
| exp cv=1          |   2.6  |  0.00638 |              0.104  |                       0.102  |     6.7  |    4.35  |                      0.101 |
| det cv=0          |   2.52 |  0.00442 |              0.059  |                       0.0511 |     3.54 |    0.265 |                     -3.02  |
| lognorm cv=0.5    |   2.54 |  0.00473 |              0.0697 |                       0.0639 |     4.66 |    1.28  |                     -2.21  |
| lognorm cv=2      |   2.69 |  0.0138  |              0.172  |                       0.256  |     8.08 |   16.6   |                      3.43  |
| lognorm cv=3      |   2.81 |  0.0277  |              0.267  |                       0.511  |     8.97 |   36.8   |                      8.14  |

L'hypothèse exponentielle (H3) influence peu E[T] (de −3 % à +8 % pour cv de 0 à 3), parce que l'attente ne pèse que 4 % du séjour à ρ1 = 0,75. En revanche, elle influence beaucoup la variance et les quantiles (p95 de 3,5 à 9,0 min). Les recommandations fondées sur E[T] sont robustes. Celles fondées sur le p90 doivent être recalibrées dès que l'interview infra fournira la vraie distribution des durées.

## 7.2 Scénarios terrain (S1 à S4) et rush deadline

![Rush deadline (λ ×1,5 pendant 1 h) : la configuration actuelle « paraît » rapide parce qu'elle perd 11 % des résultats et refuse 12 % des tags. La configuration recommandée ne perd rien, et le renforcement du front ramène E[T] sous 5 min.](figures/robustesse_rush.png){width=100%}

| configuration                         |   E[T] pendant le rush |   ± IC95 |   P_blank rush |   P_err rush |   P(T > 15 min) rush |
|:--------------------------------------|-----------------------:|---------:|---------------:|-------------:|---------------------:|
| actuelle (k_s=10, k_f=5)              |                   3.15 |   0.0446 |          0.109 |       0.12   |             0.000801 |
| recommandée (k_s=26, k_f=53, back-up) |                   6.03 |   0.217  |          0     |       0.0816 |             0.00656  |
| recommandée + front ×1,5              |                   4.33 |   0.102  |          0     |       0.0816 |             0.0019   |

| scénario                        | configuration                           |   E[T] |   ± IC95 |   p90(T) |   P(T>15) |    P_err |   P_blank |    U2 |   stockage max |
|:--------------------------------|:----------------------------------------|-------:|---------:|---------:|----------:|---------:|----------:|------:|---------------:|
| S1 calme (λ=3)                  | actuelle (k_s=10, k_f=5)                |   2.2  |  0.00416 |     4.82 |  0.000595 | 0        |   0.00177 | 0.374 |            0   |
| S1 calme (λ=3)                  | recommandée (k_s=26, k_f=53, back-up)   |   2.25 |  0.00416 |     4.87 |  0.000628 | 0        |   0       | 0.375 |            0   |
| S1 calme (λ=3)                  | recommandée + front ×1,5                |   2.16 |  0.00408 |     4.77 |  0.000585 | 0        |   0       | 0.25  |            0   |
| S2' pointe stationnaire (λ=7,5) | actuelle (k_s=10, k_f=5)                |   2.77 |  0.00734 |     5.45 |  0.000832 | 0.0374   |   0.0969  | 0.812 |            0   |
| S2' pointe stationnaire (λ=7,5) | recommandée (k_s=26, k_f=53, back-up)   |   4.57 |  0.0604  |     8.11 |  0.00394  | 0.00983  |   0       | 0.929 |           15.2 |
| S2' pointe stationnaire (λ=7,5) | recommandée + front ×1,5                |   3.14 |  0.0202  |     6.03 |  0.0011   | 0.00983  |   0       | 0.619 |            0   |
| S4 croissance ×1,5 (λ=9)        | actuelle (k_s=10, k_f=5)                |   3.15 |  0.00692 |     5.84 |  0.00101  | 0.133    |   0.113   | 0.848 |            0   |
| S4 croissance ×1,5 (λ=9)        | recommandée (k_s=26, k_f=53, back-up)   |  16    |  1.07    |    25    |  0.466    | 0.114    |   0.00122 | 0.993 |          152   |
| S4 croissance ×1,5 (λ=9)        | recommandée + front ×1,5                |   4.67 |  0.017   |     7.49 |  0.00232  | 0.114    |   0       | 0.665 |            0   |
| S4 croissance ×2 (λ=12)         | actuelle (k_s=10, k_f=5)                |   3.51 |  0.0053  |     6.17 |  0.00121  | 0.334    |   0.0942  | 0.857 |            0   |
| S4 croissance ×2 (λ=12)         | recommandée (k_s=26, k_f=53, back-up)   |  18.1  |  1.09    |    27.8  |  0.554    | 0.334    |   0.00161 | 0.994 |          166   |
| S4 croissance ×2 (λ=12)         | recommandée + front ×1,5                |   5.31 |  0.00769 |     8.02 |  0.00303  | 0.334    |   0       | 0.666 |            0   |
| S4 croissance ×2 (λ=12)         | K=32, front ×2, k_s=26, k_f=53, back-up |   2.32 |  0.0037  |     4.95 |  0.000642 | 1.82e-05 |   0       | 0.75  |            0   |

| scénario                            | politique                |   E[T] ING |   ± ING |   E[T] PREPA |   ± PREPA |   p90 PREPA |   Gini(ralentissement) |
|:------------------------------------|:-------------------------|-----------:|--------:|-------------:|----------:|------------:|-----------------------:|
| Atelier C nominal (ρ1=0,85)         | FIFO                     |       2.53 | 0.047   |         8.47 |    0.0647 |        17.9 |                 0.174  |
| Atelier C nominal (ρ1=0,85)         | priorité ING             |       1.82 | 0.0102  |         9.72 |    0.114  |        20.7 |                 0.0672 |
| Atelier C nominal (ρ1=0,85)         | vieillissement Δ=10      |       1.92 | 0.0231  |         9.57 |    0.0965 |        20   |                 0.0833 |
| Atelier C nominal (ρ1=0,85)         | vieillissement Δ=5, K=11 |       1.63 | 0.00936 |         8.1  |    0.0436 |        17.4 |                 0.0839 |
| Atelier C nominal (ρ1=0,85)         | FIFO K=11                |       1.79 | 0.0154  |         7.76 |    0.0357 |        16.9 |                 0.117  |
| Atelier C pointe ING ×1,2 (ρ1=0,95) | FIFO                     |       7.27 | 0.535   |        13.1  |    0.542  |        25.2 |                 0.286  |
| Atelier C pointe ING ×1,2 (ρ1=0,95) | priorité ING             |       2.64 | 0.0232  |        21.2  |    1.35   |        44.5 |                 0.0448 |
| Atelier C pointe ING ×1,2 (ρ1=0,95) | vieillissement Δ=10      |       5.33 | 0.489   |        16.8  |    0.615  |        30.6 |                 0.171  |
| Atelier C pointe ING ×1,2 (ρ1=0,95) | vieillissement Δ=5, K=11 |       2.36 | 0.0319  |         9.64 |    0.0802 |        19.5 |                 0.131  |
| Atelier C pointe ING ×1,2 (ρ1=0,95) | FIFO K=11                |       2.8  | 0.0439  |         8.71 |    0.06   |        18.1 |                 0.191  |

## 7.3 Rétroaction humaine : le re-tag des impatients

| scénario     | configuration             |    E[T] |    ± IC95 |   p90(T) |     U1 |     U2 |   doublons re-tag / tag |
|:-------------|:--------------------------|--------:|----------:|---------:|-------:|-------:|------------------------:|
| re-tag λ=6.0 | sans re-tag               |   2.602 |  0.008239 |    5.31  | 0.7503 | 0.7502 |                0        |
| re-tag λ=6.0 | re-tag p=0,5 après 10 min |   2.618 |  0.008862 |    5.333 | 0.754  | 0.7539 |                0.004904 |
| re-tag λ=6.0 | re-tag p=0,5 après 5 min  | 131.1   | 13.18     |  252.1   | 0.9541 | 0.9477 |                0.4003   |
| re-tag λ=7.5 | sans re-tag               |   5.544 |  0.1577   |   10.23  | 0.9381 | 0.938  |                0        |
| re-tag λ=7.5 | re-tag p=0,5 après 10 min | 575.9   | 16.58     | 1021     | 0.9985 | 0.9922 |                0.4866   |
| re-tag λ=7.5 | re-tag p=0,5 après 5 min  | 678.1   |  4.728    | 1125     | 1      | 0.9941 |                0.5004   |
| re-tag λ=7.8 | sans re-tag               |  11.33  |  0.7456   |   19.25  | 0.9753 | 0.9746 |                0        |
| re-tag λ=7.8 | re-tag p=0,5 après 10 min | 723.3   |  8.792    | 1231     | 0.9999 | 0.994  |                0.4996   |
| re-tag λ=7.8 | re-tag p=0,5 après 5 min  | 774.2   |  4.638    | 1281     | 1      | 0.9941 |                0.5003   |

|   λ |   patience (min) |   ΔE[T] (min) | IC95               |   d Cohen |   charge ajoutée (doublons/tag) |
|----:|-----------------:|--------------:|:-------------------|----------:|--------------------------------:|
| 6   |               10 |         0.016 | [0.015; 0.017]     |      0.37 |                          0.0049 |
| 6   |                5 |       129     | [115.363; 141.710] |      2.74 |                          0.4    |
| 7.5 |               10 |       570     | [553.823; 586.875] |      9.65 |                          0.487  |
| 7.5 |                5 |       673     | [667.986; 677.221] |     39.9  |                          0.5    |
| 7.8 |               10 |       712     | [703.437; 720.434] |     22.6  |                          0.5    |
| 7.8 |                5 |       763     | [758.703; 766.974] |     45.6  |                          0.5    |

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
