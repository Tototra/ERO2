# Métriques : définitions, acteurs, priorités

Toutes les métriques sont calculées par réplication, sur les tags poussés dans la fenêtre d'observation [warm-up, horizon). Elles sont ensuite rapportées en moyenne sur B réplications, avec un IC 95 % de Student. Le code est dans `src/moulinette/metrics.py`.

## 1. Par acteur

| Acteur | Ce qui compte pour lui | Métrique (nom dans `raw.parquet`) | Priorité | Seuil (H14) |
|---|---|---|---|---|
| **Étudiant** (ING, PREPA) | Recevoir un retour vite et de façon prévisible | E[T] (`T_mean`), p90/p95/p99 (`T_p90`…), Var(T) (`T_var`), P(T > 5), P(T > 15) | **1** | p90 ≤ 5 min (gênant), P(T > 15) faible |
| Étudiant | Ne pas perdre son tag | P_err (`p_err`), refus du barrage (`p_gate`) | **1** | ≤ 1 % |
| Étudiant | Ne pas recevoir une page blanche (perte silencieuse) | P_blank (`p_blank`) | **1** | ≤ 0,1 % |
| Étudiant d'une population | Ne pas être défavorisé | E[T] et p90 par population (`T_mean_ING`…), attente W par population, ralentissement E[T]/E[S] | 2 | Anti-famine : E[T] PREPA ≤ 1,25 × FIFO |
| **Équipe pédagogique** | Équité entre ING et PREPA | Gini et Jain sur le ralentissement (`gini_slowdown`) et sur W (`gini_W`) | 2 | — |
| Équipe pédagogique | Retours avant la deadline | E[T] et P_blank pendant le rush (`robustesse_rush`) | 2 | — |
| **Équipe infra** | Coût et dimensionnement | K, μ_f (serveurs), k_s, k_f (mémoire), stockage de back-up (`Norb`, `max_orb`), taux de back-up (IO) | 2 | — |
| Équipe infra | Efficacité | Utilisations U1, U2 (`U1`, `U2`), travail gaspillé (`wasted_frac` = temps d'exécution des pages blanches / temps d'exécution total), re-tentatives par job | 3 | — |
| Équipe infra | Charge induite par les comportements | Doublons de re-tag par tag (`retag_frac`) | 2 | — |
| **Système** | Stabilité | ρ1 = λ/(Kμ_s), ρ2 = λ/μ_f, N(t), E[N1], E[N2] (intégrales exactes), débit (`throughput`) | **0** (préalable) | ρ < 1, sinon hors périmètre |

## 2. Pourquoi cette priorisation

1. **La stabilité est un préalable.** Si ρ ≥ 1, aucune moyenne n'a de sens : elle dépend de l'horizon. C'est montré au tableau `case1_q1_instable_horizon`.
2. **L'étudiant d'abord.** C'est la demande du sujet (« les besoins de vos camarades étudiants de première année »). On rapporte la distribution, et pas seulement la moyenne : c'est le p90 que l'étudiant ressent.
3. **Une page blanche est pire qu'un refus.** Le refus est immédiat et explicite : l'étudiant sait qu'il doit re-taguer. La page blanche est silencieuse, arrive après l'attente, et gaspille une exécution. La pondération sera confirmée par l'enquête (Q12).
4. **L'équité vient ensuite, et sa définition change la décision.** Avec FIFO, tout le monde attend autant (Gini(W) ≈ 0). Mais un ING attend 2,5 fois la durée de son travail, contre 1,2 fois pour un PREPA. FIFO est donc parfaitement équitable en attente absolue, et inéquitable en attente relative. Le classement multicritère s'inverse selon la définition retenue (`case2_proposal_sensibilite_poids`). On le présente explicitement au jury au lieu de le cacher.
5. **Le coût sert d'arbitrage.** On compare toujours une politique de file (gratuite) à l'ajout de serveurs (payant) : FIFO K=11, K=12.

## 3. Définitions précises

- **Temps de séjour** T = `t_depart_sys − t_arval_queue` (push → résultat affiché), calculé sur les tags livrés. Biais de survie : les pages blanches et les refus sont exclus de T. C'est pourquoi P_blank et P_err sont **toujours** rapportés avec T.
- **Attente** W = `t_arval_srv_exec − t_arval_queue`. Elle inclut la rétention par le barrage (mode hold).
- **E[N1], E[N2]** : intégrale exacte de la fonction en escalier sur la fenêtre, divisée par sa durée. Ce n'est pas un échantillonnage sur une grille, contrairement au corrigé du TP.
- **Ralentissement** d'une population = E[T]/E[S]. On n'utilise pas E[T/S], qui est infini pour un service exponentiel puisque E[1/S] = ∞. Cette erreur a été détectée en itération (voir `iterations.md`).
- **Jain** J = (Σx)²/(n Σx²) et **Gini** G = ΣΣ|x_i − x_j|/(2n² x̄), avec les formules du CM.
- **Variance empirique** Var(T) : variance des T d'une réplication (ddof = 1), moyennée sur les B réplications. On donne son IC de Student et un IC bootstrap percentile (2000 tirages). On n'utilise pas l'IC du χ², qui supposerait T gaussien.
