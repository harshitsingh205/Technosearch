"""Interpretable weighted rule-based TRL (1-9) and MRL (1-10) estimator (paper Eq. 2).

R = clip( sum_i w_i * s_i ), then mapped linearly onto the TRL or MRL range.
Every signal s_i is normalised to [0, 1]; weights are configurable.
"""
from __future__ import annotations

FUNDING_STAGES = ["none", "seed", "series_a", "series_b", "growth"]

# Research output weighs on lower/mid TRL, product/pilot on mid/high TRL,
# manufacturing signals on MRL; age, funding and team size are secondary
# signals (paper Sec. VI).
TRL_WEIGHTS = {
    "publications": 0.15, "patents": 0.15, "public_product": 0.30,
    "pilot_deployment": 0.20, "production_scale": 0.10,
    "age": 0.04, "funding": 0.03, "team_size": 0.03,
}
MRL_WEIGHTS = {
    "mfg_partnerships": 0.30, "production_scale": 0.30, "pilot_deployment": 0.10,
    "public_product": 0.15, "funding": 0.05, "age": 0.05, "team_size": 0.05,
}
TRL_RANGE = (1, 9)
MRL_RANGE = (1, 10)


def _clip(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def normalise_signals(raw: dict, current_year: int = 2026) -> dict:
    """Map raw observable facts about a company to signals in [0, 1]."""
    founded = int(raw.get("founded_year") or current_year)
    stage = raw.get("funding_stage") or "none"
    stage_idx = FUNDING_STAGES.index(stage) if stage in FUNDING_STAGES else 0
    return {
        "publications": _clip(int(raw.get("publications") or 0) / 20),
        "patents": _clip(int(raw.get("patents") or 0) / 10),
        "public_product": 1.0 if int(raw.get("public_product") or 0) else 0.0,
        "pilot_deployment": 1.0 if int(raw.get("pilot_deployment") or 0) else 0.0,
        "production_scale": 1.0 if int(raw.get("production_scale") or 0) else 0.0,
        "mfg_partnerships": _clip(int(raw.get("mfg_partnerships") or 0) / 5),
        "age": _clip((current_year - founded) / 15),
        "funding": stage_idx / (len(FUNDING_STAGES) - 1),
        "team_size": _clip(int(raw.get("team_size") or 0) / 200),
    }


def weighted_score(signals: dict, weights: dict) -> float:
    total = sum(weights.values())
    return _clip(sum(w * signals.get(k, 0.0) for k, w in weights.items()) / total)


def to_level(score: float, level_range: tuple[int, int]) -> int:
    lo, hi = level_range
    return int(max(lo, min(hi, lo + round(score * (hi - lo)))))


def estimate_readiness(raw: dict, current_year: int = 2026,
                       trl_weights: dict | None = None,
                       mrl_weights: dict | None = None) -> tuple[int, int]:
    """Return (TRL 1-9, MRL 1-10) estimated from public signals."""
    s = normalise_signals(raw, current_year)
    trl = to_level(weighted_score(s, trl_weights or TRL_WEIGHTS), TRL_RANGE)
    mrl = to_level(weighted_score(s, mrl_weights or MRL_WEIGHTS), MRL_RANGE)
    return trl, mrl
