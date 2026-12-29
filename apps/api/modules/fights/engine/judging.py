from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum


class DecisionMethod(str, Enum):
    UNANIMOUS = "DECISION_UNANIMOUS"
    SPLIT = "DECISION_SPLIT"
    DRAW = "DRAW"


@dataclass(frozen=True)
class JudgeCard:
    judge_index: int
    score_a: int
    score_b: int
    winner_id: str | None


@dataclass(frozen=True)
class DecisionResult:
    method: DecisionMethod
    winner_id: str | None
    cards: tuple[JudgeCard, ...]


def score_three_judges(
    rng: random.Random,
    fighter_a_id: str,
    fighter_b_id: str,
    round_edges_a: list[float],
    deductions_a: int = 0,
    deductions_b: int = 0,
) -> DecisionResult:
    cards: list[JudgeCard] = []
    wins_a = 0
    wins_b = 0

    for j in range(3):
        total_a = 0
        total_b = 0
        bias = rng.gauss(0.0, 0.04)

        for edge in round_edges_a:
            adj = edge + bias + rng.gauss(0.0, 0.09)
            if adj >= 0.55:
                ra, rb = 10, 8
            elif adj >= 0.02:
                ra, rb = 10, 9
            elif adj <= -0.55:
                ra, rb = 8, 10
            elif adj <= -0.02:
                ra, rb = 9, 10
            else:
                ra, rb = 10, 10
            total_a += ra
            total_b += rb

        total_a -= max(0, int(deductions_a))
        total_b -= max(0, int(deductions_b))

        if total_a > total_b:
            winner = fighter_a_id
            wins_a += 1
        elif total_b > total_a:
            winner = fighter_b_id
            wins_b += 1
        else:
            winner = None

        cards.append(JudgeCard(judge_index=j + 1, score_a=total_a, score_b=total_b, winner_id=winner))

    if wins_a >= 2:
        method = DecisionMethod.SPLIT if wins_b == 1 else DecisionMethod.UNANIMOUS
        return DecisionResult(method=method, winner_id=fighter_a_id, cards=tuple(cards))
    if wins_b >= 2:
        method = DecisionMethod.SPLIT if wins_a == 1 else DecisionMethod.UNANIMOUS
        return DecisionResult(method=method, winner_id=fighter_b_id, cards=tuple(cards))

    total_edge = sum(round_edges_a)
    if abs(total_edge) < 0.04 and rng.random() < 0.5:
        return DecisionResult(method=DecisionMethod.DRAW, winner_id=None, cards=tuple(cards))

    winner_id = fighter_a_id if total_edge >= 0 else fighter_b_id
    return DecisionResult(method=DecisionMethod.UNANIMOUS if abs(total_edge) >= 0.25 else DecisionMethod.SPLIT, winner_id=winner_id, cards=tuple(cards))
