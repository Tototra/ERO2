# PLAN — feuille de route du projet ERO2 (à cocher par Claude Code)

Échéances : coachings entre le 21/11 et le **18/12/2026** (arriver avec du concret + auto-positionnement sur la grille) ; rendu ~**10/01/2027** (à confirmer) ; soutenance en janvier 2027.

## Phase 0 — Mise en place
- [x] Lire tout `docs/` (et `docs/pdf/` s'il existe).
- [x] `git init`, `.gitignore` (results volumineux en LFS ou parquet compressé), environnement (`uv`/`venv`), `pyproject.toml`, `Makefile` (`make test`, `make validate`, `make case1`, `make case2`, `make report`).
- [x] Squelette du dépôt conforme à CLAUDE.md §3.

## Phase 1 — Moteur et validation théorique (critère 2)
- [x] `rng.py` (CRN), `engine.py` (événements discrets), `stations.py` (c serveurs, capacité, disciplines).
- [x] `theory.py` : mmck générique, Erlang B/C, tandem Jackson, P-K, priorités non préemptives, CTMC numérique (πA=0).
- [x] `stats.py` : IC Student, Welch, apparié, Cohen, bootstrap, B requis, Pareto, score pondéré, Jain, Gini.
- [x] Tests : M/M/1, M/M/2 (λ=5, μ=3 → E[T]=12/11), M/M/K, M/M/1/K, M/M/K/K+k, tandem infini ; IC 95 % contient la théorie ; invariants ; reproductibilité.
- [x] Rejouer l'exemple du CM (M/M/1 λ=5 μ=6 vs M/M/2 μ=3) : 1 run trompeur vs B réplications + IC apparié → figure pour le rapport (montre qu'on a compris le cours).
- [x] Étude warm-up / horizon / nombre de réplications.

## Phase 2 — Enquête de terrain (critère 3) — EN PARALLÈLE, dès maintenant
- [x] Formulaire prêt (`docs/ENQUETE_TERRAIN.md`). - [ ] **À faire par le groupe : le diffuser.**
- [x] Préparer `src/analysis/enquete.py` + format CSV.
- [ ] **En attente des réponses :** quand les vraies réponses arrivent : analyse, `config/parametres_terrain.yaml`, seuils UX, scénarios S1–S4.

## Phase 3 — Cas 1 Waterfall
- [x] Q1 files infinies : carte de stabilité (λ, K, μ_s, μ_f), goulot, N(t), E[T]/Var(T) simu vs Jackson, quantiles.
- [x] Q2 files finies : P_err, P_blank vs (k_s, k_f, K, λ) ; comparaison M/M/K/K+k_s exacte et M/M/1/1+k_f approchée ; travail gaspillé ; recommandations de dimensionnement.
- [x] Q3 back-up : systématique vs aléatoire(p), modèles de réinjection ; P_blank, latence, stockage ; problèmes ; **E[T] et variance empirique avec IC** ; front de Pareto.
- [x] Journal d'itérations à jour.

## Phase 4 — Cas 2 Channels and dams
- [x] Q1 deux populations FIFO : T par population, équité, effet de variabilité.
- [x] Q2 blocage t_b / t_b/2 (variantes perte vs report) ; balayage t_b ; comparaison appariée.
- [x] Proposition : ≥ 3 architectures alternatives ; optimisation (ex. partition K_I/K_P, poids de priorité) ; multicritère (Pareto, score, sensibilité aux poids) ; recommandation.

## Phase 5 — Scénarios terrain et robustesse
- [x] Rush deadline (λ(t) non stationnaire), croissance des effectifs, sensibilité aux hypothèses (lois non exponentielles : service log-normal / déterministe, arrivées groupées).
- [x] Périmètre de validité consolidé (où le modèle/la recommandation tient ou non).

## Phase 6 — Rapport, soutenance, auto-positionnement
- [x] `rapport/` complet (structure CLAUDE.md §5), toutes figures régénérables.
- [x] `soutenance/` ≤ 15 min + Q/R probables + `fiche_comprehension.md`.
- [x] `rapport/autopositionnement.md` vs grille (preuves par critère).
- [x] Relecture finale : chaque chiffre a un IC, chaque hypothèse est listée, chaque recommandation cite ses métriques et ses risques UX.
