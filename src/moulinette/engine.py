"""Moteur à événements discrets minimal : échéancier (heapq) avec départage stable.

Le compteur `seq` garantit qu'à date égale les événements sortent dans l'ordre où ils ont
été programmés (déterminisme, donc reproductibilité à seed fixée).
"""
from __future__ import annotations

import heapq
import itertools
import math


class EventQueue:
    __slots__ = ("_heap", "_seq")

    def __init__(self) -> None:
        self._heap: list[tuple[float, int, int, int]] = []
        self._seq = itertools.count()

    def push(self, t: float, kind: int, agent: int) -> None:
        heapq.heappush(self._heap, (t, next(self._seq), kind, agent))

    def pop(self) -> tuple[float, int, int, int]:
        return heapq.heappop(self._heap)

    def next_time(self) -> float:
        return self._heap[0][0] if self._heap else math.inf

    def __len__(self) -> int:
        return len(self._heap)
