import pytest
from technosearch import db
from technosearch.search import Engine, parse_query
from technosearch.api import DEFAULT_DATA


@pytest.fixture(scope="module")
def engine():
    conn = db.connect()
    db.load_csv(conn, DEFAULT_DATA)
    return Engine(conn)


def test_parse_trl_above():
    text, f = parse_query("quantum computing companies with TRL above 6")
    assert f == {"trl_min": 7} and "TRL" not in text and "quantum" in text


def test_parse_ranges():
    assert parse_query("robots MRL between 3 and 6")[1] == {"mrl_min": 3, "mrl_max": 6}
    assert parse_query("chips TRL at most 5")[1] == {"trl_max": 5}
    assert parse_query("chips MRL under 4")[1] == {"mrl_max": 3}


def test_tc01_domain_keyword_only(engine):
    res = engine.search("quantum")
    assert res and all("Quantum" in r["domain"] or "quantum" in r["description"].lower() for r in res)


def test_tc02_nl_query_with_trl_condition(engine):
    res = engine.search("quantum technology companies with TRL above 4")
    assert res and all(r["trl"] > 4 for r in res)
    assert all(r["domain"] == "Quantum Technology" for r in res)


def test_tc03_framework_filter_no_match(engine):
    assert engine.search("", framework="NoSuchFramework") == []


def test_framework_filter_match(engine):
    res = engine.search("", framework="ros 2")
    assert res and all("ROS 2" in r["frameworks"] for r in res)


def test_explicit_args_override_parsed(engine):
    res = engine.search("robotics TRL above 8", trl_min=1)
    assert any(r["trl"] <= 8 for r in res)
