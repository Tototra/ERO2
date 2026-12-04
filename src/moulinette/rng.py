"""Common Random Numbers : un générateur indépendant par flux aléatoire.

Chaque réplication b d'une campagne utilise SeedSequence([seed, b]) ; les flux sont
dérivés par spawn dans un ordre FIXE, indépendant du scénario. Deux scénarios comparés
avec la même (seed, b) voient donc exactement les mêmes instants d'arrivée et les mêmes
durées de service par agent (CRN), ce qui rend les comparaisons appariées très précises.
"""
from __future__ import annotations

import numpy as np

MAX_POP = 4
# Flux par population (ordre figé : ne jamais réordonner, sinon les CRN historiques changent)
PER_POP = ("arrival", "exec", "front", "backup_coin", "backup_time", "retag_coin")
GLOBAL = ("retry",)
STREAMS = tuple(f"{s}_{p}" for p in range(MAX_POP) for s in PER_POP) + GLOBAL


def make_streams(seed: int, rep: int) -> dict[str, np.random.Generator]:
    children = np.random.SeedSequence([int(seed), int(rep)]).spawn(len(STREAMS))
    return {name: np.random.default_rng(c) for name, c in zip(STREAMS, children)}
