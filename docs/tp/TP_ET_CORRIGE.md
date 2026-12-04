# TP « Simuler des files d'attente – démarche naïve » + corrigé officiel

> Source : notebooks Moodle « TP - Simuler une file dattente.ipynb » et
> « TP - Simuler une file dattente - corrige.ipynb » (section 4 du cours). Contenu reproduit
> fidèlement (code du corrigé intégral pour les classes clés, sorties non incluses).
> **Usage pour le projet** : c'est le style de code et le vocabulaire que les enseignants connaissent
> (dataframe `tops`, colonnes `t_arval_queue`, `t_arval_srv`, `t_depart_sys`, stats
> `mean_sojourn_time`, `blocked_proportion`…). Le projet doit **aller au-delà** (multi-stations,
> event-driven, réplications, IC), mais réutiliser ce vocabulaire facilite la lecture par le jury.
> Le corrigé lui-même dit que son code est « volontairement plus technique » et qu'il faut l'adapter
> « pour un code plus complet, élégant et précis ».

## Énoncé du TP (résumé fidèle)

Introduction : l'étude des systèmes d'attente ne peut se contenter d'un travail d'analyse théorique ; ces analyses sont souvent non disponibles et nécessitent un savoir-faire mathématique expert. La simulation apporte un premier regard, souvent suffisant pour un choix en première approximation, et au minimum une meilleure qualification des variables en jeu.

- **Générer de l'aléatoire** : `rng = np.random.default_rng(seed=42)` pour la reproductibilité ; `rng.exponential(1/l, 10)` — attention, le paramètre de `rng.exponential` est 1/λ.
- **Modèle de travail** : un **Agent** (client) a `id` (index de ligne), `t_arval_queue` (arrivée dans le système), `t_arval_srv` (accès au serveur), `t_depart_sys` (départ du système). Les agents sont les lignes d'un dataframe `tops` (« tops d'un chronomètre »). On peut y ajouter des colonnes d'un autre ordre.
- **M/M/1** : classe `mm1(lamda, mu, gen, test_z=100)` avec `run()`, `counts(t_intervals)` (dataframe indexé par le temps : `ag_in_sys`, `ag_in_queue`, `ag_in_service`) et `stats()` (`mean_sojourn_time`, `mean_waiting_time`, `mean_service_time`). Questions : 1. implémenter ; 2. simuler et tracer (code matplotlib fourni, 3 sous-graphes en escalier) ; 3. comparer à la théorie.
- **M/M/1/K** : 1. quels comportements absents de M/M/1 veut-on retrouver ? 2. adapter en `mm1k` ; 3. comparer à la théorie ; 4. étudier l'impact de différentes politiques de priorisation.
- **Files déterministes** : 1. simuler D/D/1/K ; 2. taux de refus et taux de saturation en fonction des pas d'inter-arrivée et de service ; 3. que peut-on en dire ?

## Corrigé — réponses textuelles

