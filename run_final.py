"""Run the independent experiments sequentially, with resumable CSV output."""

import argparse
import csv
import fcntl
import hashlib
import json
import logging
import math
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys
import time

from agents import AGENTS
from analyze import (GAME_FIELDS, HISTORY, MATCHED, audit, group_games, read_games,
                     write_independent_analysis)
from benchmark import play_game

RUN_DIR = Path("results/final/independent")
COLUMNS = GAME_FIELDS[:-1]
FROZEN_FILES = ("game.py", "agents.py", "heuristics.py", "expectimax.py", "benchmark.py")
EXPERT_NAMES = ("Expert Expectimax Depth 2", "Adaptive Expectimax", "Adaptive Expert Expectimax")
FAST_NAMES = tuple(name for name in AGENTS if name not in (
    "Expectimax Depth 3", "Adaptive Expectimax", "Adaptive Expert Expectimax"))
LOGGER = logging.getLogger("final")


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def saved_plan(args, previous=None):
    """Use saved targets when resuming; allow changes to the session budget."""
    targets = [
        ("comprehensive", 3000, args.games_a, 75, tuple(AGENTS)),
        ("fast", 4000, args.games_b, 500, FAST_NAMES),
        ("expert", 5000, args.games_c, 50, EXPERT_NAMES),
    ]
    plan = {}
    for label, start, requested, default, agents in targets:
        count = previous[label]["count"] if previous else default
        if requested is not None:
            count = requested
        if not (1 if label == "comprehensive" else 0) <= count <= default:
            raise ValueError(f"{label}: game count must be between "
                             f"{1 if label == 'comprehensive' else 0} and {default}")
        plan[label] = {"start": start, "count": count, "agents": list(agents)}
    if previous is not None and plan != previous:
        raise ValueError("The saved plan has different targets; resume without changing game counts.")
    return plan


def check_fresh_seeds(plan, root):
    requested = {seed for spec in plan.values()
                 for seed in range(spec["start"], spec["start"] + spec["count"])}
    for path in Path("results").rglob("*.csv"):
        if path.resolve().is_relative_to(root.resolve()):
            continue
        with path.open(newline="") as file:
            columns = set(next(csv.reader(file), ()))
        if {"seed", "score", "max_tile", "moves", "seconds"} <= columns:
            overlap = requested & {row["seed"] for row in read_games(path)}
            if overlap:
                raise ValueError(f"{path}: independent seeds already used: {sorted(overlap)}")


def load_records(path, spec):
    if not path.exists():
        return []
    with path.open(newline="") as file:
        reader = csv.reader(file, strict=True)
        if next(reader, None) != list(COLUMNS):
            raise ValueError(f"{path}: unexpected CSV header")
        for line, row in enumerate(reader, 2):
            if len(row) != len(COLUMNS) or not all(row):
                raise ValueError(f"{path}:{line}: incomplete or invalid record")
    rows = read_games(path)
    group_games(rows)
    for row in rows:
        if (row["agent"] not in spec["agents"]
                or not spec["start"] <= row["seed"] < spec["start"] + spec["count"]
                or row["score"] < 0 or row["score"] % 4
                or row["max_tile"] < 2 or row["max_tile"] & (row["max_tile"] - 1)
                or not math.isfinite(row["seconds"]) or not math.isfinite(row["decision_seconds"])):
            raise ValueError(f"{path}: inconsistent row {row}")
    # An external interrupt can leave a valid last record without its newline.
    # Refuse to append onto that line; preserve the file for manual recovery.
    with path.open("rb") as file:
        file.seek(-1, 2)
        if file.read() != b"\n":
            raise ValueError(f"{path}: final newline missing; inspect the last record before resuming")
    return rows


def run_experiment(path, spec, rows, started, can_start):
    """Finish each seed across all agents before moving on to the next seed."""
    names = spec["agents"]
    total = spec["count"] * len(names)
    done = {(row["agent"], row["seed"]) for row in rows}
    if len(done) == total:
        LOGGER.info("%s already complete (%d games)", path.stem, total)
        return True
    with path.open("a" if path.exists() else "x", newline="") as file:
        writer = csv.writer(file)
        if file.tell() == 0:
            writer.writerow(COLUMNS)
            file.flush()
        for seed in range(spec["start"], spec["start"] + spec["count"]):
            for name in names:
                if (name, seed) in done:
                    continue
                if not can_start():
                    LOGGER.info("%s stopped between games at %d/%d", path.stem, len(done), total)
                    return False
                LOGGER.info("Starting %s | seed %d | %d/%d complete | %.1f min elapsed",
                            name, seed, len(done), total, (time.monotonic() - started) / 60)
                record = play_game(AGENTS[name], seed, time_decisions=True)
                writer.writerow((name, *record))
                file.flush()
                os.fsync(file.fileno())
                done.add((name, seed))
                LOGGER.info("Saved %s | seed %d | %d/%d complete | score %d | %.1f min elapsed",
                            name, seed, len(done), total, record[1], (time.monotonic() - started) / 60)
    return True


