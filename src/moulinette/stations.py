"""Files d'attente de la station d'exécution, une classe par discipline de service.

Interface commune : push(agent, now), pop(now) -> agent, len(q).
`cls[agent]` donne la population de l'agent, `t_entry[agent]` son entrée en file,
`key[agent]` sa durée de service (utilisée seulement par SJF).
"""
from __future__ import annotations

import heapq
from collections import deque


class FIFOQueue:
    def __init__(self) -> None:
        self.q: deque[int] = deque()

    def push(self, a: int, now: float) -> None:
        self.q.append(a)

    def pop(self, now: float) -> int:
        return self.q.popleft()

    def __len__(self) -> int:
        return len(self.q)


class ClassQueue:
    """Une sous-file FIFO par population, et une règle de choix entre les têtes de file.

    policy :
      - "priority" : priorité stricte non préemptive selon `order` (rang 0 servi d'abord) ;
      - "rr"       : tourniquet (round-robin) entre populations non vides ;
      - "aging"    : priorité avec vieillissement, on sert la tête qui maximise
                     (now - t_entry) + bonus[classe]. bonus = 0 partout -> FIFO entre têtes ;
                     bonus -> +inf pour une classe -> priorité stricte.
    """

    def __init__(self, n_cls: int, policy: str, cls, t_entry, order=None, bonus=None) -> None:
        self.subs = [deque() for _ in range(n_cls)]
        self.policy = policy
        self.cls = cls
        self.t_entry = t_entry
        self.order = list(order) if order is not None else list(range(n_cls))
        self.bonus = list(bonus) if bonus is not None else [0.0] * n_cls
        self.n = 0
        self.rr_next = 0

    def push(self, a: int, now: float) -> None:
        self.subs[self.cls[a]].append(a)
        self.n += 1

    def pop(self, now: float) -> int:
        subs = self.subs
        if self.policy == "priority":
            for c in self.order:
                if subs[c]:
                    break
        elif self.policy == "rr":
            k = len(subs)
            for d in range(k):
                c = (self.rr_next + d) % k
                if subs[c]:
                    break
            self.rr_next = (c + 1) % k
        else:  # aging : le plus grand (attente + bonus) gagne
            best, c = -float("inf"), -1
            for k, s in enumerate(subs):
                if s:
                    score = (now - self.t_entry[s[0]]) + self.bonus[k]
                    if score > best:
                        best, c = score, k
        self.n -= 1
        return subs[c].popleft()

    def __len__(self) -> int:
        return self.n


class SJFQueue:
    """Shortest Job First non préemptif sur la durée réelle (oracle : borne de référence)."""

    def __init__(self, key) -> None:
        self.h: list[tuple[float, int]] = []
        self.key = key

    def push(self, a: int, now: float) -> None:
        heapq.heappush(self.h, (self.key[a], a))

    def pop(self, now: float) -> int:
        return heapq.heappop(self.h)[1]

    def __len__(self) -> int:
        return len(self.h)