- **M/M/1 Q3** : le temps de séjour moyen devrait être du même ordre que 1/(μ−λ). Avec quelques simulations on est du même ordre mais ce n'est pas une égalité. *Pour statuer, il faut effectuer suffisamment de simulations et regarder les moyennes des temps de séjour sur des échantillons suffisamment grands.*
- **M/M/1/K Q1** : dans une file finie, on s'attend à une information sur la **saturation** et le **refus d'accès** au système à l'entrée.
- **M/M/1/K Q3** : (le corrigé affiche E_T = (1/μ)/(1−λ/μ), i.e. la formule M/M/1 — approximation valable seulement si le blocage est négligeable ; la formule exacte M/M/1/K est dans `THEORIE_FILES_ATTENTE.md`). *Pour vérifier la cohérence d'un résultat théorique avec la simulation, il faut un travail de consolidation à travers une série de simulations et des tests statistiques sur la distribution des moyennes de séjour.*
- **M/M/1/K Q4** : passer par un modèle qui permet de qualifier la politique de priorisation → classe `QS` modulable en fin de notebook, « il vous revient de la faire évoluer ».
- **D/D/1/K Q2-3** : taux de blocage = `blocked_proportion` ; taux de saturation = proportion du temps d'observation où le système contient le nombre maximal d'agents : `(dd1k_counts['ag_in_sys'] == queue_size + 1).sum() / dd1k_counts.shape[0]`. **La saturation du système ne correspond pas au taux de blocage.** (paramètres d'exemple : `arval_freq = 0.0045`, `service_time = 0.01`, `queue_size = 1`, `size = 100`)

Paramètres d'exemple du corrigé : M/M/1 `lamda=5, mu=10, size=100` ; M/M/1/K `lamda=10, mu=30, queue_size=2, size=100` ; QS `arval_dist = lambda size: rng.exponential(1./20, size=size)`, `srv_dist = lambda: rng.exponential(1./20)`, `srv_nb=1`, `queue_size=2`.

## Corrigé — code `mm1.run` (cœur de la récurrence de Lindley)

```python
def run(self):
    tops, gen, lamda, test_z = self.tops, self.gen, self.lamda, self.test_z
    tops.loc[0, 't_arval_queue'] = gen.exponential(1./lamda)
    for agent_ix in range(1, test_z):
        tops.loc[agent_ix, 't_arval_queue'] = tops.loc[agent_ix - 1, 't_arval_queue'] + gen.exponential(1./lamda)
    tops.loc[0, 't_arval_srv'] = tops.loc[0, 't_arval_queue']
    tops.loc[0, 't_depart_sys'] = tops.loc[0, 't_arval_srv'] + gen.exponential(1./mu)   # NB : 'mu' global dans le corrigé (bug : self.mu)
    for agent_ix in range(1, test_z):
        if tops.loc[agent_ix, 't_arval_queue'] > tops.loc[agent_ix - 1, 't_depart_sys']:
            tops.loc[agent_ix, 't_arval_srv'] = tops.loc[agent_ix, 't_arval_queue']      # serveur libre
        else:
            tops.loc[agent_ix, 't_arval_srv'] = tops.loc[agent_ix - 1, 't_depart_sys']   # serveur occupé
        tops.loc[agent_ix, 't_depart_sys'] = tops.loc[agent_ix, 't_arval_srv'] + gen.exponential(1./mu)
    tops['t_sojourn'] = tops['t_depart_sys'] - tops['t_arval_queue']
    tops['t_waiting'] = tops['t_arval_srv'] - tops['t_arval_queue']
    tops['t_service'] = tops['t_depart_sys'] - tops['t_arval_srv']
```

`compute_counts(nb_tops)` : grille `t_range = np.linspace(0., tops['t_depart_sys'].max(), nb_tops)` et pour chaque t :
`ag_in_sys = ((t >= t_arval_queue) & (t <= t_depart_sys)).sum()`, `ag_in_queue = ((t >= t_arval_queue) & (t <= t_arval_srv)).sum()`, `ag_in_service = ((t > t_arval_srv) & (t <= t_depart_sys)).sum()`.
(⚠ échantillonnage sur une grille : approximation ; préférer l'intégrale exacte des fonctions en escalier pour E[N].)

`compute_stats()` : moyennes de `t_sojourn`, `t_waiting`, `t_service` sur `test_z` agents.

## Corrigé — `mm1k.run` (blocage)

Même génération d'arrivées. Puis :
```python
granted_ix = [0]
current_ix = 1
while current_ix < test_z:
    in_system = (tops.loc[0:current_ix - 1, 't_depart_sys'] > tops.loc[current_ix, 't_arval_queue']).sum()
    if queue_z is not None and in_system > queue_z:      # système saturé
        tops.loc[current_ix, 't_depart_sys'] = -1        # convention : -1 = agent bloqué
        tops.loc[current_ix, 't_arval_srv'] = -1
        current_ix += 1
        continue
    previously_granted_ix = granted_ix[-1]
    if tops.loc[current_ix, 't_arval_queue'] > tops.loc[previously_granted_ix, 't_depart_sys']:
        tops.loc[current_ix, 't_arval_srv'] = tops.loc[current_ix, 't_arval_queue']
    else:
        tops.loc[current_ix, 't_arval_srv'] = tops.loc[previously_granted_ix, 't_depart_sys']
    tops.loc[current_ix, 't_depart_sys'] = tops.loc[current_ix, 't_arval_srv'] + gen.exponential(1./mu)
    granted_ix.append(current_ix)
    current_ix += 1
tops['t_sojourn'] = np.where(tops['t_depart_sys'] == -1, 0, tops['t_depart_sys'] - tops['t_arval_queue'])
tops['t_waiting'] = np.where(tops['t_depart_sys'] == -1, 0, tops['t_arval_srv'] - tops['t_arval_queue'])
tops['t_service'] = np.where(tops['t_depart_sys'] == -1, 0, tops['t_depart_sys'] - tops['t_arval_srv'])
tops['blocked'] = tops['t_depart_sys'] == -1
tops['waited'] = tops['t_waiting'] > 0
```
Stats : `mean_sojourn_time`, `mean_waiting_time`, `mean_service_time` (divisés par le nombre de non-bloqués), `waiting_proportion = waited.sum()/(~blocked).sum()`, `blocked_proportion = blocked.sum()/test_z`.
(⚠ la condition `in_system > queue_z` signifie que `queue_z` compte les places d'attente, capacité totale = queue_z + 1 serveur — d'où `queue_size + 1` dans le calcul de saturation.)

`dd1k` : identique à `mm1k` avec `t_arval_queue = np.arange(0., test_z*arval_freq, arval_freq)` et un service constant `service_time`.

## Corrigé — « Un code plus modulable » : classes `Wline`, `InService`, `QS`

Description officielle :
- `test_size` : taille de l'échantillon d'agents tests.
- `arval_dist` : distribution des inter-arrivées (initialise `t_arval_queue`).
- `srv_dist` : distribution des services.
- `tops` : dataframe des agents, enrichi par `posttreat`.
- `Wline` (file d'attente, « sert plutôt comme un tag ») : `size` (None si infinie), `queue` (liste d'ids en attente), `populate`, `pop` (renvoie la tête de file selon la **politique de priorité** choisie, la supprime).
- `InService` (serveurs) : `nb`, `server` (liste des agents en service, indexée 0..nb−1), `full()`, `leaving(tops)` (renvoie (index serveur, agent) quittant au plus tôt).
- `pretreat` (génère les arrivées), `run` (exécution d'un batch), `posttreat` (stats par agent), `timeline` (processus N(t) + statistiques standard dont `servers_max_usage`).

```python
class Wline():
    def __init__(self, size=None, policy=(lambda x: 0)):
        self.size = size
        self.next = policy            # policy(queue) -> index de l'agent à servir (0 = FIFO)
    def populate(self, queue):
        self.queue = queue
    def pop(self):
        pop_ix = self.next(self.queue)
        pop_val = None
        if -1 < pop_ix < len(self.queue):
            pop_val = self.queue[pop_ix]
            self.queue.pop(pop_ix)
        return pop_val

class InService():
    def __init__(self, nb=1, dist=None):
        self.nb = nb
        self.server = [None]*nb
        self.dist = dist
    def full(self):
        return not (None in self.server)
    def leaving(self, tops):
        agent_id = None
        if not self.full():
            srv_ix = self.server.index(None)
        else:
            agent_id = tops.loc[self.server, 't_depart_sys'].astype(float).idxmin()
            srv_ix = self.server.index(agent_id)
        return srv_ix, agent_id

class QS():
    def __init__(self, arval_dist, srv_dist, servers_nb, queue_size=None, policy=lambda x: 0, test_size=100):
        self.arval_dist, self.srv_dist = arval_dist, srv_dist
        self.srv_z = servers_nb
        self.queue_z = queue_size if queue_size else test_size
        self.test_z = test_size
        self.wline = Wline(size=queue_size, policy=policy)
        self.inservice = InService(nb=servers_nb, dist=srv_dist)
        self.tops = pd.DataFrame(np.empty((test_size, 3), dtype=object),
                                 columns=['t_arval_queue', 't_arval_srv', 't_depart_sys'])
    def pretreat(self):
        tops = self.tops
        t_interarvals = self.arval_dist(size=(self.test_z))
        tops.loc[0, 't_arval_queue'] = t_interarvals[0]
        for agent in range(1, self.test_z):
            tops.loc[agent, 't_arval_queue'] = tops.loc[agent - 1, 't_arval_queue'] + t_interarvals[agent]
    def run(self):
        wline, inservice, tops = self.wline, self.inservice, self.tops
        wline.queue = list(tops.loc[0:0].index)
        buffer_ix = 1
        while buffer_ix < self.test_z:
            _next = wline.pop()
            if _next is not None:
                tops.loc[_next, 't_arval_srv'] = tops.loc[_next, 't_arval_queue']
                srv_ix, dept_ag = inservice.leaving(tops)
                inservice.server[srv_ix] = _next
                if dept_ag is not None:
                    if tops.loc[_next, 't_arval_queue'] < tops.loc[dept_ag, 't_depart_sys']:
                        tops.loc[_next, 't_arval_srv'] = tops.loc[dept_ag, 't_depart_sys']
                tops.loc[_next, 't_depart_sys'] = tops.loc[_next, 't_arval_srv'] + inservice.dist()
            in_system = (tops.loc[0:buffer_ix - 1, 't_depart_sys'] > tops.loc[buffer_ix, 't_arval_queue']).sum()
            if self.queue_z is not None and in_system >= self.queue_z + self.inservice.nb:
                tops.loc[buffer_ix, 't_depart_sys'] = -1
            else:
                wline.queue.append(buffer_ix)
            buffer_ix += 1
    # posttreat : mêmes colonnes t_sojourn / t_waiting / t_service / blocked / waited que mm1k
    # timeline(t_delation=2) : processus N(t) sur np.linspace(0, max depart, t_delation*test_z) + stats :
    #   mean_sojourn_time, mean_waiting_time, mean_service_time, waiting_proportion, blocked_proportion,
    #   servers_max_usage = (process['ag_in_service'] == nb).sum() / (t_delation*test_z - 1)
```

### Limites connues du code du corrigé (à corriger dans le projet, et à mentionner)
- Boucles `tops.loc` en Python + dtype `object` : **très lent** → impossible de faire des milliers de réplications. Utiliser numpy vectorisé (récurrence de Lindley) ou un simulateur à événements discrets (`heapq`).
- `QS.run` traite les agents « à la volée » sans horloge globale : la politique de priorité ne voit que les agents déjà ajoutés à la file, pas l'état réel au temps t (approximation naïve, assumée par le titre du TP).
- Pas de warm-up, pas de réplications, pas d'IC : précisément ce que le CM « Simulation, benchmarking et démarche statistique » demande d'ajouter.
- `counts` par échantillonnage sur grille → approximatif.
