from __future__ import annotations

START_ELO = 1200
K = 32


def expected(a: float, b: float) -> float:
    return 1.0 / (1.0 + 10 ** ((b - a) / 400.0))


def update(ra: float, rb: float, winner: str) -> tuple[float, float]:
    ea = expected(ra, rb)
    eb = expected(rb, ra)
    if winner == "a":
        sa, sb = 1.0, 0.0
    elif winner == "b":
        sa, sb = 0.0, 1.0
    else:  # draw
        sa, sb = 0.5, 0.5
    return ra + K * (sa - ea), rb + K * (sb - eb)


def next_pair(
    ids: list[str], elos: dict[str, float], counts: dict[str, int]
) -> tuple[str, str] | None:
    if len(ids) < 2:
        return None
    # least-compared item first (ties broken by id for determinism)
    anchor = min(ids, key=lambda i: (counts.get(i, 0), i))
    others = [i for i in ids if i != anchor]
    anchor_elo = elos.get(anchor, START_ELO)
    # closest elo, preferring under-compared (ties broken by id)
    other = min(
        others,
        key=lambda i: (counts.get(i, 0), abs(elos.get(i, START_ELO) - anchor_elo), i),
    )
    return anchor, other
