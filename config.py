import os
from pathlib import Path


ROOT = Path(__file__).resolve().parent

MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4.1-mini")
SECONDARY_MODEL_NAME = os.getenv("SECONDARY_MODEL_NAME", "gpt-4.1")
API_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
API_KEY = os.getenv("OPENAI_API_KEY")

DATASET_NAME = "HumanEval-derived 100-task benchmark"
TASKS_FILE = ROOT / "benchmarks/programming/exp001_v1/tasks.jsonl"
NUM_PROBLEMS = 100
TEMPERATURE = 0.2
MAX_TOKENS = 1200
NUM_ATTEMPTS = 4
REFINEMENT_ROUNDS = 3
FEEDBACK_ROUNDS = 3
RANDOM_SEED = 42

OUTPUT_DIR = ROOT / "results"
RESULTS_FILE = OUTPUT_DIR / "results.csv"
FIGURES_DIR = OUTPUT_DIR / "figures"

DOCKER_IMAGE = (
    "python:3.12-slim-bookworm"
    "@sha256:392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e"
)
EXECUTION_TIMEOUT_SECONDS = 3
EXECUTION_MEMORY_MB = 256
EXECUTION_CPUS = 1
EXECUTION_PID_LIMIT = 64
