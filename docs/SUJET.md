# SAÉ ERO2 — Énoncé complet (copie fidèle de Moodle)

> Source : Moodle EPITA, cours « SAE Recherche Opérationnelle 2 » (2627_I_INF_FISE_S09_ERO2_CN4),
> https://moodle.epita.fr/course/view.php?id=6844 — section « Évaluation en situation ».
> Enseignant responsable : **Nasko Karamanov**. Récupéré le 4 décembre 2026.

---

## Contexte (page d'accueil du cours)

Il est standard d'attendre d'une ingénieure ou d'un ingénieur d'être en mesure d'identifier le dimensionnement des ressources nécessaires à la mise en place d'une solution qu'il ou elle préconise. En informatique, cette question relève de plus en plus de la disponibilité d'un service : de combien de serveurs (et pour quelle architecture) avons-nous besoin pour améliorer le temps de réponse de notre service ? Dans ce contexte, une partie de ce questionnement relève de la théorie des ***systèmes d'attente***. Schématiquement, un système d'attente est un système composé d'un ensemble de serveurs et de files (d'attentes) permettant de gérer des problématiques d'accès concurrents. Dans ce cours, on vise à aborder la question du dimensionnement d'exemples simples de ces systèmes au regard d'une contrainte de disponibilité pré-établie. C'est le type de questions qu'on se pose au sujet des files d'attentes aux caisses d'un supermarché, d'un service d'urgences médicales, ou d'un accès à des ressources serveurs.

