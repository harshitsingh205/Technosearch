from technosearch.scoring import estimate_readiness, normalise_signals, weighted_score, TRL_WEIGHTS


def test_weights_sum_to_one():
    from technosearch.scoring import MRL_WEIGHTS
    assert abs(sum(TRL_WEIGHTS.values()) - 1) < 1e-9
    assert abs(sum(MRL_WEIGHTS.values()) - 1) < 1e-9


def test_empty_company_is_lowest_level():
    assert estimate_readiness({"founded_year": 2026}) == (1, 1)


def test_mature_company_scores_high():
    trl, mrl = estimate_readiness(dict(
        founded_year=2005, publications=40, patents=20, public_product=1, pilot_deployment=1,
        mfg_partnerships=6, production_scale=1, funding_stage="growth", team_size=500))
    assert (trl, mrl) == (9, 10)


def test_scores_within_range_and_monotonic():
    base = dict(founded_year=2020, publications=2)
    better = {**base, "public_product": 1, "pilot_deployment": 1}
    t0, _ = estimate_readiness(base)
    t1, _ = estimate_readiness(better)
    assert 1 <= t0 <= t1 <= 9


def test_manufacturing_signals_drive_mrl():
    a = estimate_readiness(dict(founded_year=2020, public_product=1))
    b = estimate_readiness(dict(founded_year=2020, public_product=1, mfg_partnerships=5, production_scale=1))
    assert b[1] > a[1]
