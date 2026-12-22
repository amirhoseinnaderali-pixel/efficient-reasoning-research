import json
import math
import re
import urllib.request
from collections import Counter

import config


def clean_code(text):
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines[-1].strip() == "```":
            lines = lines[1:-1]
        else:
            lines = lines[1:]
        text = "\n".join(lines)
    return text.strip()


def call_model(prompt, model_name, seed):
    if not config.API_KEY:
        raise RuntimeError("Set OPENAI_API_KEY before running an experiment.")

    url = config.API_BASE_URL.rstrip("/") + "/chat/completions"
    payload = {
        "model": model_name,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": config.TEMPERATURE,
        "max_tokens": config.MAX_TOKENS,
        "seed": seed,
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + config.API_KEY,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        data = json.loads(response.read().decode("utf-8"))

    usage = data.get("usage", {})
    if "prompt_tokens" not in usage or "completion_tokens" not in usage:
        raise RuntimeError("The model response did not report token usage.")

    answer = data["choices"][0]["message"]["content"]
    return {
        "code": clean_code(answer),
        "input_tokens": int(usage["prompt_tokens"]),
        "output_tokens": int(usage["completion_tokens"]),
    }


def problem_prompt(problem):
    return (
        "Write a Python solution. Return only code, including the requested "
        "function.\n\n"
        + problem["problem"]
        + "\n\nFunction name: "
        + problem["entry_point"]
    )


def add_usage(total, response):
    total["input_tokens"] += response["input_tokens"]
    total["output_tokens"] += response["output_tokens"]
    total["attempts"] += 1


def combine_responses(responses, selected):
    result = {
        "code": responses[selected]["code"],
        "input_tokens": 0,
        "output_tokens": 0,
        "attempts": 0,
    }
    for response in responses:
        add_usage(result, response)
    return result


def generate_single(problem, evaluate_visible, seed):
    del evaluate_visible
    response = call_model(problem_prompt(problem), config.MODEL_NAME, seed)
    return combine_responses([response], 0)


def generate_best_of_n(problem, evaluate_visible, seed):
    responses = []
    scores = []
    for attempt in range(config.NUM_ATTEMPTS):
        prompt = problem_prompt(problem)
        prompt += f"\nWrite an independent solution (candidate {attempt + 1})."
        response = call_model(prompt, config.MODEL_NAME, seed + attempt)
        responses.append(response)
        scores.append(evaluate_visible(response["code"])["passed_count"])

    best = max(range(len(responses)), key=lambda index: scores[index])
    return combine_responses(responses, best)


def generate_self_refinement(problem, evaluate_visible, seed):
    del evaluate_visible
    responses = []
    prompt = problem_prompt(problem)
    for round_number in range(config.REFINEMENT_ROUNDS):
        if responses:
            prompt = (
                "Improve this Python solution for the task. Return only code.\n\n"
                + problem["problem"]
                + "\n\nPrevious solution:\n"
                + responses[-1]["code"]
            )
        responses.append(
            call_model(prompt, config.MODEL_NAME, seed + round_number)
        )
    return combine_responses(responses, len(responses) - 1)


def generate_multi_model_and_select(problem, evaluate_visible, seed):
    if config.MODEL_NAME == config.SECONDARY_MODEL_NAME:
        raise ValueError("C3 requires two different model names.")

    responses = [
        call_model(problem_prompt(problem), model_name, seed + index)
        for index, model_name in enumerate(
            (config.MODEL_NAME, config.SECONDARY_MODEL_NAME)
        )
    ]
    scores = [
        evaluate_visible(response["code"])["passed_count"]
        for response in responses
    ]
    best = max(range(len(responses)), key=lambda index: scores[index])
    return combine_responses(responses, best)


def generate_multi_model_chain(problem, evaluate_visible, seed):
    del evaluate_visible
    if config.MODEL_NAME == config.SECONDARY_MODEL_NAME:
        raise ValueError("C4 requires two different model names.")

    responses = []
    for index, model_name in enumerate(
        (config.MODEL_NAME, config.SECONDARY_MODEL_NAME)
    ):
        prompt = problem_prompt(problem)
        if responses:
            prompt += (
                "\n\nReview and improve this solution:\n"
                + responses[-1]["code"]
            )
        responses.append(call_model(prompt, model_name, seed + index))
    return combine_responses(responses, len(responses) - 1)


def generate_with_execution_feedback(problem, evaluate_visible, seed):
    responses = []
    prompt = problem_prompt(problem)
    for round_number in range(config.FEEDBACK_ROUNDS):
        response = call_model(prompt, config.MODEL_NAME, seed + round_number)
        responses.append(response)
        result = evaluate_visible(response["code"])
        if result["passed_count"] == result["total_count"]:
            break
        prompt = (
            "Fix this Python solution using the visible test result. Return "
            "only code.\n\n"
            + problem["problem"]
            + "\n\nPrevious solution:\n"
            + response["code"]
            + f"\n\nVisible tests passed: {result['passed_count']}/"
            + str(result["total_count"])
        )
    return combine_responses(responses, len(responses) - 1)


def text_similarity_scores(candidates, neighbors=2):
    words = [Counter(re.findall(r"[a-z_]+", text.lower())) for text in candidates]
    document_count = len(words)
    document_frequency = Counter()
    for word_counts in words:
        document_frequency.update(word_counts.keys())

    vectors = []
    for word_counts in words:
        vector = {}
        for word, count in word_counts.items():
            inverse_frequency = math.log(
                (document_count + 1) / (document_frequency[word] + 1)
            ) + 1
            vector[word] = count * inverse_frequency
        vectors.append(vector)

    similarities = [[0.0] * document_count for _ in candidates]
    for left in range(document_count):
        for right in range(left + 1, document_count):
            dot_product = sum(
                value * vectors[right].get(word, 0.0)
                for word, value in vectors[left].items()
            )
            left_length = math.sqrt(sum(value * value for value in vectors[left].values()))
            right_length = math.sqrt(
                sum(value * value for value in vectors[right].values())
            )
            if left_length and right_length:
                score = dot_product / (left_length * right_length)
                similarities[left][right] = score
                similarities[right][left] = score

    degree_scores = []
    for index, row in enumerate(similarities):
        nearest = sorted(
            (score for other, score in enumerate(row) if other != index),
            reverse=True,
        )[:neighbors]
        degree_scores.append(sum(nearest))
    return degree_scores


def generate_graph_aggregated(problem, evaluate_visible, seed):
    del evaluate_visible
    responses = []
    for attempt in range(config.NUM_ATTEMPTS):
        prompt = problem_prompt(problem)
        prompt += f"\nWrite an independent solution (candidate {attempt + 1})."
        responses.append(
            call_model(prompt, config.MODEL_NAME, seed + attempt)
        )
    scores = text_similarity_scores([item["code"] for item in responses])
    selected = max(range(len(responses)), key=lambda index: scores[index])
    return combine_responses(responses, selected)
