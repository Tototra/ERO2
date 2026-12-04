# Référence théorique — files d'attente (pour valider les simulations)

> Synthèse des contenus du cours ERO2 : CM1 « Les mots pour parler de files d'attente » (Kendall),
> TD1 « Medley de lois exponentielles » (loi exponentielle, absence de mémoire, Poisson),
> Vidéo 1 + TD2 (files markoviennes M/M/1, M/M/1/K, M/M/k, PASTA), Vidéo 2 + TD4 (CTMC générales),
> MOOC IMT « Queueing Theory: from Markov Chains to Multi-Server Systems ».
> Références biblio citées par le cours : B. Ycart, *Cahiers de mathématiques appliquées* n°11–14 ;
> J.-Y. Ouvrard, *Probabilités 1*.

## Notations
- λ : taux d'arrivée (arrivées / unité de temps) ; inter-arrivées ~ Exp(λ), moyenne 1/λ.
- μ : taux de service d'UN serveur ; durée de service ~ Exp(μ), moyenne 1/μ.
- c (ou K dans le sujet) : nombre de serveurs. ρ = λ/(cμ) : taux d'occupation (utilisation).
- a = λ/μ : charge offerte (en Erlangs).
- N : nombre de clients dans le système, N_q : dans la file ; T (= W dans certains cours) : temps de séjour ; T_q : temps d'attente.
- ⚠ `numpy` : `rng.exponential(scale)` prend **scale = 1/λ**, pas λ.

## Notation de Kendall A/S/c/K/N/D
A = loi des arrivées, S = loi des services (M = exponentielle/markovienne, D = déterministe, G = générale, E_k = Erlang), c = nb de serveurs, K = capacité TOTALE du système (file + serveurs, ∞ par défaut), N = taille de la population (∞), D = discipline (FIFO par défaut ; LIFO, SIRO, priorités, PS…).
⚠ Dans le sujet, k_s et k_f sont des **tailles de files**. Si on modélise la file d'exécution comme M/M/K/C, la capacité système vaut C = K + k_s (si k_s compte seulement les places d'attente). **Expliciter la convention choisie dans le rapport.**

## Résultats généraux
- **Loi de Little** : E[N] = λ_eff · E[T] ; E[N_q] = λ_eff · E[T_q] ; λ_eff = λ(1 − P_bloc) pour les files finies.
- **PASTA** (Poisson Arrivals See Time Averages) : avec des arrivées Poisson, la proportion d'arrivées qui trouvent le système dans l'état n = probabilité stationnaire π_n. ⇒ P(bloc) = π_K (capacité K).
- Processus de naissance et de mort : π_n = π_0 Π_{i=1..n} (λ_{i−1}/μ_i), π_0 = (Σ …)^{−1}. Condition de stabilité (système infini) : la somme converge.
- Cas général : CTMC de générateur A (q_ij ≥ 0 hors diagonale, lignes de somme nulle), loi stationnaire π A = 0, Σ π = 1 (résolution numérique : `numpy.linalg.lstsq` / `scipy.linalg.null_space`).

## M/M/1
Stable ssi ρ = λ/μ < 1.
π_n = (1−ρ)ρ^n · E[N] = ρ/(1−ρ) · E[N_q] = ρ²/(1−ρ) · E[T] = 1/(μ−λ) · E[T_q] = ρ/(μ−λ).
T ~ Exp(μ − λ) ⇒ **Var(T) = 1/(μ−λ)²**. P(serveur occupé) = ρ.

