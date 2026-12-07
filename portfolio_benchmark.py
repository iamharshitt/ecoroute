"""Repeat paired Ollama runs and score a fixed short-answer rubric."""
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import random
from statistics import median
import subprocess
import sys

from benchmark import load_results, paired_results

ROOT = Path(__file__).resolve().parent
CASES_FILE = ROOT / "input" / "portfolio-cases.json"
MODES = ("ollama-routed", "ollama-large-only")


def load_cases():
    return json.loads(CASES_FILE.read_text())


def run_round(round_number, output):
    output.mkdir(parents=True, exist_ok=True)
    tasks = [{key: case[key] for key in ("id", "prompt")} for case in load_cases()]
    random.Random(round_number).shuffle(tasks)
    inputs = output / "tasks.json"
    inputs.write_text(json.dumps(tasks, indent=2), encoding="utf-8")
    order = MODES if round_number % 2 else MODES[::-1]
    metadata = {"round": round_number, "order": order, "models": subprocess.check_output(
        ["ollama", "list"], text=True
    ), "version": subprocess.check_output(["ollama", "--version"], text=True).strip()}
    (output / "run.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    for mode in order:
        for model in ("qwen2.5:1.5b", "qwen2.5:7b"):
            subprocess.run(["ollama", "stop", model], check=True)
        subprocess.run([
            sys.executable, str(ROOT / "main.py"), "--mode", mode,
            "--input", str(inputs), "--output", str(output / f"{mode}.json"),
        ], check=True)


def normalize(answer):
    return " ".join(answer.strip().strip("`*\"'.").casefold().split())


def score(row, case):
    allowed = [case["answer"], *case.get("variants", [])]
    return not row["routed_to"].endswith("Error)") and row["routed_to"] != "Error" and (
        normalize(row["answer"]) in {normalize(answer) for answer in allowed}
    )


def print_report(directories):
    cases = {case["id"]: case for case in load_cases()}
    hashes = {key: hashlib.sha256(case["prompt"].encode()).hexdigest() for key, case in cases.items()}
    grouped = defaultdict(list)
    seen_rounds = set()
    model_info = None
    for directory in directories:
        metadata = json.loads((directory / "run.json").read_text(encoding="utf-8"))
        round_number = metadata["round"]
        if round_number in seen_rounds:
            raise ValueError("Duplicate round in report.")
        seen_rounds.add(round_number)
        models = {
            fields[0]: fields[1] for line in metadata["models"].splitlines()[1:]
            if len(fields := line.split()) >= 2
        }
        runs = [load_results(directory / f"{mode}.json") for mode in MODES]
        paired_results(*runs)
        signatures = metadata["version"], tuple(models[model] for model in runs[0][0]["ollama_models"])
        if model_info is not None and signatures != model_info:
            raise ValueError("Ollama version and model IDs must match across rounds.")
        model_info = signatures
        for mode, rows in zip(MODES, runs):
            if {row["id"]: row["prompt_sha256"] for row in rows} != hashes:
                raise ValueError(f"{directory} does not match the published rubric.")
            for row in rows:
                case = cases[row["id"]]
                grouped[mode, "All"].append((row, case))
                grouped[mode, case["type"]].append((row, case))
    print(f"# EcoRoute benchmark · {len(seen_rounds)} rounds")
    print(f"\n{len(cases)} prompts per mode per round. Model IDs: `{', '.join(model_info[1])}`.")
    print("\n| Type | Mode | Rubric passed | Request failures | Large attempts | Median ms | P95 ms | Observed input tokens | Observed output tokens |")
    print("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for (mode, kind), entries in grouped.items():
        rows = [row for row, _ in entries]
        attempts = [a for row in rows for a in row["ollama_attempts"]]
        timings = sorted(row["latency_ms"] for row in rows)
        passes = sum(score(row, case) for row, case in entries)
        failures = sum(row["routed_to"].endswith("Error)") or row["routed_to"] == "Error" for row in rows)
        large = sum(a["model"] == rows[0]["ollama_models"][1] for a in attempts)
        def token_sum(key):
            observed = [a[key] for a in attempts if a[key] is not None]
            return f"{sum(observed):,} ({len(observed)}/{len(attempts)})" if observed else "—"

        print(f"| {kind} | {mode} | {passes}/{len(rows)} | {failures} | {large} | {median(timings):,.0f} |"
              f" {timings[math.ceil(.95 * len(timings)) - 1]:,.0f} | {token_sum('input_tokens')} |"
              f" {token_sum('output_tokens')} |")
    print("\nLatency includes model loading and fallback. Token coverage is shown as observed attempts / total attempts.")
    print("The rubric checks constrained short answers. Results apply to these prompts, model builds, and runners.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run")
    run.add_argument("round", type=int)
    run.add_argument("output", type=Path)
    report = commands.add_parser("report")
    report.add_argument("directories", nargs="+", type=Path)
    args = parser.parse_args()
    if args.command == "run":
        run_round(args.round, args.output.resolve())
    else:
        print_report(args.directories)
