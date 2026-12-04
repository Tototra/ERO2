# Auto-positionnement sur la grille critériée (à présenter en coaching)

Le niveau visé est **« Dépasse les attentes »** sur les trois critères, soit 7 + 7 + 6 = 20. Pour chaque descripteur de la grille, le tableau donne la preuve et l'endroit où la trouver. Les points faibles sont signalés honnêtement.

## Critère 1 — Démarche itérative de conception s'appuyant sur des métriques prédéfinies (/7)

> Descripteur visé : « Contextualisation des métriques au regard des perspectives des différents acteurs de la solution et préconisations appuyées par une variété de simulations, quantifiables, installées dans une évolution qualifiable des métriques et prenant en compte les risques encourus. »

| Élément du descripteur | Preuve | Où |
|---|---|---|
| Métriques contextualisées par acteur, et priorisées | Tableau métrique → acteur → priorité → seuil, avec la justification de la priorisation (stabilité d'abord, page blanche pire que refus, équité selon deux définitions) | `rapport/metriques.md` ; rapport §1, §2 |
| Variété de simulations | 14 campagnes, plus de 40 000 réplications : grilles λ×K, k_s×k_f, K×λ, stratégies de back-up × p, disciplines, barrages × t_b, scénarios S1 à S4, lois, re-tag | `results/*/` ; rapport §5 à §7 |
| Préconisations quantifiées | 7 recommandations R1 à R7 avec plage de paramètres, gain mesuré (IC 95 %), risque et acteur | rapport §7.4 |
| Évolution qualifiable des métriques | Journal V0 → V7 : hypothèse, métrique, résultat chiffré, décision. Plus 5 itérations méthodologiques M1 à M5 (erreurs détectées et corrigées) | `rapport/iterations.md` ; historique `git log` |
| Prise en compte des risques | Risques UX par question (biais de survie, pages blanches silencieuses, résultats obsolètes, famine des PREPA, effondrement par re-tag), conditions de validité de chaque recommandation | rapport §5.2, §5.3, §6.3, §7.3, §7.4 |

**Point d'attention.** Les seuils UX (5 et 15 min) et les poids du multicritère sont encore des hypothèses, à remplacer par l'enquête (Q7, Q8, Q12, Q13). La sensibilité aux poids (20 000 tirages de Dirichlet) montre déjà que la recommandation à budget constant dépend surtout de la *définition de l'équité*, ce qu'il faut présenter comme une décision à prendre par l'équipe pédagogique.

## Critère 2 — Analyser les limites d'une solution : périmètre de validité, comparaison aux modèles théoriques, analyse statistique (/7)

> Descripteur visé : « Benchmark versionné d'une solution comprenant une identification du périmètre de validité d'une simulation au regard des paramètres en jeu, une qualification du comportement de la solution sur ce périmètre (notamment en comparaison aux modèles théoriques descriptifs) et une consolidation des résultats par une analyse statistique des métriques en sortie. »

| Élément du descripteur | Preuve | Où |
|---|---|---|
| Benchmark versionné | Chaque campagne : `results/<campagne>/<date>_<githash>/` avec `config.yaml` (paramètres, graines, B, version), `raw.parquet` (toutes les réplications), `summary.csv`, figures. Commit avant chaque campagne ; rien n'est écrasé. La première campagne de validation (avec le bug M1) est conservée. | `results/`, `src/moulinette/experiment.py` |
| Périmètre de validité | Carte de stabilité ρ1/ρ2 et identification du goulot ; régimes instables étiquetés (N(t) linéaire, moyenne dépendante de l'horizon) ; relaxation lente près de ρ = 1 ; limites listées | rapport §5.1, §4.2, §8 ; `case1_q1_instable_horizon` |
| Comparaison aux modèles théoriques | 45 comparaisons simulation/théorie avec IC 95 % (Erlang C, M/M/c/K, Erlang B, Jackson avec quantiles, CTMC exacte du tandem fini, P-K, Cobham). L'approximation par décomposition est confrontée à la CTMC exacte (erreur de 1 à 2,3 %). Allen-Cunneen est confronté à la simulation (cas 2, lois). | rapport §4.3, §6.1, §7.1 ; `tests/test_validation_theorique.py` |
| Analyse statistique des sorties | B = 200 réplications, IC de Student, CRN et différences appariées, Welch, d de Cohen, quantiles p50 à p99, variance empirique avec IC Student et bootstrap, nombre de réplications requis, warm-up de Welch, Pareto, score pondéré, sensibilité aux poids | rapport §4 ; `src/moulinette/stats.py` |
| Démarche de vérification | 40 tests `pytest` : théorie, invariants (conservation, ordre des dates, FIFO, reproductibilité, CRN, back-up p = 0 ≡ sans back-up), statistiques (exemples du CM et du TD3) | `tests/` |

**Plus-value à souligner à l'oral.** La validation a trouvé une erreur dans la *formule théorique* (M1), et une corrélation entre tests induite par les CRN (M2). C'est précisément la démarche « vérification et validation » du CM.

## Critère 3 — Intégrer des facteurs externes (humains, organisationnels) (/6)

> Descripteur visé : « Qualification de l'impact d'une solution, et test contre des scénarios distincts en s'appuyant sur une étude de terrain ou des interviews. »

| Élément du descripteur | Preuve | Où |
|---|---|---|
| Étude de terrain | Questionnaire de 15 questions et grille d'interview prêts ; dépouillement automatisé et testé ; injection automatique des paramètres de terrain dans toutes les campagnes (`config/parametres_terrain.yaml`) | `docs/ENQUETE_TERRAIN.md`, `src/analysis/enquete.py` |
| Scénarios distincts | S1 calme, S2 rush deadline (λ(t)), S3 Atelier C nominal et en pointe, S4 croissance ×1,5 et ×2, chacun joué sur la configuration actuelle et sur les configurations recommandées | rapport §7.2 |
| Facteurs humains | Re-tag des impatients : effondrement métastable démontré, et parade organisationnelle (dédoublonnage) ; tolérance à l'attente comme contrainte de dimensionnement ; pages blanches et refus | rapport §7.3, §2 |
| Facteurs organisationnels | Équité ING/PREPA (deux définitions, décision laissée à la pédagogie) ; coût infra ; barrage (rationnement) jugé du point de vue UX | rapport §6, §7.4 |
| Qualification de l'impact par acteur | Tableau facteur externe → paramètre → impact ; colonne « acteur » des recommandations | rapport §2, §7.4 |

**Point bloquant pour le niveau maximal : collecter les vraies réponses.** Il faut diffuser le formulaire et interviewer au moins un assistant ou un membre de l'équipe moulinette. Ensuite, lancer `make enquete && make all` : le rapport et les tableaux se mettent à jour. Sans données de terrain réelles, ce critère plafonne probablement à « Attendu » (4/6), puisque les facteurs sont qualifiés et testés mais pas mesurés.
