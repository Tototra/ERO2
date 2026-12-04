# CM « Simulation, benchmarking et démarche statistique » — notes détaillées

> Source : amphi ERO2 du 2 novembre 2026 (« 9-AMPH.pdf », 51 slides, section 5 du Moodle
> « Simuler et analyser – une démarche d'ingénieur »). **C'est LE cours qui dit ce que le prof attend
> de l'analyse.** La slide 2 est explicite : *les rapports des années précédentes montraient des
> lacunes sur la démarche de simulation et de benchmarking, et un manque d'analyse qualitative des
> données de simulation : pas de mobilisation des savoirs du domaine des statistiques.*

## 1. Le contre-exemple d'ouverture (à ne PAS reproduire)

Comparer File I = M/M/1 (λ=5, μ=6) et File II = M/M/2 (λ=5, μ=3).
- Une simulation : temps de séjour 0,866854 (I) vs 0,94422 (II) → « I est meilleure ».
- On change le seed à 90 : 1,336711 (I) vs 0,976203 (II) → conclusion inverse !

Ce qui n'allait pas :
1. La comparaison n'est pas faite sur les mêmes données.
2. Des variations entre les exécutions.
3. Que veut dire « meilleure » dans ce contexte ?

(Théorie : T_I = 1/(μ−λ) = 1,000 ; T_II (M/M/2, μ=3) = 12/11 ≈ 1,091 (π_0 = 1/11, Erlang C ≈ 0,758).
En réalité, en temps de séjour moyen, **la file I est meilleure** ; les deux runs isolés ne permettaient
pas de le savoir. C'est un excellent test de validation pour le simulateur, cf. `THEORIE_FILES_ATTENTE.md`.)

## 2. C'est quoi une bonne simulation ? (propriétés)

- **Vérification et validation**
  - le modèle mathématique/informatique/algorithmique est correctement implémenté ;
  - validation théorique : le modèle se comporte conformément aux lois mathématiques connues ;
  - validation empirique : les résultats du modèle « reproduisent » les données collectées.
- **Capacité à simuler plusieurs scénarios** : modifier variables d'entrée, conditions initiales, contraintes, hypothèses.
- **Transparence et traçabilité** : données, hypothèses, paramètres, versions du modèle et résultats documentés et reproductibles.
- **Précision adaptée à l'objectif** : détail et précision suffisants pour la décision visée, sans complexité inutile.
- **Utilité opérationnelle pour les préconisations** : indicateurs interprétables, permettant de comparer les options, quantifier les compromis et aider à décider.

## 3. D'une simulation à une préconisation (schéma en 5 étapes)

1. **Données et connaissances** : observations et variables, données d'entrée, contraintes et hypothèses initiales.
2. **Modélisation et validation** : formalisation des mécanismes, choix des paramètres, vérification et confrontation au réel.
3. **Simulation et expérimentation** : construction de scénarios, variation des paramètres, simulations et tests de sensibilité.
4. **Analyse et interprétation** : comparaison des résultats, identification des facteurs clés, risques/incertitudes/arbitrages.
5. **Préconisations et décision** : actions recommandées, gains attendus et coûts, conditions de réussite et suivi.

→ Le rapport ET la soutenance doivent suivre explicitement ce schéma.

## 4. Comparer deux solutions

### Problème I — mêmes données : Common Random Numbers (CRN)
Utiliser les **mêmes données aléatoires** pour les scénarios comparés : mêmes temps d'inter-arrivées, voire mêmes temps de service selon les situations étudiées. (En pratique : un générateur `np.random.Generator` par flux — arrivées, service exécution, service front, back-up… — initialisé avec la même seed pour chaque scénario.)

### Problème II — variations entre exécutions : Monte-Carlo
Une réplication b produit une valeur W_b d'une métrique. B réplications → W_1,…,W_B.
Moyenne empirique : W̄_B = (1/B) Σ W_b.

Par le TCL : (W̄_B − μ_W)/(σ/√B) ≈ N(0,1) → IC 95 % : [W̄_B − 1,96·σ/√B ; W̄_B + 1,96·σ/√B].

σ inconnu → écart-type empirique sans biais S_W = sqrt( 1/(B−1) Σ (W_b − W̄_B)² ), et
T = (W̄_B − μ)/(S_W/√B) suit une **Student à B−1 ddl** :

**IC_95 = [ W̄_B − t_{0,975;B−1}·S_W/√B ; W̄_B + t_{0,975;B−1}·S_W/√B ]**

Quantiles t_{0,975;ν} : ν=1 : 12,706 · 2 : 4,303 · 3 : 3,182 · 4 : 2,776 · 5 : 2,571 · 10 : 2,228 · 15 : 2,131 · 20 : 2,086 · 25 : 2,060 · 30 : 2,042 · 40 : 2,021 · 60 : 2,000 · 100 : 1,984 · ∞ : 1,960.
- L'erreur standard de la moyenne est S_W/√B : multiplier B par 4 divise l'erreur par 2.
- À partir de B ≥ 30 l'approximation normale est plutôt bonne.

Interprétation : si W̄ = 1,02 et IC_95 = [0,96 ; 1,08] → 1,02 est l'estimation ; l'intervalle traduit l'incertitude statistique ; si l'on répétait l'expérience un grand nombre de fois, ~95 % des intervalles construits contiendraient la vraie moyenne.

**Combien de réplications ?** Choisir B pour que la demi-largeur de l'IC soit inférieure à une précision cible ε : B ≈ (t·S/ε)² (estimer S sur un pilote de ~30 réplications).

### Problème III — que veut dire « meilleure » ? Différence entre scénarios
Δ = μ_2 − μ_1, estimée par Δ̄ = W̄_2 − W̄_1 (métrique à minimiser). Si Δ > 0, I est meilleur ; si Δ < 0, II est meilleur. **Si l'IC de Δ exclut zéro → différence statistiquement significative.**

- **Cas 1 — réplications indépendantes (Welch)** : S(Δ) = sqrt((S_1² + S_2²)/B),
  IC_95 = [Δ̄ − t_{0,975;ν}·S(Δ) ; Δ̄ + t_{0,975;ν}·S(Δ)], avec ν = (B−1)(S_1²+S_2²)² / (S_1⁴+S_2⁴).
- **Cas 2 — réplications appariées avec CRN** : D_b = W_{2,b} − W_{1,b}, D̄ = moyenne, S_D = écart-type des D_b,
  IC_95 = [D̄ − t_{0,975;B−1}·S_D/√B ; D̄ + t_{0,975;B−1}·S_D/√B]. (Bien plus précis grâce à la corrélation positive induite par CRN.)

**Règle de décision basée sur zéro** : 0 ∈ IC_95(W̄_1 − W̄_2) ?
- Oui → aucune différence significative prouvée ; scénarios statistiquement équivalents.
- Non → différence statistiquement avérée, on peut décider.

Exemple (Δ = W_2 − W_1, positif favorise I) : A. [0,04 ; 0,14] → favorise I. B. [−0,03 ; 0,12] → incertitude trop grande au seuil 5 %. C. [−0,01 ; 0,01] → différence faible et précise ; pour conclure à une équivalence pratique, il faut **définir une marge d'équivalence à l'avance**.

### Taille d'effet : d de Cohen
« Même si la différence est statistiquement prouvée, est-elle assez grande pour avoir un impact concret sur le terrain ? »
d = (W̄_2 − W̄_1)/s_p, s_p = sqrt((S_1² + S_2²)/2).
|d| < 0,2 négligeable · 0,2–0,5 faible · 0,5–0,8 moyen · ≥ 0,8 important.
(Exemple du cours : A = 1,20 ± 0,20, B = 1,10 ± 0,25, 100 réplications chacun.)

## 5. Décision multicritère

Exemple : procédés A (12 min, 80 €, 2,0 %), B (15, 65, 2,5), C (10, 95, 1,2), D (16, 90, 3,0) — tout à minimiser.

- **Dominance de Pareto** : X domine Y si X est au moins aussi bon sur tous les critères et strictement meilleur sur au moins un. A domine D. **Frontière de Pareto** = solutions non dominées.
- **Choisir parmi les solutions de Pareto** : 1) pondération ; 2) seuils (contraintes : coût max, qualité min, délai max) ; 3) priorités lexicographiques.
- **Score pondéré** : normalisation min-max z_ij = (x_ij − x_j^min)/(x_j^max − x_j^min) pour un critère à minimiser (inverse pour un critère à maximiser), Score_i = Σ w_j z_ij, w_j ≥ 0, Σ w_j = 1. Score faible = préférable. Le classement peut changer avec les poids → **faire une analyse de sensibilité aux poids**.
- **Équité** (W_i = temps moyen d'attente de la population i) :
  - **Indice de Gini** G = Σ_i Σ_j |W_i − W_j| / (2 n² W̄) — G = 0 égalité parfaite, à minimiser.
  - **Indice de Jain** J = (Σ W_i)² / (n Σ W_i²) — J = 1 égalité parfaite, à maximiser.
  - On en choisit généralement un, pas nécessairement les deux.
- **Fonction objectif** : F(x) = min_x ( α·W(x) + β·C(x) + γ·I(x) ), W = performance, C = coût, I = indicateur d'équité.

## 6. À retenir (slide finale)

- Une seule simulation ne suffit généralement pas pour comparer des solutions stochastiques.
- L'intervalle de confiance quantifie l'incertitude sur une performance ou sur une différence.
- La significativité statistique ne dit pas si l'effet est important : la taille d'effet complète l'analyse.
- En multicritère, une solution peut être meilleure sur un aspect et moins bonne sur un autre.
- Une bonne recommandation dépend des objectifs, des contraintes et de la robustesse des résultats.
- **« Simuler, c'est expérimenter ; analyser, c'est décider. »**

---

## TD3 (« ERO2_TD3.pdf », 4 pages) — mise en pratique du CM ci-dessus

- Q1-1 : comparer File I M/M/1 (μ=6) et File II M/M/2 (μ=3), λ=5, **théoriquement** : temps de séjour, nombre moyen de clients, probabilité que tous les serveurs soient occupés, probabilité que le système soit vide. Formule donnée pour M/M/c : E(N) = π_0 (cρ)^c ρ / (c!(1−ρ)²) + cρ, ρ = λ/(cμ).
- Q1-2 : hôpital, scénario A (W̄=15,0 min, S=3,0, B=100) vs B (W̄=13,8, S=4,0, B=100) → IC de Welch de la différence (t ≈ 1,97), conclusion, puis est-ce significatif « sur le terrain » (Cohen).
- Q1-3 : 4 configurations serveurs Web (temps de réponse W ms ↓, coût C k€ ↓, indice de Jain J ↑) : C1 (120, 45, 0,95), C2 (150, 30, 0,80), C3 (110, 50, 0,90), C4 (130, 45, 0,92) → dominance de Pareto, frontière, sélection par seuils (C ≤ 48 k€, J ≥ 0,90), score pondéré (50 % temps, 30 % coût, 20 % équité).
- Q1-4 : « Audit du service Drive & Click-and-Collect » : 3 stratégies de files (S1 file unique M/M/3, S2 files multiples séparées, S3 file prioritaire Express + standard), B = 40 réplications de 8 h, métriques W (attente), S (séjour), C (coût/h), indice de Jain, avec IC 95 % → recommander.

→ **Le rapport du projet doit contenir exactement ce type d'analyse appliquée à la moulinette.**

## TD4 (« ERO2_TD_4_ennonce.pdf ») — files d'attente générales (CTMC)

- Forme de la matrice P(t) pour un processus de naissance et de mort ; générateur infinitésimal A.
- Plateforme : file centrale + 3 serveurs A, B, C hétérogènes (μ_A=5, μ_B=4, μ_C=6 req/s), capacité totale 6 requêtes, refus si plein ; répartiteur qui active en priorité les serveurs les plus rapides ; arrivées individuelles Poisson λ_1 = 3 et arrivées **groupées par lots de 2** Poisson λ_2 = 1 (lot accepté seulement si 2 places libres). Travail : CTMC, générateur, équations de la loi stationnaire, π ≈ (0,4496 ; 0,2937 ; 0,1499 ; 0,0590 ; 0,0260 ; 0,0109 ; 0,0039), analyse de congestion, refus individuels/lots, nombre moyen, débit de sortie ; évolution du trafic λ_1 = 4, λ_2 = 1,5.
→ Utile pour : modéliser des arrivées groupées (ex. un groupe qui tag en même temps), des serveurs hétérogènes, et résoudre numériquement πA = 0 pour valider un simulateur sur un cas non standard.
