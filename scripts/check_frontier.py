"""Recompute the two-dimensional frontier from the published table."""
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from efficient_reasoning.evaluation.frontier import compute_pareto_frontier

report = (root / "README.md").read_text(encoding="utf-8")
table = report.split("### 5.1 ")[1].split("### 5.2 ")[0]
rows = []
for line in table.splitlines():
    if re.match(r"^\| C\d+ \|", line):
        cells = [v.strip() for v in line.strip("|").split("|")]
        rows.append(dict(name=cells[0], accuracy=float(cells[1]),
                         tokens=int("".join(cells[5].split()))))
if sorted(row["name"] for row in rows) != [f"C{i}" for i in range(7)]:
    raise SystemExit("Expected exactly one row for C0 through C6")
ids = ", ".join(row["name"] for row in compute_pareto_frontier(rows))
if f"**Token–accuracy frontier** — {ids}." not in report:
    raise SystemExit(f"README disagrees with the table. Computed frontier is {ids}")
print(ids)
