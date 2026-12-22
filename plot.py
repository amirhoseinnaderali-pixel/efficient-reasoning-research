import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import config


def load_results(path):
    with open(path, newline="", encoding="utf-8") as result_file:
        rows = list(csv.DictReader(result_file))
    if not rows:
        raise ValueError(f"No experiment rows found in {path}")
    return rows


def group_results(rows):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["method"]].append(row)
    methods = sorted(grouped, key=lambda method: int(method[1:]))
    return methods, grouped


def plot_results(csv_path=config.RESULTS_FILE):
    rows = load_results(csv_path)
    methods, grouped = group_results(rows)
    config.FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    accuracy = [
        sum(row["passed"].lower() == "true" for row in grouped[method])
        / len(grouped[method])
        for method in methods
    ]
    average_tokens = [
        sum(int(row["total_tokens"]) for row in grouped[method])
        / len(grouped[method])
        for method in methods
    ]

    figure, axis = plt.subplots()
    axis.bar(methods, accuracy, color="#4472C4")
    axis.set(title="Accuracy by method", xlabel="Method", ylabel="Hidden-test accuracy")
    axis.set_ylim(0, 1)
    figure.tight_layout()
    figure.savefig(config.FIGURES_DIR / "accuracy.png", dpi=160)
    plt.close(figure)

    figure, axis = plt.subplots()
    axis.bar(methods, average_tokens, color="#70AD47")
    axis.set(title="Average token consumption", xlabel="Method", ylabel="Input + output tokens")
    figure.tight_layout()
    figure.savefig(config.FIGURES_DIR / "tokens.png", dpi=160)
    plt.close(figure)

    figure, axis = plt.subplots()
    axis.scatter(average_tokens, accuracy, color="#C55A11")
    for method, tokens, score in zip(methods, average_tokens, accuracy):
        axis.annotate(method, (tokens, score), xytext=(5, 5), textcoords="offset points")
    axis.set(
        title="Accuracy versus token consumption",
        xlabel="Average input + output tokens",
        ylabel="Hidden-test accuracy",
    )
    axis.set_ylim(0, 1)
    figure.tight_layout()
    figure.savefig(config.FIGURES_DIR / "accuracy_vs_tokens.png", dpi=160)
    plt.close(figure)

    print(f"Saved three figures to {config.FIGURES_DIR}")


def main():
    parser = argparse.ArgumentParser(description="Plot measured experiment results.")
    parser.add_argument("--csv", type=Path, default=config.RESULTS_FILE)
    arguments = parser.parse_args()
    plot_results(arguments.csv)


if __name__ == "__main__":
    main()
