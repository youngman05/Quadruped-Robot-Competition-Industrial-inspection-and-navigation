"""ROS-independent competition task selection helpers."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, Sequence, Tuple


ZONE_LETTERS: Tuple[str, ...] = tuple("ABCD")


@dataclass(frozen=True)
class ZoneAssessment:
    letter: str
    abnormal: bool
    confidence: float = 0.0


def normalize_zone_order(values: Sequence[str]) -> Tuple[str, ...]:
    try:
        order = tuple(str(value).strip().upper() for value in values)
    except TypeError as exc:
        raise ValueError(
            "abnormal_zone_fallback_order must be a permutation of A/B/C/D"
        ) from exc
    if len(order) != len(ZONE_LETTERS) or set(order) != set(ZONE_LETTERS):
        raise ValueError("abnormal_zone_fallback_order must be a permutation of A/B/C/D")
    return order


def freeze_two_zone_tasks(
    assessments: Iterable[ZoneAssessment],
    fallback_order: Sequence[str] = ZONE_LETTERS,
) -> Tuple[str, str]:
    """Freeze exactly two confirmed abnormal zones in physical A-D order.

    ``fallback_order`` remains accepted for configuration/API compatibility,
    but never supplies unconfirmed targets or changes the physical order.
    Ambiguous counts and invalid assessments fail closed.
    """

    normalize_zone_order(fallback_order)
    abnormal = []
    seen = set()
    for assessment in assessments:
        letter = str(assessment.letter).strip().upper()
        if letter not in ZONE_LETTERS:
            raise ValueError("zone assessment letter must be A/B/C/D")
        if letter in seen:
            raise ValueError("zone assessments must not contain duplicates")
        if not isinstance(assessment.abnormal, bool):
            raise ValueError("zone assessment abnormal flag must be a confirmed boolean")
        try:
            confidence = float(assessment.confidence)
        except (OverflowError, TypeError, ValueError) as exc:
            raise ValueError(
                "zone assessment confidence must be finite and non-negative"
            ) from exc
        if not math.isfinite(confidence) or confidence < 0.0:
            raise ValueError("zone assessment confidence must be finite and non-negative")
        seen.add(letter)
        if assessment.abnormal:
            abnormal.append(letter)

    if len(abnormal) != 2:
        raise ValueError(
            "exactly two confirmed abnormal zones are required; got %d"
            % len(abnormal)
        )
    selected = sorted(abnormal, key=ZONE_LETTERS.index)
    return selected[0], selected[1]