Cet ECUE est hybride, elle vous apporte une ressource théorique (comment formaliser et analyser le comportement d'une file d'attente) mais également une situation de mobilisation de ces ressources, sous la forme d'un apprentissage par problème (comme a pu l'être ERO1 dont le problème de départ est « Comment déneiger Montréal efficacement ? »). Cette situation est appelé dans le jargon : une SAÉ (Situation Authentique d'Évaluation).

## Question du jour

La SAÉ choisie pour cet ECUE porte sur le système de correction automatique des projets d'informatique ; ce qu'on appelle à l'EPITA la « moulinette ». Vous avez eu l'occasion au cours de votre formation d'interagir avec, et parfois de la subir. Ce que vous ne connaissez probablement moins c'est l'historique des difficultés qu'a représenté son développement, à la fois en termes d'infrastructure et de choix d'architecture.

L'histoire de la moulinette que vous avez aujourd'hui entre vos mains a 5 ans, les besoins en infrastructure serveur à l'époque n'étaient pas nécessairement encore adapté à ce que l'on souhaitait en faire. C'est à force d'essai et d'erreur, et parfois de choix fait dans l'urgence opérationnelle, que le système de moulinettage arrive aujourd'hui à traiter en temps raisonnable (que l'on peut certainement améliorer) quelques millions de cycles de corrections, par an. Ce système de moulinettage est dans les faits une instance d'un système d'attente, l'objet de votre apprentissage dans cet ECUE. L'enjeu de la SAÉ du jour est de simuler le comportement (un peu naïf et suivant différentes architectures) de la moulinette. À partir de ce premier travail de simulation, vous allez devoir être amené à proposer des améliorations sur ce système d'attente. Vous aurez à définir les métriques qui vous semblent pertinentes pour prendre en compte les besoins de vos camarades étudiants de première année. **Votre travail devra se baser sur une enquête de terrain que vous ne pouvez ignorer dans tout travail d'ingénieur.**

---

## Parti pris

Dans la démarche qu'on propose, on cherchera à analyser le comportement d'un système d'attente par deux perspectives complémentaires : la compréhension des modèles théoriques simples, et la simulation maîtrisée de systèmes plus complexes. Ces deux perspectives sont reliées d'une part par la nécessité d'aborder la première pour réaliser la simulation des composants de la seconde et de l'autre par l'utilité de la seconde dans l'étude des comportements pathologiques de tous les modèles, y compris simples.

## Énoncé de la SAÉ

On propose, dans cette activité, de s'attarder sur l'infrastructure de correction automatique de l'École, la moulinette. Notre objectif est d'en effectuer une analyse sous l'angle des systèmes d'attente. Les éléments qui vous sont présentés ne constituent qu'une simplification de la réalité, mais l'ensemble des questionnements mis à votre disposition relève de considérations ayant été au cœur de son développement et des mises à jour des infrastructures attenantes.

Pour référence, une moulinette est une infrastructure logicielle qui permet l'exécution de tests unitaires sur un code fourni par un tiers. Ces tests unitaires décrivent les spécifications fonctionnelles et techniques attendues pour le code fourni, et leur exécution permet de fournir un retour au tiers sur la conformité du code.

Le travail attendu dans le cadre de ce projet doit être effectué en groupe de quatre à six étudiants. Les groupes inter-majeures sont bien sûr autorisés. L'évaluation de votre travail se fera lors d'une soutenance de 30 minutes par groupe, évaluée à l'aide d'une grille critériée mise à votre disposition en annexe. Pour toute question, n'hésitez pas à utiliser le forum Moodle destiné aux échanges avec vos enseignants.

Le sujet ne s'articule pas comme un format d'évaluation fermée comme on pourrait s'y attendre dans un contexte d'arrivée dans l'enseignement supérieur. Il prend une forme descriptive proche des constats préliminaires qu'on établit dans les phases d'analyse d'une problématique. C'est volontaire de notre part, **on attend de vous que vous soyez en mesure de proposer une modélisation du contexte, en vous appuyant sur des hypothèses que vous devriez expliciter.**

## Terminologie

### Qu'est-ce qu'un utilisateur ?

Dans ce contexte, un utilisateur est une personne ayant accès à l'infrastructure de correction dans le cadre d'une activité pédagogique spécifique. Cette personne peut effectuer deux actions :

- pousser son code sur l'infrastructure dans le cadre d'une mécanique standard de versionnage ;
- pousser un tag sur un commit pour déclencher l'exécution des test-suites associées à l'activité sur le code rendu, afin d'obtenir un retour sur sa conformité aux attentes.

### Qu'est-ce qu'une moulinette ?

Une moulinette est constituée formellement de :

- **une test-suite** : un ensemble de tests unitaires, éventuellement stratifiés si l'on souhaite n'exécuter qu'une sous-partie des tests pour un focus particulier ;
- **un niveau d'information de retour** : quel niveau d'information met-on à disposition des étudiants ? L'erreur précise avec une aide spécifique ? Un message de non-conformité rejetant le code ?
- **des ressources** : nombre de push tags autorisés au total, par heure, ou dans des plages horaires définies.

Le concepteur d'une activité moulinettée fournit une suite de tests unitaires, spécifie le type de retour souhaité et détermine le nombre maximal de tags par étudiant, ainsi que l'action du système lorsque ce maximum est atteint.

### Workflow nominal

Un étudiant code les réponses à des exercices (dans le cadre d'un atelier), des attendus (dans le cadre d'un projet) ou d'un TP (dans le cadre des enseignements pratiques) dans un repository git dédié. Dans le cadre de son travail, il peut adopter le workflow git de son choix et effectuer des commits et push sur les branches remotes, à condition de ne pas utiliser de tags.

Lorsqu'un tag est utilisé, une vérification est effectuée pour s'assurer qu'il correspond à un tag réservé. Si tel est le cas, la test-suite associée est exécutée selon le schéma du système d'attente (exécution immédiate, mise en attente dans une file dédiée, etc.). Le résultat de la test-suite est ensuite affiché à l'étudiant, selon les contraintes et le niveau d'information indiqué par les concepteurs de l'activité.

Les choix mentionnés dans le paragraphe précédent sont au cœur de l'analyse à réaliser ; **quelles options de système d'attente pour quelles contraintes imposées.**

## Étude de cas

L'étude d'un modèle de moulinettage implique des choix dépendants du contexte dans lequel le système est déployé. Les cas suivants vous sont présentés par ordre croissant de complexité, c'est-à-dire en fonction du nombre de paramètres et de dimensions à prendre en compte. Pour chacun d'eux, une analyse de comportement est attendue.

### Cas 1 — Waterfall

Dans ce modèle, tout agent de la population suit le processus suivant :

1. Un push tag permet à l'étudiant de placer son code dans une file d'attente FIFO infinie pour l'exécution de la test-suite associée : un nombre **K** de serveurs est disponible pour cette tâche.
2. Une fois la test-suite exécutée, le résultat est placé dans une file d'attente FIFO infinie gérée par un **serveur unique** pour l'envoi vers le front.

**Votre tâche :**

1. Proposez un système d'attente modélisant le contexte décrit ci-dessus. Effectuez quelques simulations pour analyser son comportement selon les paramètres en jeu.
2. Avec une augmentation significative du nombre d'étudiants, l'hypothèse de files d'attente infinies devient irréaliste. On note **k_s** et **k_f** les tailles respectives des files d'exécution et de renvoi de résultats. Si un push tag est refusé, l'étudiant reçoit un message d'erreur. Si le résultat d'un moulinettage est refusé dans la seconde file, l'étudiant reçoit un retour vide (« page blanche »).
   - Discutez des proportions de refus selon les paramètres.
3. Pour éviter la perte de données, un back-up des résultats de moulinettage est mis en place en amont de l'envoi vers la seconde file.
   - Quel changement cela opère-t-il sur la proportion de pages blanches ?
   - Quels problèmes peuvent surgir avec cette solution ?
   - Discutez des avantages d'un back-up aléatoire plutôt que systématique.
   - Calculez le temps de séjour moyen et la variance empirique dans ce modèle.

### Cas 2 — Channels and dams

On observe dans le modèle précédent que certaines populations d'étudiants ont des temps d'attente plus élevés que d'autres. En particulier, dans l'**Atelier C**, la population **ING** a des arrivées fréquentes, alors que la population **PREPA**, avec des rendus plus rares, occupe plus longtemps la moulinette.

**Votre tâche :**

1. Simulez les variations de temps de séjour par population décrites.
2. Pour réguler les moulinettages de la population ING, un blocage de la moulinette est introduit pour un temps **t_b**, puis ouvert pour **t_b / 2**, etc.
   - Comparez ce modèle avec le précédent en termes de temps de séjour.
   - Proposez un autre système d'attente pour minimiser le temps de séjour moyen pour les deux populations.

---

## Modalités d'évaluation

### Livrables à remettre

Dans le cadre de ce projet, vous allez vous voir proposer un certain nombre de scénarios relevant des systèmes d'attente. Nous attendons de vous une analyse du comportement de ces systèmes d'attente. Plus précisément, vous devez fournir, **pour chaque cas étudié** :

- le **code** permettant de les simuler ;
- une **analyse du comportement** de chaque cas traité, contenant au minimum :
  - (a) les paramètres en jeu ;
  - (b) le comportement du système d'attente en fonction des paramètres qui le définissent, notamment en ce qui concerne sa **stabilité** ;
  - (c) une évaluation du système au regard de **métriques standard** : nombre d'agents, temps de séjour, taux de blocage, etc. ;
  - (d) une **synthèse des résultats et des recommandations** pour des plages de paramètres permettant un comportement acceptable et efficace, incluant une **analyse des risques côté expérience utilisateur** ;
- les **résultats bruts des simulations** soutenant vos observations.

Nous souhaitons vous rappeler que les arguments que vous apporterez doivent être étayés par des éléments factuels et un travail de **benchmarking donnant lieu à des statistiques**. Une occurrence unique ou le résultat d'un seul test unitaire ne suffisent pas à appuyer une conclusion.

### Modalités de suivi et d'évaluation

- **évaluations formatives** (quiz Moodle, hors projet)
- deux séances de **coaching** de 30 min
- une **soutenance** de maximum **15 min** est à préparer, comprenant une synthèse de vos hypothèses, travaux et résultats. Le reste de l'échange (30 min au total) sera consacré à une séance de question / réponse avec le jury à propos de votre travail. Pour une vue des éléments qui y seront abordés, référez-vous à la grille d'évaluation (voir `GRILLE.md`).
- Texte Moodle (dates visiblement non mises à jour depuis l'an dernier, À VÉRIFIER) : « Vos jurys vous seront communiqués dès le 10/01/2025, date de rendu de vos travaux. Des créneaux de disponibilité seront mis à votre disposition pour que vous puissiez effectuer vos soutenances avec eux. Toutes les soutenances auront lieu au plus tôt le 06/01/2026 et au plus tard le 31/01/2026 […], et avant vos débuts de stages de fin d'études. »
  → Interprétation probable pour cette année : **rendu vers le 10/01/2027, soutenances en janvier 2027**. À confirmer auprès de l'enseignant.

### Critères d'évaluation (texte Moodle)

- Liste des compétences, des niveaux de compétences et des indicateurs de développement à l'observation dans le cadre de la SAÉ. Ces éléments sont contextualisés dans le cadre du référentiel de la formation.
- Grille critériée d'évaluation associée aux niveaux de compétences et indicateurs ci-dessus. → voir `GRILLE.md`
