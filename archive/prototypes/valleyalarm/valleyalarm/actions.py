"""Which pre-agreed action belongs to which level, and how many false alarms it can stand.

Simple cost-loss arithmetic (an old idea from weather forecasting). In one year there are `events` collapses, a
share `p_caught` of them raises the level in time, and `false` false alarms. Acting costs `cost` every time and
saves `benefit` when the alarm was true. Lost trust is not priced here; `tolerable_false_per_year` stands for it.
"""
from __future__ import annotations

import json
from pathlib import Path

from .config import data_text


def load_actions(path=None):
    t = json.loads(data_text("actions.json") if path is None else Path(path).read_text(encoding="utf-8"))
    if not t["placeholder"] and not (t.get("set_by") and t.get("set_on")):
        raise ValueError("real values need set_by and set_on: who agreed to them, and when")
    return t


def net_gain(a, false_per_year, events_per_year, p_caught):
    """Expected gain per year of taking this action at every alarm of its level."""
    true = events_per_year * p_caught
    return true * (a["benefit"] - a["cost"]) - false_per_year * a["cost"]


def break_even(a, events_per_year, p_caught):
    """False alarms per year above which the action costs more than it saves."""
    return max(0.0, events_per_year * p_caught * (a["benefit"] / a["cost"] - 1))


def table(actions, events_per_year, p_caught, false_per_year):
    """p_caught and false_per_year are given per level: {1: ..., 2: ...}."""
    out = []
    for a in actions:
        b = break_even(a, events_per_year, p_caught[a["level"]])
        limit = min(b, a["tolerable_false_per_year"])
        f = false_per_year[a["level"]]
        out.append(dict(code=a["code"], name=a["name"], level=a["level"], break_even_per_year=b, tolerable_per_year=a["tolerable_false_per_year"],
                        limit_per_year=limit, false_per_year=f, worth_it=f <= limit))
    return out


def as_text(t, rows):
    head = "PLACEHOLDER VALUES, invented for illustration. " + t["note"] if t["placeholder"] else f"Values set by {t['set_by']} on {t['set_on']}."
    lines = [head, "", f"{'level':5s} {'action':48s} {'pays below':>11s} {'accepted':>9s} {'now':>7s}  false alarms per year"]
    for r in rows:
        lines.append(f"{r['level']:<5d} {r['name']:48s} {r['break_even_per_year']:11.2f} {r['tolerable_per_year']:9.1f} {r['false_per_year']:7.2f}  "
                     + ("within the limit" if r["worth_it"] else "TOO MANY FALSE ALARMS for this action"))
    return "\n".join(lines)
