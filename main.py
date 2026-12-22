import argparse
import csv
import json
import time

import config
import evaluate
import generate


METHODS = {
    "C0": generate.generate_single,
    "C1": generate.generate_best_of_n,
    "C2": generate.generate_self_refinement,
    "C3": generate.generate_multi_model_and_select,
    "C4": generate.generate_multi_model_chain,
    "C5": generate.generate_with_execution_feedback,
    "C6": generate.generate_graph_aggregated,
}

CSV_FIELDS = [
    "problem_id",
    "method",
    "passed",
    "input_tokens",
    "output_tokens",
    "total_tokens",
    "attempts",
    "execution_time",
]


def load_tasks(path=config.TASKS_FILE):
    tasks = []
    with open(path, encoding="utf-8") as task_file:
        for line_number, line in enumerate(task_file, start=1):
            if not line.strip():
                continue
            task = json.loads(line)
            required = {"id", "problem", "entry_point", "tests"}
            if not required.issubset(task):
                raise ValueError(f"Task on line {line_number} is missing required fields.")
            if not {"visible", "hidden"}.issubset(task["tests"]):
                raise ValueError(f"Task {task['id']} needs visible and hidden tests.")
            tasks.append(task)
    if not tasks:
        raise ValueError("The benchmark file contains no tasks.")
    return tasks


def save_results(rows, path=config.RESULTS_FILE):
    path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as result_file:
        writer = csv.DictWriter(result_file, fieldnames=CSV_FIELDS)
        if write_header:
            writer.writeheader()
        writer.writerows(rows)


def run_experiment(limit=config.NUM_PROBLEMS, method="all", output_file=config.RESULTS_FILE):
    if limit < 1:
        raise ValueError("--limit must be at least 1.")
    if method != "all" and method not in METHODS:
        raise ValueError(f"Unknown method: {method}")
    if method in {"all", "C3", "C4"} and (
        config.MODEL_NAME == config.SECONDARY_MODEL_NAME
    ):
        raise ValueError("C3 and C4 require different MODEL_NAME and SECONDARY_MODEL_NAME values.")

    tasks = load_tasks()[:limit]
    methods = METHODS if method == "all" else {method: METHODS[method]}
    rows = []

    for task_index, task in enumerate(tasks):
        problem = {
            "id": task["id"],
            "problem": task["problem"],
            "entry_point": task["entry_point"],
        }
        visible_tests = task["tests"]["visible"]

        def evaluate_visible(code):
            result = evaluate.evaluate_solution(
                code, task["entry_point"], visible_tests
            )
            return {
                "passed_count": result["passed_count"],
                "total_count": result["total_count"],
            }

        for method_name, generate_solution in methods.items():
            started = time.perf_counter()
            solution = generate_solution(
                problem,
                evaluate_visible,
                config.RANDOM_SEED + task_index,
            )
            final_result = evaluate.evaluate_solution(
                solution["code"],
                task["entry_point"],
                task["tests"]["hidden"],
            )
            row = {
                "problem_id": task["id"],
                "method": method_name,
                "passed": final_result["passed"],
                "input_tokens": solution["input_tokens"],
                "output_tokens": solution["output_tokens"],
                "total_tokens": solution["input_tokens"] + solution["output_tokens"],
                "attempts": solution["attempts"],
                "execution_time": round(time.perf_counter() - started, 3),
            }
            rows.append(row)
            print(
                f"{task['id']} {method_name}: "
                f"{'passed' if row['passed'] else 'failed'}"
            )

    save_results(rows, output_file)
    print_summary(rows)
    return rows


def print_summary(rows):
    print("\nSummary")
    for method_name in METHODS:
        method_rows = [row for row in rows if row["method"] == method_name]
        if not method_rows:
            continue
        accuracy = sum(row["passed"] for row in method_rows) / len(method_rows)
        average_tokens = sum(row["total_tokens"] for row in method_rows) / len(method_rows)
        print(
            f"{method_name}: accuracy={accuracy:.1%}, "
            f"average tokens={average_tokens:.1f}"
        )


def main():
    parser = argparse.ArgumentParser(description="Compare code-generation strategies.")
    parser.add_argument("--limit", type=int, default=config.NUM_PROBLEMS)
    parser.add_argument("--method", choices=["all", *METHODS], default="all")
    arguments = parser.parse_args()
    run_experiment(arguments.limit, arguments.method)


if __name__ == "__main__":
    main()
