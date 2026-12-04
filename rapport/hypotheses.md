# Registre des hypothèses de modélisation

Chaque choix de modélisation que le sujet n'impose pas est consigné ici, avec sa justification, sa source et le test de sensibilité associé.

**Source** :
- **E** : enquête de terrain, en attente. Le paramètre sera remplacé par `make enquete` dès que les réponses seront déposées dans `data/enquete/`.
- **O** : ordre de grandeur.
- **A** : choix arbitraire assumé.

Tant que l'enquête n'est pas dépouillée, toutes les valeurs comportementales sont étiquetées `HYPOTHESE` dans `config/base.yaml`.

| Id | Hypothèse | Justification | Source | Sensibilité testée |
|---|---|---|---|---|
| H1 | Unité de temps : la minute. Un **agent** = un push d'un tag réservé, qui déclenche une moulinette. | Une test-suite dure de quelques secondes à quelques minutes, et l'attente perçue se compte en minutes. | A | — |
| H2 | Arrivées : processus de Poisson de taux λ = 6 tags/min. | Le tag est la superposition de nombreux étudiants indépendants qui taguent rarement, ce qui donne un processus de Poisson (théorème de Palm–Khintchine). Ordre de grandeur : « quelques millions de cycles par an » (énoncé), soit 3·10⁶/525 600 ≈ 5,7 tags/min en moyenne annuelle. | O, E (Q3–Q4) | λ ∈ [2 ; 12] (cas 1 Q1, Q2) ; profil λ(t) non stationnaire (rush, H2b) |
| H2b | Pointe : λ = 7,5 tags/min (+25 %). Rush deadline : ×1,5 pendant la dernière heure. | La charge se concentre avant les deadlines. | O, E (Q4) | `robustesse_rush`, S2 |
| H3 | Exécution : K = 16 serveurs, durée Exp de moyenne 1/μ_s = 2 min. | L'exponentielle est la loi d'entropie maximale à moyenne fixée. Elle donne des formules exactes (Erlang C, Jackson) qui servent à valider le simulateur. | O, E (interview) | Loi déterministe, log-normale cv ∈ {0,5 ; 2 ; 3} (`robustesse_lois`) ; 1/μ_s ∈ [1 ; 2,5] min |
| H4 | k_s et k_f comptent les places d'**attente**. Capacité de la station 1 = K + k_s, capacité de la station 2 = 1 + k_f. | C'est la convention du corrigé du TP (`queue_z` = places d'attente). Elle est explicitée car la notation de Kendall compte la capacité totale. | A | — |
| H5 | Envoi au front : 1 serveur, durée Exp de moyenne 1/μ_f = 7,5 s (μ_f = 8/min). | Le sujet impose un serveur unique. La durée est fixée pour que ρ2 = ρ1 = 0,75 au point de référence, afin de placer le système près du point où le goulot bascule. | O | μ_f ∈ [7,2 ; 16] (cas 1 Q1) ; front ×1,5 et ×2 (robustesse) |
| H6 | Un résultat refusé par la station 2 (page blanche) **libère** le serveur d'exécution. | C'est la lecture littérale de l'énoncé : le résultat est perdu, et rien n'indique que le runner reste bloqué. L'alternative, le blocage après service, est discutée au §5.2. Le back-up du Q3 en est une variante sans perte. | A | Q3 (débordement ≈ blocage sans immobiliser de runner) |
| H7 | Back-up juste avant la station 2. Deux stratégies : **retry** (nouvelle tentative après Exp(θ)) et **overflow** (stockage FIFO réinjecté dès qu'une place se libère). Variante systématique (p = 1) ou aléatoire (probabilité p). | Le sujet laisse la mécanique libre : ces deux familles encadrent les implémentations réalistes, l'interrogation périodique et la file persistante. | A | Les deux familles × p ∈ {0,1 … 1} |
| H8 | L'écriture d'un back-up coûte Exp de moyenne 3 s, sur le chemin critique. | Coût d'entrée-sortie d'un petit artefact de résultat. | O | Sans coût IO (`overflow p=1 sans coût IO`) |
| H9 | Délai de re-tentative : Exp de moyenne 30 s. Une tentative ne consomme pas de service front. | Un simple test de place libre ne coûte presque rien. | A | θ ∈ {0,05 ; 0,5 ; 2} min |
| H10 | Stockage de back-up illimité par défaut. | On isole l'effet du back-up de celui de la capacité de stockage. | A | Capacité ∈ {5, 20, 100, 200} |
| H11 | Atelier C : ING λ_I = 5/min avec un service moyen de 1 min ; PREPA λ_P = 0,5/min avec 7 min ; K = 10. On obtient ρ1 = 0,85, et les PREPA apportent 41 % de la charge avec 9 % des tags. | Cela reproduit qualitativement l'énoncé : arrivées ING fréquentes, rendus PREPA rares et longs. | E (Q1–Q3), A | s_P ∈ [1 ; 20] min à charge constante ; part de charge PREPA ∈ [0,2 ; 0,8] ; pointe ING ×1,2 |
| H12 | Barrage : fermé de 0 à t_b, puis ouvert de t_b à 1,5·t_b, et ainsi de suite. Pendant la fermeture, un tag ING est **refusé** (loss) ou **retenu** puis libéré en rafale à l'ouverture (hold), dans l'ordre d'arrivée. Le séjour compte depuis le push. | Le sujet ne dit pas ce que devient un tag ING bloqué. Les deux lectures sont étudiées. | A | t_b ∈ {5 … 120} min, les deux modes |
| H13 | Cas 2 avec files infinies (pas de k_s, k_f). | On isole les temps de séjour, objet des questions du cas 2. Les refus ne viennent alors que du barrage. | A | — |
| H14 | Seuils UX : gênant au-delà de 5 min, inacceptable au-delà de 15 min. P_err ≤ 1 %, P_blank ≤ 0,1 %. | Ces seuils servent de contraintes de dimensionnement. | E (Q7–Q8, Q10–Q12) | Les tableaux donnent P(T > 5), P(T > 15) et les quantiles, ce qui permet de recalculer pour d'autres seuils |
| H15 | Un étudiant dont le résultat tarde plus de 10 min re-pousse un tag avec probabilité 0,5. Le re-tag crée une nouvelle moulinette indépendante, l'originale continue, et un re-tag ne re-tague pas. | Rétroaction humaine sur la charge. | E (Q9) | Patience ∈ {5, 10} min, λ ∈ {6 ; 7,5 ; 7,8} |
| H16 | Multicritère : un candidat est admissible si le refus est ≤ 1 % et si E[T] PREPA ≤ 1,25 × FIFO (anti-famine). L'équité principale est l'équité relative (Gini du ralentissement E[T]/E[S]). | Méthode des seuils du CM, puis scores calculés parmi les solutions de Pareto. | A | Équité = Gini(W) ; 20 000 jeux de poids (Dirichlet) ; budget constant ou libre |
| H17 | La population (ING/PREPA) est connue au moment du tag, mais pas la durée exacte de la moulinette. | La priorité par population est donc implémentable. SJF sur la durée réelle n'est qu'une **borne** (oracle). | A | SJF oracle présenté hors classement |
| H18 | Warm-up de 300 min, horizon de 3000 min de pushs, puis vidage du système. B = 200 réplications (50 à 100 pour les grilles). | Méthode de Welch et étude de précision (campagne `validation`). | — | Horizon ∈ {250 … 6000} min ; demi-largeur d'IC en fonction de B |
| H19 | Arrivées individuelles : pas de tags groupés. | C'est une simplification. Les arrivées par lots (TD4) augmenteraient la variabilité, donc l'attente (Allen-Cunneen). | A | Non testé : limite listée au §8 |
