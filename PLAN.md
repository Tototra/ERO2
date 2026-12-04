# PLAN — feuille de route du projet ERO2 (à cocher par Claude Code)

Échéances : coachings entre le 21/11 et le **18/12/2026** (arriver avec du concret + auto-positionnement sur la grille) ; rendu ~**10/01/2027** (à confirmer) ; soutenance en janvier 2027.

## Phase 0 — Mise en place
- [ ] Lire tout `docs/` (et `docs/pdf/` s'il existe).
- [ ] `git init`, `.gitignore` (results volumineux en LFS ou parquet compressé), environnement (`uv`/`venv`), `pyproject.toml`, `Makefile` (`make test`, `make validate`, `make case1`, `make case2`, `make report`).
- [ ] Squelette du dépôt conforme à CLAUDE.md §3.

## Phase 1 — Moteur et validation théorique (critère 2)
- [ ] `rng.py` (CRN), `engine.py` (événements discrets), `stations.py` (c serveurs, capacité, disciplines).
- [ ] `theory.py` : mmck générique, Erlang B/C, tandem Jackson, P-K, priorités non préemptives, CTMC numérique (πA=0).
- [ ] `stats.py` : IC Student, Welch, apparié, Cohen, bootstrap, B requis, Pareto, score pondéré, Jain, Gini.
- [ ] Tests : M/M/1, M/M/2 (λ=5, μ=3 → E[T]=12/11), M/M/K, M/M/1/K, M/M/K/K+k, tandem infini ; IC 95 % contient la théorie ; invariants ; reproductibilité.
- [ ] Rejouer l'exemple du CM (M/M/1 λ=5 μ=6 vs M/M/2 μ=3) : 1 run trompeur vs B réplications + IC apparié → figure pour le rapport (montre qu'on a compris le cours).
- [ ] Étude warm-up / horizon / nombre de réplications.

## Phase 2 — Enquête de terrain (critère 3) — EN PARALLÈLE, dès maintenant
- [ ] Générer le formulaire (texte prêt dans `docs/ENQUETE_TERRAIN.md`) → l'utilisateur le diffuse.
- [ ] Préparer `src/analysis/enquete.py` + format CSV.
- [ ] Quand les vraies réponses arrivent : analyse, `config/parametres_terrain.yaml`, seuils UX, scénarios S1–S4.

## Phase 3 — Cas 1 Waterfall
- [ ] Q1 files infinies : carte de stabilité (λ, K, μ_s, μ_f), goulot, N(t), E[T]/Var(T) simu vs Jackson, quantiles.
- [ ] Q2 files finies : P_err, P_blank vs (k_s, k_f, K, λ) ; comparaison M/M/K/K+k_s exacte et M/M/1/1+k_f approchée ; travail gaspillé ; recommandations de dimensionnement.
- [ ] Q3 back-up : systématique vs aléatoire(p), modèles de réinjection ; P_blank, latence, stockage ; problèmes ; **E[T] et variance empirique avec IC** ; front de Pareto.
- [ ] Journal d'itérations à jour.

## Phase 4 — Cas 2 Channels and dams
- [ ] Q1 deux populations FIFO : T par population, équité, effet de variabilité.
- [ ] Q2 blocage t_b / t_b/2 (variantes perte vs report) ; balayage t_b ; comparaison appariée.
- [ ] Proposition : ≥ 3 architectures alternatives ; optimisation (ex. partition K_I/K_P, poids de priorité) ; multicritère (Pareto, score, sensibilité aux poids) ; recommandation.

## Phase 5 — Scénarios terrain et robustesse
- [ ] Rush deadline (λ(t) non stationnaire), croissance des effectifs, sensibilité aux hypothèses (lois non exponentielles : service log-normal / déterministe, arrivées groupées).
- [ ] Périmètre de validité consolidé (où le modèle/la recommandation tient ou non).

## Phase 6 — Rapport, soutenance, auto-positionnement
- [ ] `rapport/` complet (structure CLAUDE.md §5), toutes figures régénérables.
- [ ] `soutenance/` ≤ 15 min + Q/R probables + `fiche_comprehension.md`.
- [ ] `rapport/autopositionnement.md` vs grille (preuves par critère).
- [ ] Relecture finale : chaque chiffre a un IC, chaque hypothèse est listée, chaque recommandation cite ses métriques et ses risques UX.
