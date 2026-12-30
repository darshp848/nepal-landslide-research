"""Which action is worth taking at which false-alarm rate."""
import json

import pytest

from valleyalarm import actions
from valleyalarm.config import data_text

ROAD = dict(code="ROAD", name="close road", level=1, cost=2.0, benefit=100.0, lead_min=5, tolerable_false_per_year=6)


def test_break_even_by_hand():
    # 0.1 collapses a year, 80 % caught, each caught one saves 100 and costs 2 to act on:
    # gain 0.08 * 98 = 7.84 a year, so 3.92 false alarms at cost 2 each eat it up
    assert actions.break_even(ROAD, events_per_year=0.1, p_caught=0.8) == pytest.approx(3.92)


def test_net_gain_is_zero_at_break_even_and_negative_above():
    f = actions.break_even(ROAD, 0.1, 0.8)
    assert actions.net_gain(ROAD, f, 0.1, 0.8) == pytest.approx(0)
    assert actions.net_gain(ROAD, f + 1, 0.1, 0.8) < 0 < actions.net_gain(ROAD, f - 1, 0.1, 0.8)


def test_action_that_costs_more_than_it_saves_is_never_worth_it():
    assert actions.break_even(dict(ROAD, benefit=1.0), 0.1, 0.8) == 0


def test_limit_is_the_smaller_of_break_even_and_what_people_accept():
    r = actions.table([ROAD, dict(ROAD, code="B", tolerable_false_per_year=1)], 0.1, {1: 0.8}, {1: 2.0})
    assert [x["limit_per_year"] for x in r] == [pytest.approx(3.92), 1]
    assert [x["worth_it"] for x in r] == [True, False]


def test_shipped_values_are_marked_as_placeholders_for_both_levels():
    raw = json.loads(data_text("actions.json"))
    assert raw["placeholder"] is True and "local authorities" in raw["note"]
    t = actions.load_actions()
    assert {a["level"] for a in t["actions"]} == {1, 2}
    assert "PLACEHOLDER" in actions.as_text(t, actions.table(t["actions"], t["events_per_year"], {1: .5, 2: .5}, {1: 1, 2: 1}))


def test_real_values_need_a_name_and_a_date(tmp_path):
    raw = json.loads(data_text("actions.json"))
    raw["placeholder"] = False
    p = tmp_path / "a.json"
    p.write_text(json.dumps(raw))
    with pytest.raises(ValueError, match="set_by"):
        actions.load_actions(p)