def write_manifest(path, manifest):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def execute(args):
    root = args.output_dir
    manifest_path = root / "run.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else None
    if args.analysis_only and manifest is None:
        raise ValueError("No saved run to analyze.")
    if manifest is None and any(root.glob("*.csv")):
        raise ValueError("This directory has CSVs without a run manifest. Choose a fresh directory.")
    plan = saved_plan(args, manifest["plan"] if manifest else None)
    history = {name: read_games(Path("results") / name) for name in HISTORY}
    audit(history)
    raw_history = [Path("results") / name for name in HISTORY]
    raw_history += [path for path in (MATCHED, MATCHED.with_name("matched-baselines-2000-2019.csv"))
                    if path.exists()]
    historical_hashes = {str(path): file_hash(path) for path in raw_history}
    if manifest and historical_hashes != manifest["historical_sha256"]:
        raise ValueError("Historical files changed since this run started.")
    paths = {label: root / f"{label}.csv" for label in plan}
    records = {label: load_records(paths[label], spec) for label, spec in plan.items()}

    if not args.analysis_only:
        check_fresh_seeds(plan, root)
        identity = {
            "files_sha256": {name: file_hash(Path(name)) for name in FROZEN_FILES},
            "python": sys.version,
            "platform": platform.platform(),
            "host": platform.node(),
        }
        if manifest and identity != manifest["implementation"]:
            raise ValueError("The frozen implementation, Python, or host differs from the saved run.")
        tests = subprocess.run([sys.executable, "-m", "unittest", "-q"], text=True,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        LOGGER.info("Test preflight\n%s", tests.stdout.strip())
        if tests.returncode:
            raise ValueError("Tests failed; no benchmark games started.")
        if manifest is None:
            working_tree = subprocess.check_output(["git", "status", "--porcelain"], text=True)
            manifest = {
                "git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                "working_tree": working_tree.splitlines(),
                "implementation": identity, "plan": plan, "historical_sha256": historical_hashes,
                "benchmark_wall_seconds": 0.0,
            }
            write_manifest(manifest_path, manifest)
        LOGGER.info("Frozen commit %s | working tree %s", manifest["git_commit"],
                    "dirty at first launch" if manifest["working_tree"] else "clean at first launch")

        stop = False

        def stop_after_game(signum, frame):
            nonlocal stop
            stop = True

        handlers = {sig: signal.signal(sig, stop_after_game) for sig in (signal.SIGINT, signal.SIGTERM)}
        started = time.monotonic()
        budget = args.budget_hours * 3600
        reason = "All enabled phases completed."

        def can_start():
            return not stop and time.monotonic() - started < budget

        try:
            for label, spec in plan.items():
                if not spec["count"]:
                    continue
                if label == "expert":
                    if not plan["fast"]["count"]:
                        reason = "Optional expert phase skipped because the fast phase was disabled."
                        LOGGER.info(reason)
                        break
                    remaining_games = spec["count"] * len(spec["agents"]) - len(records[label])
                    # Historical games took about 40 s averaged across these three agents.
                    if remaining_games and budget - (time.monotonic() - started) < remaining_games * 50 + 600:
                        reason = "Optional expert phase skipped because the remaining budget was too short."
                        LOGGER.info(reason)
                        break
                if label == "fast" and not records[label] and budget - (time.monotonic() - started) < 15:
                    reason = "Fast phase postponed because less than one estimated seed remained."
                    LOGGER.info(reason)
                    break
                if not run_experiment(paths[label], spec, records[label], started, can_start):
                    reason = "Stopped on request." if stop else "Session budget reached."
                    break
        except BaseException:
            reason = "Benchmark interrupted by an error; see the execution log."
            LOGGER.exception(reason)
            raise
        finally:
            for sig, handler in handlers.items():
                signal.signal(sig, handler)
            manifest["benchmark_wall_seconds"] += time.monotonic() - started
            manifest["last_stop"] = reason
            write_manifest(manifest_path, manifest)

    for path in raw_history:
        if file_hash(path) != historical_hashes[str(path)]:
            raise ValueError(f"Historical data changed during execution: {path}")
    records = {label: load_records(paths[label], spec) for label, spec in plan.items()}
    write_independent_analysis(root, manifest, history, records)
    LOGGER.info("Analysis saved to %s", root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget-hours", type=float, default=7 + 40 / 60)
    parser.add_argument("--games-a", type=int, help="comprehensive seeds (default 75)")
    parser.add_argument("--games-b", type=int, help="fast-agent seeds (default 500, 0 disables)")
    parser.add_argument("--games-c", type=int, help="optional expert seeds (default up to 50, 0 disables)")
    parser.add_argument("--output-dir", type=Path, default=RUN_DIR)
    parser.add_argument("--analysis-only", action="store_true")
    args = parser.parse_args()
    if not math.isfinite(args.budget_hours) or args.budget_hours < 0:
        parser.error("--budget-hours must be a finite nonnegative number")
    if Path("results").resolve().is_relative_to(args.output_dir.resolve()):
        parser.error("Choose a dedicated run directory, such as results/final/independent.")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (args.output_dir / ".lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error("Another process already holds this run directory.")
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s",
                            handlers=[logging.StreamHandler(sys.stdout),
                                      logging.FileHandler(args.output_dir / "benchmark.log")])
        try:
            import matplotlib  # Require optional plots before spending benchmark time.
            execute(args)
        except (ImportError, OSError, ValueError, TypeError) as error:
            parser.exit(1, f"Final benchmark stopped: {error}\n")


if __name__ == "__main__":
    main()
