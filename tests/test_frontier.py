import subprocess
import sys
from pathlib import Path
import pytest
from efficient_reasoning.evaluation.frontier import compute_pareto_frontier as frontier


def test_dominance_and_ties():
    a = dict(accuracy=.8, tokens=3)
    b = dict(accuracy=.9, tokens=5)
    assert frontier([]) == []
    assert frontier([a, b, dict(a), dict(a, tokens=4), dict(a, accuracy=.7),
                     dict(accuracy=.5, tokens=10)]) == [a, b, a]


@pytest.mark.parametrize("bad", [{}, {"accuracy": .8}, {"tokens": -1, "accuracy": .9},
                                  {"tokens": 1, "accuracy": float("nan")},
                                  {"tokens": None, "accuracy": .7},
                                  {"tokens": 1, "accuracy": 1.5}])
def test_invalid(bad):
    with pytest.raises(ValueError):
        frontier([bad])


def test_report_and_cli():
    root = Path(__file__).resolve().parents[1]
    for script in ("check_frontier.py", "run_experiment.py"):
        args = [sys.executable, str(root / "scripts" / script)]
        if script.startswith("run"):
            args.append("--help")
        output = subprocess.check_output(args, text=True)
        assert ("--mock" if script.startswith("run") else "C0, C5") in output
