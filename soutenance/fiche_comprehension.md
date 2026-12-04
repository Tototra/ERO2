# Fiche de compréhension : à maîtriser par tout le groupe avant la soutenance

## 1. Concepts et formules

| Notion | À savoir dire | Formule |
|---|---|---|
| Kendall A/S/c/K | M/M/K → M/M/1 au Q1 ; M/M/K/(K+k_s) au Q2 (k_s = places d'**attente**, H4) | — |
| Taux d'occupation | stabilité ⇔ ρ < 1 pour chaque station | ρ1 = λ/(Kμ_s), ρ2 = λ/μ_f |
| Little | relie le nombre moyen et le temps moyen | E[N] = λ_eff·E[T], λ_eff = λ(1−P_bloc) |
| PASTA | les arrivées de Poisson voient la loi stationnaire | P_bloc = π_capacité |
| M/M/1 | T ~ Exp(μ−λ) | E[T] = 1/(μ−λ), Var(T) = 1/(μ−λ)² |
| M/M/c (Erlang C) | probabilité d'attendre C(c, a) | E[T_q] = C/(cμ−λ), E[T] = E[T_q] + 1/μ |
| M/M/c/K | produit de naissance-mort, on normalise | π_n ∝ aⁿ/n! (n ≤ c), ∝ a^c/c!·ρ^{n−c} |
| Erlang B | K = c, sans attente | B(n) = a·B(n−1)/(n + a·B(n−1)) |
| Burke / Jackson | la sortie d'une M/M/c stable est un Poisson de même taux, donc le tandem est à forme produit | E[T] = E[T1] + E[T2] ; Var = Var1 + Var2 (T1 ⊥ T2, vérifié : corr = 0,006) |
| Tandem fini | la sortie n'est **plus** poissonnienne | CTMC exacte sur (n1, n2) et πQ = 0 ; l'approximation M/M/1/(1+k_f) se trompe de 1 à 2,3 % |
| Pollaczek-Khinchine | la variabilité du service augmente l'attente | E[T_q] = λE[S²]/(2(1−ρ)) |
| Allen-Cunneen (M/G/c) | approximation | W_q ≈ W_q(M/M/c)·(1 + C_s²)/2 |
| Cobham (priorité non préemptive) | servir les jobs courts d'abord minimise le temps moyen (règle cμ) | E[T_q,k] = W0/((1−σ_{k−1})(1−σ_k)) |
| IC de Student | B réplications | x̄ ± t_{0,975;B−1}·S/√B |
| CRN et différence appariée | mêmes aléas pour les deux scénarios, donc IC bien plus étroit | D_b = W2,b − W1,b ; IC sur D̄ |
| Welch | réplications indépendantes | S(Δ) = √((S1² + S2²)/B) |
| d de Cohen | taille d'effet (0,2 / 0,5 / 0,8) | d = Δ/√((S1² + S2²)/2) |
| Nombre de réplications | précision ε visée | B ≈ (t·S/ε)² |
| Pareto, score, Jain, Gini | décision multicritère | score = Σ w_j z_j (min-max sur le front) ; J = (Σx)²/(nΣx²) ; G = ΣΣ\|x_i − x_j\|/(2n²x̄) |

## 2. Résultats clés à connaître par cœur

- Validation : 44 IC 95 % sur 45 contiennent la théorie. L'exemple du CM donne 40 % de runs isolés trompeurs.
- Q1 : le goulot est le front. À λ = 7, E[T] plafonne à 3,0 min dès K = 24, alors que μ_f ×2 fait gagner 0,9 min. Au-delà de ρ ≥ 1, N(t) croît linéairement.
- Q2 : avec (10, 5) en pointe, P_err = 3,7 % et P_blank = 9,7 %. Il faut k_s ≥ 26 et k_f ≥ 53.
- Q3 : en systématique, P_blank = 0, E[T] +0,8 min, Var +22 % (overflow) à +61 % (retry). L'aléatoire est un compromis. Le back-up ne crée pas de capacité.
- Cas 2 Q1 : le mélange (C_s² = 3,5) double l'attente. Ralentissement ING 2,5, PREPA 1,2.
- Cas 2 Q2 : barrage avec perte, 2/3 des tags ING refusés ; avec rétention, séjour ING ×10 à t_b = 30. Le barrage est rejeté.
- Proposition : priorité ING avec vieillissement Δ ≈ 5–10, plus un serveur si possible. La priorité stricte affame les PREPA en pointe (+60 %).
- Re-tag : à λ = 7,5, E[T] passe de 5,5 à 576 min. Parade : dédoublonner les tags.

## 3. Questions probables du jury et réponses

**Pourquoi des arrivées de Poisson ?** Les tags sont la superposition de nombreux étudiants indépendants qui taguent rarement : par le théorème de Palm–Khintchine, cela donne un processus de Poisson. La limite est le rush, que nous modélisons séparément par un λ(t) par morceaux.

**Pourquoi des services exponentiels ?** C'est la loi d'entropie maximale à moyenne connue, et elle donne des formules exactes qui permettent de valider le simulateur. Nous avons testé les lois déterministe et log-normale (cv jusqu'à 3) : E[T] varie de −3 % à +8 %, mais le p95 varie beaucoup. Les recommandations fondées sur le p90 sont donc à recalibrer avec les vraies durées.

**Combien de réplications, et pourquoi ?** B = 200. On estime S sur un pilote, puis B ≈ (t·S/ε)². L'erreur décroît en 1/√B (figure « précision vs B »). Près de la saturation, il en faut plus : jusqu'à 900 pour ±1 % à ρ = 0,94.

**Que se passe-t-il si ρ → 1 ?** L'attente diverge en 1/(1−ρ), la relaxation vers le régime stationnaire devient très lente, et il faut un warm-up et un horizon plus longs. Si ρ ≥ 1, il n'y a pas de régime stationnaire : N(t) croît linéairement et la moyenne dépend de l'horizon. C'est hors du périmètre de validité.

**Comment savez-vous que votre simulateur est juste ?** Par 45 comparaisons à la théorie et 40 tests automatiques (invariants, reproductibilité, CRN). La validation a même trouvé une erreur dans *notre formule* de référence du p99.

**Pourquoi les CRN ?** Pour que deux scénarios voient les mêmes pushs et les mêmes durées : la différence mesurée est alors due au scénario et non au hasard. L'IC apparié est environ 17 fois plus étroit que celui de Welch dans l'exemple du CM.

**Une différence significative est-elle importante ?** Pas forcément : c'est pour cela que nous donnons le d de Cohen. Exemple : le barrage avec perte à t_b = 30 sur E[T] global donne d = −0,03, un effet négligeable et non significatif.

**Pourquoi le back-up n'est-il pas une solution miracle ?** Il convertit la perte en délai. Il ne crée aucune capacité : si λ ≥ μ_f, le stockage croît sans limite.

**Pourquoi rejeter le barrage ?** Avec perte, c'est du rationnement (2/3 de refus). Avec rétention, la rafale à l'ouverture ralentit tout le monde. Une discipline de file fait mieux sans perte.

**Pourquoi la priorité ING n'est-elle pas injuste pour les PREPA ?** En attente relative, elle est même *plus* équitable (Gini du ralentissement de 0,17 à 0,07). En attente absolue, elle l'est moins. C'est un choix de valeurs, que nous présentons explicitement. Le vieillissement borne le pire cas pour les PREPA.

**Pourquoi pas des serveurs dédiés ?** Ils font perdre la mutualisation : avec une partition 6+4, E[T] PREPA = 18 min. Un serveur partagé de plus vaut mieux.

**Limites de l'enquête ?** Auto-sélection des répondants, mémoire déclarative, petit échantillon par population. Les paramètres qui en sont issus restent eux aussi soumis à une analyse de sensibilité.

**Quelle recommandation, et pour qui ?** Voir R1 à R7 : le front et les buffers pour l'équipe infra, le vieillissement et l'abandon du barrage pour la pédagogie, le dédoublonnage pour les étudiants et l'infra.