## M/M/c (= M/M/K du sujet) — formule d'Erlang C
Stable ssi ρ = λ/(cμ) < 1.
π_0 = [ Σ_{n=0}^{c−1} a^n/n! + a^c/(c!(1−ρ)) ]^{−1}, a = λ/μ.
**Erlang C** (proba d'attendre) : C(c,a) = [a^c/(c!(1−ρ))] · π_0.
E[N_q] = C(c,a) · ρ/(1−ρ) = π_0 (cρ)^c ρ / (c!(1−ρ)²) · E[T_q] = C(c,a)/(cμ − λ) · E[T] = E[T_q] + 1/μ · E[N] = E[N_q] + a.
Var(T_q) = C(2 − C)/(cμ−λ)² ; Var(T) = Var(T_q) + 1/μ² (T_q et service indépendants).
Contrôle : M/M/2, λ=5, μ=3 : a=5/3, ρ=5/6 → π_0 = 1/11, C ≈ 0,7576, E[T_q] ≈ 0,7576, E[T] ≈ 1,0909 ; M/M/1 λ=5, μ=6 : E[T] = 1.

## M/M/1/K (capacité totale K)
ρ = λ/μ (pas de condition de stabilité, toujours stationnaire).
π_n = ρ^n (1−ρ)/(1−ρ^{K+1}) si ρ ≠ 1 ; π_n = 1/(K+1) si ρ = 1.
**P_bloc = π_K**. E[N] = ρ/(1−ρ) − (K+1)ρ^{K+1}/(1−ρ^{K+1}) (ρ≠1), K/2 (ρ=1).
λ_eff = λ(1 − π_K) ; E[T] = E[N]/λ_eff (Little).

## M/M/c/K (capacité totale K ≥ c) — inclut Erlang B (K = c)
π_n = π_0 a^n/n! pour n ≤ c ; π_n = π_0 a^c/c! · ρ^{n−c} pour c < n ≤ K ; normaliser.
P_bloc = π_K ; λ_eff = λ(1−π_K) ; E[N] = Σ n π_n ; E[T] = E[N]/λ_eff.
**Erlang B** (K = c, pas d'attente) : B(c,a) = (a^c/c!) / Σ_{n=0}^{c} a^n/n! ; récurrence stable : B(0)=1, B(n) = a·B(n−1)/(n + a·B(n−1)).
→ Implémenter une fonction générique `mmck(lam, mu, c, K)` qui calcule π par produit et toutes les métriques : elle couvre M/M/1, M/M/c (K grand), M/M/1/K, M/M/c/K.

## Files en tandem (cas Waterfall) — Burke & Jackson
- **Théorème de Burke** : la sortie d'une M/M/c stable en régime stationnaire est un processus de Poisson de même taux λ.
- ⇒ Waterfall avec files infinies = **réseau de Jackson en tandem** : station 1 M/M/K (λ, μ_s), station 2 M/M/1 (λ, μ_f). Stable ssi λ < K μ_s **et** λ < μ_f. La loi jointe est produit : π(n_1, n_2) = π^{(1)}(n_1) π^{(2)}(n_2).
  E[T_total] = E[T_1] + E[T_2] ; et (résultat de réversibilité) les temps de séjour d'un même client aux deux stations sont **indépendants** ⇒ Var(T_total) = Var(T_1) + Var(T_2) — formule exacte à comparer avec la **variance empirique** demandée au cas 1.3 (sans back-up et files infinies).
- Avec files finies (k_s, k_f) : la station 1 est une M/M/K/(K+k_s) ; sa sortie n'est **plus un processus de Poisson** (par réversibilité, les départs ont la loi des arrivées *acceptées*, qui sont un amincissement dépendant de l'état, donc non poissonnien). La station 2 peut seulement être **approchée** par une M/M/1/(1+k_f) de taux λ_eff,1 = λ(1−P_bloc,1). Comparer cette approximation à la simulation : l'écart (faible si P_bloc,1 est petit, croissant en saturation) est un très bon point de discussion « modèle théorique vs simulation » pour le critère 2.
- Pages blanches : P(page blanche) ≈ (1 − P_bloc,1) · P_bloc,2 par arrivée ; à exprimer aussi par rapport aux moulinettages exécutés.

## Priorités, populations multiples (cas Channels and dams)
- File multi-classes : M/M/c avec 2 classes (ING : λ_I élevé, service court 1/μ_I ; PREPA : λ_P faible, service long 1/μ_P). Le service global n'est plus exponentiel (mélange d'exponentielles = hyperexponentielle) ⇒ formule de **Pollaczek–Khinchine** pour M/G/1 : E[T_q] = λ E[S²] / (2(1−ρ)), utile pour illustrer qu'une forte variance de service (mélange ING/PREPA) augmente l'attente de tous.
- FIFO : toutes les classes ont le même temps d'attente moyen ; seul le temps de service diffère.
- Priorité non préemptive (M/G/1, Cobham) : E[T_q,k] = W_0 / ((1−σ_{k−1})(1−σ_k)), W_0 = Σ λ_i E[S_i²]/2, σ_k = Σ_{i≤k} ρ_i. Donner la priorité aux jobs courts (règle « SPT/cμ ») minimise le temps de séjour moyen global.
- Alternatives à proposer : serveurs dédiés par population (partitionnement), file prioritaire, *shortest job first*, quotas/token bucket par étudiant, round-robin entre populations (fair queuing), *processor sharing*, autoscaling, limitation du nombre de tags (rate limiting) au lieu d'un blocage périodique.
- Blocage périodique t_b fermé / t_b/2 ouvert : système à **arrivées modulées** (ON/OFF) ; pendant la phase fermée les tags ING sont soit refusés, soit retenus (hypothèse à expliciter !) → au moment de l'ouverture, arrivée en rafale (effet « barrage qui se vide ») ⇒ pics d'attente. Capacité effective pour ING divisée par 3 (ouvert 1/3 du temps).

## Mesures empiriques & pièges de simulation
- **Régime transitoire / warm-up** : démarrer vide biaise les moyennes vers le bas ; supprimer les premiers clients (méthode de Welch du graphique de moyenne glissante) ou simuler assez longtemps.
- **Instabilité** : si ρ ≥ 1, la file croît linéairement, les moyennes empiriques ne convergent pas (dépendent de la durée simulée) → afficher N(t) et le signaler comme « hors périmètre de validité ».
- Moyennes en temps (E[N] = intégrale de N(t)/durée) ≠ moyennes par client (E[T]) : calculer E[N] par intégrale exacte des fonctions en escalier, pas par échantillonnage grossier.
- Mesurer aussi les **quantiles** (p50, p90, p95, p99) du temps de séjour : c'est ce que ressent l'étudiant (UX).
