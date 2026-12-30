"""Smoke tests pinning the four headline numbers from the README.

These exercise the full pymprog solve path and catch regressions in either
the model formulation or the underlying GLPK behaviour.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Ensure the repo root is importable when pytest runs from anywhere.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import case1
import case2
import run
from dsm import InfeasibleError, derive_rt2, solve_dsm


@pytest.mark.parametrize(
    "module, rt1, lamda, expected_objective, expected_rt2",
    [
        (case1, 10, 0.42, 111.0, 18),
        (case1, 8, 0.42, 53.0, 18),
        (case2, 10, 0.6, 114.0, 16),
        (case2, 8, 0.6, 78.0, 16),
    ],
    ids=["case1-rt1=10", "case1-rt1=8", "case2-rt1=10", "case2-rt1=8"],
)
def test_readme_headline_numbers(module, rt1, lamda, expected_objective, expected_rt2):
    result = solve_dsm(module.TIME, module.DEMAND, P=module.P, rt1=rt1, lamda=lamda)
    assert result.objective == expected_objective
    assert result.rt2 == expected_rt2
    assert sum(result.ambulances_per_station) <= module.P


def test_derive_rt2_matches_known_cases():
    assert derive_rt2(case1.TIME) == 18
    assert derive_rt2(case2.TIME) == 16


def test_demand_invariant():
    assert case1.DEMAND.sum() == 125
    assert case2.DEMAND.sum() == 125


@pytest.mark.parametrize("module, lamda", [(case1, 0.9), (case2, 0.95)], ids=["case1", "case2"])
def test_a_target_that_no_layout_reaches_is_an_error(module, lamda):
    """It used to come back as a layout with 0 ambulances and 0% coverage."""
    with pytest.raises(InfeasibleError, match="No layout"):
        solve_dsm(module.TIME, module.DEMAND, P=module.P, rt1=8, lamda=lamda)


def test_the_command_line_says_so_and_fails(capsys):
    assert run.main(["--case", "1", "--rt1", "8", "--lamda", "0.9"]) == 1
    out, err = capsys.readouterr()
    assert "Ambulances per station" not in out
    assert "No layout" in err


@pytest.mark.parametrize("lamda", ["-0.1", "1.5", "nan"])
def test_a_fraction_outside_0_to_1_is_refused(lamda):
    with pytest.raises(SystemExit):
        run.main(["--case", "1", "--lamda", lamda])


def test_the_message_does_not_round_the_target_to_one_that_works():
    """42% is reachable in case 1, and 42.5% is not."""
    with pytest.raises(InfeasibleError, match="42.5%"):
        solve_dsm(case1.TIME, case1.DEMAND, P=case1.P, rt1=8, lamda=0.425)


def test_the_solver_is_silent_unless_asked(capfd):
    run.main(["--case", "1"])
    assert "GLPK" not in capfd.readouterr().out
    run.main(["--case", "1", "--verbose"])
    assert "GLPK" in capfd.readouterr().out
