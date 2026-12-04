# Grille critériée d'évaluation ERO2 + barème officiel (/20)

> Sources : PDF « [ERO2] Grille critériée d'évaluation » (Moodle, 4 pages) et capture du barème
> jointe à l'annonce du 29/10/2026 de N. Karamanov (« Choix de groupe SAE, point sur l'évaluation… »).

## Cadre (page 1 du PDF)

Le modèle d'évaluation du projet ERO2 relève de la démarche d'**évaluation par compétences** (référentiel de compétences de la formation ingénieur, version promo 2027 : « RC@EPITA »). Pour une activité de type Projet / Apprentissage par Problèmes, on identifie les compétences évaluées, le niveau visé, et les éléments observables.

- **Compétence évaluée** : *Concevoir des solutions répondant à des besoins et des problèmes complexes.*
- **Niveau visé : EXPERT** → *Installer une solution dans son écosystème et dans le temps.*

### Les 4 niveaux de la compétence (page 2) — pour situer le niveau attendu

| Niveau | Intitulé | Indicateurs |
|---|---|---|
| 1 | S'attaquer à un problème simple, de manière intuitive | Collecter des données pour se familiariser avec un sujet et en déterminer les contours · Identifier les paramètres d'entrée d'un problème, leurs variabilités, relations, invariants, ordres de grandeur et facteurs d'échelle · Proposer une heuristique naïve de résolution · Tester une solution existante en variant ses paramètres et en observant son comportement |
| 2 | S'inspirer de l'existant pour proposer un produit minimum viable dans un cadre défini | Recherche documentaire et acculturation · Identifier ressources et outils pertinents · Prototype à partir d'une solution existante, tester sa validité dans un contexte spécifié et contraint · Usage rigoureux du discours scientifique (maths, physique, info) et d'outils associés (optimisation, expérience aléatoire, approximation…) |
| 3 | S'inscrire dans une démarche de conception qui vise à proposer des solutions nouvelles évaluables | Analyse exhaustive des solutions existantes, critères d'évaluation et contributions · Traduire un problème authentique (paramètres d'entrée, contraintes) dans un formalisme adapté, en explicitant les hypothèses · Structurer une démarche de conception pour faire émerger une solution nouvelle · Identifier les stratégies pertinentes, justifier les choix · Sélectionner une solution en s'appuyant sur des critères identifiés (attendus techniques, besoins, retours externes) |
| **4 (visé)** | **Installer une solution dans son écosystème et dans le temps** | **Installer une démarche itérative de conception en s'appuyant sur des métriques prédéfinies** · **Analyser les limites d'une solution en vue d'émettre des recommandations visant à en améliorer le comportement et le périmètre de validité** · **Intégrer des facteurs externes dans la formulation d'une solution (humains, organisationnels, etc.)** · Défendre une solution en phase avec son écosystème, dans une perspective d'innovation, en argumentant sur sa valeur ajoutée |

Les niveaux 1 à 3 sont des **prérequis implicites** : le rapport doit aussi les montrer (paramètres, ordres de grandeur, hypothèses explicites, justification des choix, recherche documentaire).

---

## Grille critériée (page 3) + barème (annonce du 29/10)

Modalité d'évaluation pour chacun des 3 critères : **Rapport + soutenance**.

### Critère 1 — Installer une démarche itérative de conception en s'appuyant sur des métriques prédéfinies (/7)

| Niveau | Descripteur | Points |
|---|---|---|
| **Dépasse les attentes** | Contextualisation des métriques au regard des perspectives des différents acteurs de la solution et préconisations appuyées par une variété de simulations, quantifiables, installées dans une évolution qualifiable des métriques et prenant en compte les risques encourus. | **7** |
| Attendu | Métriques qualifiées et priorisées. Alignement de l'historique des itérations sur les métriques recueillies et les analyses intermédiaires effectuées. | 4 |
| Presque | Comparatif des solutions isolées, au regard de métriques explicites. Difficulté pour l'observateur de constater un schéma d'évolution des analyses au regard des métriques recueillies. | 1 |
| Premiers pas | Solutions portées par des situations non consolidées et des métriques implicites. | 0 |

### Critère 2 — Analyser les limites d'une solution en vue d'émettre des recommandations visant à en améliorer le comportement et le périmètre de validité (/7)

| Niveau | Descripteur | Points |
|---|---|---|
| **Dépasse les attentes** | Benchmark versionné d'une solution comprenant une identification du périmètre de validité d'une simulation au regard des paramètres en jeu, une qualification du comportement de la solution sur ce périmètre (notamment en comparaison aux modèles théoriques descriptifs) et une consolidation des résultats par une analyse statistique des métriques en sortie. | **7** |
| Attendu | Démarche systématique de tests du périmètre de validité des paramètres et qualification du comportement de la solution au sein de celui-ci, au regard de comportements théoriques standards. | 4 |
| Presque | Descriptif exploratoire du périmètre de validité des paramètres d'une solution au regard de simulations isolées, sans contextualisation relative aux modèles théoriques permettant de les appréhender. | 1 |
| Premiers pas | Vérification de conformité du comportement de la solution au regard d'attendus implicites. | 0 |

### Critère 3 — Intégrer des facteurs externes dans la formulation d'une solution (humains, organisationnels, etc.) (/6)

| Niveau | Descripteur | Points |
|---|---|---|
| **Dépasse les attentes** | Qualification de l'impact d'une solution, et test contre des scénarios distincts en s'appuyant sur une **étude de terrain ou des interviews**. | **6** |
| Attendu | Qualification des facteurs externes et analyse des enjeux de la solution pour chacun. | 4 |
| Presque | Identification des contraintes humaines et organisationnelles sur la solution. | 1 |
| Premiers pas | Réponse technique à la problématique ne prenant en considération que des paramètres internes au modèle simulé : paramètres en jeu, performance en temps et en espace, etc. | 0 |

**Total : 7 + 7 + 6 = 20 points.** Le barème est très « en marche » (0 / 1 / 4 / 7) : viser systématiquement le niveau « Dépasse les attentes ».

---

## Traduction opérationnelle : ce qui doit exister concrètement pour viser 20/20

### Critère 1 (démarche itérative + métriques)
- [ ] Un document `rapport/metriques.md` (ou section du rapport) qui **définit, justifie et priorise** les métriques, **par acteur** : étudiants ING / PREPA (temps de séjour, taux de refus, pages blanches, équité), équipe infra (utilisation serveurs, coût = nb serveurs, taille buffers, stockage back-up), équipe pédagogique (feedback avant deadline, équité entre populations).
- [ ] Un **journal d'itérations** (`rapport/iterations.md` ou `CHANGELOG`) : V0 modèle naïf → V1 files finies → V2 back-up → V3 deux populations → V4 blocage → V5 proposition. Pour chaque itération : hypothèse testée, métrique observée, résultat chiffré, décision prise pour l'itération suivante.
- [ ] Des **préconisations chiffrées** (plages de paramètres) issues de nombreuses simulations, avec **risques** associés (UX, charge en pic de deadline, coût).

### Critère 2 (limites, validité, théorie, stats)
- [ ] **Benchmark versionné** : chaque campagne de simulation est identifiée (version du code via git hash, config YAML/JSON, seed, date) et ses résultats bruts stockés (`results/<campagne>/raw.parquet|csv` + `config.json`).
- [ ] **Validation contre la théorie** : M/M/K (Erlang C), M/M/1, M/M/K/K+k_s, M/M/1/k_f, tandem (théorème de Burke / réseau de Jackson) → tableau simu vs théorie avec IC 95 %.
- [ ] **Périmètre de validité** : carte de stabilité (ρ = λ/(Kμ) < 1 et λ/μ_f < 1), zones de saturation, comportement transitoire vs stationnaire, effet de la taille d'échantillon / warm-up.
- [ ] **Analyse statistique** : réplications Monte-Carlo (B ≥ 30), IC 95 % (Student), comparaison de scénarios (Welch ou CRN apparié), taille d'effet (d de Cohen), distribution (pas seulement la moyenne : variance, quantiles p50/p90/p99).

### Critère 3 (facteurs externes + terrain)
- [ ] Une **vraie enquête de terrain** auprès d'étudiants (surtout 1ʳᵉ année / PREPA / ING) et si possible d'un membre de l'équipe moulinette/assistants : voir `ENQUETE_TERRAIN.md`. **Les réponses doivent être réelles : ne jamais inventer de données d'enquête.**
- [ ] Traduction des résultats de l'enquête en **paramètres** (taux de push pendant la dernière heure avant deadline, tolérance au temps d'attente, comportement de « re-push » en cas d'attente, etc.) et en **scénarios** distincts (journée normale, rush deadline, atelier C, etc.).
- [ ] Analyse des **enjeux par acteur** (stress étudiant, équité ING/PREPA, coût infra, charge pédagogique, comportements stratégiques : spam de tags, rush) et impact de chaque solution sur eux.
