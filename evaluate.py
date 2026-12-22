import base64
import json
import os
import shutil
import subprocess
import time
import uuid

import config


RUNNER = r'''
import base64
import json
import os
import sys

payload = json.loads(base64.b64decode(sys.stdin.read()).decode("utf-8"))
namespace = {}
tests = payload["tests"]
passed = 0
total = len(tests) if isinstance(tests, list) else len(tests["assertions"])
error = None

saved_stdout = os.dup(1)
saved_stderr = os.dup(2)
original_stdout = sys.stdout
original_stderr = sys.stderr
with open(os.devnull, "w") as discard:
    os.dup2(discard.fileno(), 1)
    os.dup2(discard.fileno(), 2)
    try:
        try:
            exec(compile(payload["code"], "solution.py", "exec"), namespace, namespace)
            function = namespace[payload["entry_point"]]
            if isinstance(tests, list):
                for case in tests:
                    try:
                        actual = function(*case.get("args", []), **case.get("kwargs", {}))
                        if actual == case["expected"]:
                            passed += 1
                    except BaseException:
                        pass
            else:
                for assertion in tests["assertions"]:
                    scope = dict(namespace)
                    scope["candidate"] = function
                    try:
                        if tests.get("setup"):
                            exec(compile(tests["setup"], "setup.py", "exec"), scope, scope)
                        exec(compile(assertion, "test.py", "exec"), scope, scope)
                        passed += 1
                    except BaseException:
                        pass
        except BaseException as exception:
            error = type(exception).__name__
    finally:
        original_stdout.flush()
        original_stderr.flush()
        os.dup2(saved_stdout, 1)
        os.dup2(saved_stderr, 2)
        sys.stdout = original_stdout
        sys.stderr = original_stderr

result = {
    "passed_count": passed,
    "total_count": total,
    "error": error,
}
os.write(saved_stdout, ("__RESULT__" + json.dumps(result) + "\n").encode("utf-8"))
os.close(saved_stdout)
os.close(saved_stderr)
'''


def evaluate_solution(code, entry_point, tests, timeout_seconds=None):
    if not shutil.which("docker"):
        raise RuntimeError("Docker is required; generated code is never run on the host.")

    timeout = timeout_seconds or config.EXECUTION_TIMEOUT_SECONDS
    payload = {
        "code": code,
        "entry_point": entry_point,
        "tests": tests,
    }
    encoded_payload = base64.b64encode(
        json.dumps(payload).encode("utf-8")
    ).decode("ascii")
    container_name = "reasoning-eval-" + uuid.uuid4().hex[:12]
    command = [
        "docker",
        "run",
        "--rm",
        "--init",
        "--interactive",
        "--name",
        container_name,
        "--network",
        "none",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,nosuid,nodev,size=32m,uid=65534,gid=65534",
        "--memory",
        f"{config.EXECUTION_MEMORY_MB}m",
        "--cpus",
        str(config.EXECUTION_CPUS),
        "--pids-limit",
        str(config.EXECUTION_PID_LIMIT),
        "--user",
        "65534:65534",
        "--security-opt",
        "no-new-privileges",
        "--cap-drop",
        "ALL",
        "--ulimit",
        "cpu=10:10",
        "--ulimit",
        "fsize=1048576:1048576",
        config.DOCKER_IMAGE,
        "python",
        "-c",
        RUNNER,
    ]

    started = time.perf_counter()
    try:
        process = subprocess.run(
            command,
            input=encoded_payload,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        subprocess.run(
            ["docker", "rm", "-f", container_name],
            capture_output=True,
            timeout=10,
            check=False,
        )
        return {
            "passed": False,
            "passed_count": 0,
            "total_count": 0,
            "error": "execution timed out",
            "execution_time": time.perf_counter() - started,
        }

    elapsed = time.perf_counter() - started
    result_lines = [
        line for line in process.stdout.splitlines() if line.startswith("__RESULT__")
    ]
    if process.returncode != 0 or not result_lines:
        detail = process.stderr.strip() or "Docker did not return an evaluation result."
        raise RuntimeError("Isolated evaluation failed: " + detail)

    result = json.loads(result_lines[-1][len("__RESULT__"):])
    result["passed"] = (
        result["total_count"] > 0
        and result["passed_count"] == result["total_count"]
    )
    result["execution_time"] = elapsed
    return result
