"""Audit saved games and regenerate the report tables and figures."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import mean, median, stdev

from heuristics import HUMAN_WEIGHTS, TUNED_WEIGHTS

RESULTS = Path("results")
FINAL = RESULTS / "final"
MATCHED = FINAL / "matched-agents-2000-2019.csv"
AGENTS = (
    "Random", "Simple Corner", "Greedy", "Smart Corner", "Human Strategy",
    "Tuned Heuristic", "Expectimax Depth 2", "Expectimax Depth 3",
    "Expert Expectimax Depth 2", "Adaptive Expectimax", "Adaptive Expert Expectimax",
)
ALIASES = {
    "Tuned": AGENTS[5], "Original Human": AGENTS[4],
    "No Shape + More Disorder": AGENTS[5], "Without shape": "No Shape",
    "Expectimax Depth 1": AGENTS[5],
}
# Expected count and first seed per configuration, from the experiment log.
HISTORY = {
    "baseline/results.csv": (5, 100, 0),
    "baseline/tuned-baseline.csv": (6, 100, 0),
    "heuristics/ablation-tuning.csv": (7, 100, 100),
    "heuristics/custom-tuning-v1.csv": (8, 100, 100),
    "heuristics/custom-tuning-v2.csv": (9, 100, 100),
    "heuristics/heuristic-validation.csv": (4, 500, 1000),
    "search/search-smoke-1000.csv": (4, 1, 1000),
    "search/search-depth-2-final.csv": (2, 100, 2000),
    "search/search-depth-3-final.csv": (3, 20, 2000),
    "expert/expert-adaptive-pilot-2000-2004.csv": (3, 5, 2000),
    "expert/expert-adaptive-2005-2019.csv": (3, 15, 2005),
}
GAME_FIELDS = ("agent", "seed", "score", "max_tile", "moves", "seconds",
               "decision_seconds", "source_file")
PAIRS = ((0, 1), (0, 4), (2, 3), (4, 5), (5, 6), (6, 7), (6, 8), (7, 8),
         (7, 9), (8, 10), (7, 10))
TILE_THRESHOLDS = (512, 1024, 2048, 4096, 8192, 16384)


def read_games(path):
    with path.open(newline="") as file:
        games = []
        for row in csv.DictReader(file):
            game = {"agent": row.get("agent") or row["configuration"]}
            for key in ("seed", "score", "max_tile", "moves"):
                game[key] = int(row[key])
            game["seconds"] = float(row["seconds"])
            timing = row.get("decision_seconds")
            game["decision_seconds"] = float(timing) if timing else None
            game["source_file"] = row.get("source_file") or path.as_posix()
            if game["moves"] <= 0 or game["seconds"] <= 0:
                raise ValueError(f"{path}: invalid moves or runtime")
            if timing and not 0 < game["decision_seconds"] <= game["seconds"]:
                raise ValueError(f"{path}: invalid decision time")
            if row.get("decision_ms_per_move") and abs(
                float(row["decision_ms_per_move"]) - 1000 * game["decision_seconds"] / game["moves"]
            ) > 1e-8:
                raise ValueError(f"{path}: inconsistent decision time per move")
            games.append(game)
        return games


def group_games(games):
    groups = defaultdict(dict)
    for game in games:
        name, seed = game["agent"], game["seed"]
        if seed in groups[name]:
            raise ValueError(f"Duplicate game for {name}, seed {seed}")
        groups[name][seed] = game
    return groups


def audit(history):
    outcomes = {}
    lines = ["# Data audit", "", "| CSV | Configurations | Seeds | Records | Decision timing |",
             "| --- | --- | --- | ---: | --- |"]
    repeats = 0
    all_seeds = set()
    for path, games in history.items():
        variants, count, start = HISTORY[path]
        groups = group_games(games)
        seeds = set(range(start, start + count))
        if len(groups) != variants or any(set(rows) != seeds for rows in groups.values()):
            raise ValueError(f"{path}: unexpected configuration count or seed coverage")
        all_seeds.update(seeds)
        for game in games:
            name, seed = game["agent"], game["seed"]
            key = (ALIASES.get(name, name), seed)
            outcome = tuple(game[field] for field in ("score", "max_tile", "moves"))
            if key in outcomes:
                repeats += 1
                if outcomes[key] != outcome:
                    raise ValueError(f"{path}: outcome mismatch for {key}")
            outcomes[key] = outcome
        timing = sum(game["decision_seconds"] is not None for game in games)
        lines.append(f"| {path} | {', '.join(groups)} | {start}–{start + count - 1} | "
                     f"{len(games)} | {timing}/{len(games)} |")
    lines += ["", f"{sum(map(len, history.values())):,} historical records on {len(all_seeds):,} "
              f"unique seed values. {repeats:,} repeated configuration/seed records agree on "
              "score, maximum tile, and moves after mapping equivalent labels."]
    return "\n".join(lines) + "\n"


def write_csv(path, rows, fields=None, *, mode="w"):
    with path.open(mode, newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields or rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def build_matched(history):
    games = (read_games(FINAL / "matched-baselines-2000-2019.csv")
             + history["search/search-depth-3-final.csv"]
             + history["expert/expert-adaptive-pilot-2000-2004.csv"]
             + history["expert/expert-adaptive-2005-2019.csv"])
    groups = group_games(games)
    seeds = range(2000, 2020)
    if len(games) != 220 or set(groups) != set(AGENTS) or any(
        set(group) != set(seeds) for group in groups.values()
    ):
        raise ValueError("Expected 11 agents with one game per seed from 2000 through 2019")
    ordered = [groups[name][seed] for name in AGENTS for seed in seeds]
    if MATCHED.exists():
        if read_games(MATCHED) != ordered:
            raise ValueError(f"{MATCHED} differs from the source records")
    else:
        write_csv(MATCHED, ordered, GAME_FIELDS, mode="x")
    return ordered


def mean_interval(scores):
    """Fixed-seed percentile bootstrap interval for a mean score."""
    if len(scores) < 2:
        return None, None
    rng = Random(2048)
    means = sorted(mean(rng.choices(scores, k=len(scores))) for _ in range(2000))
    return means[50], means[1949]


def summarize(name, games, *, intervals=False):
    rows = list(games)
    scores = [row["score"] for row in rows]
    decision_ms = None
    if all(row["decision_seconds"] is not None for row in rows):
        decision_ms = 1000 * sum(row["decision_seconds"] for row in rows) / sum(
            row["moves"] for row in rows
        )
    low, high = mean_interval(scores) if intervals else (None, None)
    return dict(
        agent=name, games=len(rows), mean=mean(scores), median=median(scores), max=max(scores),
        score_sd=stdev(scores) if len(rows) > 1 else None,
        ci_low=low, ci_high=high,
        **{f"pct_{tile}": 100 * mean(row["max_tile"] >= tile for row in rows)
           for tile in TILE_THRESHOLDS},
        mean_moves=mean(row["moves"] for row in rows),
        mean_seconds=mean(row["seconds"] for row in rows), decision_ms=decision_ms,
    )


def compare(groups, summary):
    strongest = max(summary, key=lambda name: summary[name]["mean"])
    pairs = [(AGENTS[a], AGENTS[b]) for a, b in PAIRS] + [(AGENTS[0], strongest)]
    comparisons = []
    for a, b in pairs:
        if a == b or a not in groups or b not in groups:
            continue
        old, new = summary[a], summary[b]
        differences = [groups[b][seed]["score"] - game["score"] for seed, game in groups[a].items()]
        factor = new["mean"] / old["mean"] if old["mean"] else None
        comparisons.append(dict(
            from_agent=a, to_agent=b, mean_score_difference=new["mean"] - old["mean"],
            mean_score_change_pct=100 * (factor - 1) if factor is not None else None,
            score_multiplier=factor, wins=sum(diff > 0 for diff in differences),
            losses=sum(diff < 0 for diff in differences), ties=differences.count(0),
            change_2048_pp=new["pct_2048"] - old["pct_2048"],
            decision_time_ratio=(new["decision_ms"] / old["decision_ms"]
                                 if old["decision_ms"] and new["decision_ms"] else None),
        ))
    return comparisons


def pareto(summary):
    timed = [row for row in summary.values() if row["decision_ms"] is not None]
    return sorted((row for row in timed if not any(
        other["decision_ms"] <= row["decision_ms"] and other["mean"] >= row["mean"]
        and (other["decision_ms"] < row["decision_ms"] or other["mean"] > row["mean"])
        for other in timed
    )), key=lambda row: row["decision_ms"])


def heuristic_tables(history):
    tables = {}
    for label, file in (("ablation", "ablation-tuning"), ("tuning-v1", "custom-tuning-v1"),
                        ("tuning-v2", "custom-tuning-v2"), ("validation", "heuristic-validation")):
        groups = group_games(history[f"heuristics/{file}.csv"])
        rows = [summarize(name, games.values()) for name, games in groups.items()]
        for row in rows:
            row["mean_change_pct"] = 100 * (row["mean"] / rows[0]["mean"] - 1)
        tables[label] = rows
    return tables


def make_figures(summary, tables, frontier, title, directory, exploratory):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.ticker import StrMethodFormatter

    plt.rcParams.update({
        "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
        "figure.facecolor": "white", "svg.fonttype": "none",
    })
    directory.mkdir(parents=True, exist_ok=True)
    palette = ("#827d75", "#487384", "#5565a2", "#297b68")
    colors = dict(zip(AGENTS, (palette[0],) * 4 + (palette[1],) * 2
                      + (palette[2],) * 2 + (palette[3],) * 3))

    def save(fig, name):
        for suffix in ("png", "svg"):
            fig.savefig(directory / f"{name}.{suffix}", dpi=300, bbox_inches="tight")
        plt.close(fig)

    def bars(rows, name, heading, subtitle, labels, hues):
        fig, ax = plt.subplots(figsize=(9, 0.35 * len(rows) + 2.0), layout="constrained")
        ax.barh(labels, [row["mean"] for row in rows], color=hues)
        right_edges = []
        for index, row in enumerate(rows):
            left, right = row["ci_low"], row["ci_high"]
            if left is not None:
                ax.hlines(index, left, right, color="#343d40", linewidth=0.9)
                ax.vlines((left, right), index - 0.09, index + 0.09, color="#343d40", linewidth=0.9)
            right_edges.append(max(row["mean"], right if right is not None else row["mean"]))
            ax.annotate(f'{row["mean"]:,.0f}', (right_edges[-1], index), xytext=(5, 0),
                        textcoords="offset points", va="center")
        ax.invert_yaxis()
        ax.set(xlim=(0, max(right_edges) * 1.17 or 1), xlabel="Mean game score",
               title=f"{heading}\n{subtitle}")
        ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        save(fig, name)

    rows = list(summary.values())
    bars(rows, "01-agent-comparison", "Agent comparison", title, list(summary),
         [colors[name] for name in summary])

    rows = tables["ablation"][1:]
    changes = [row["mean_change_pct"] for row in rows]
    features = ("Positional shape", "Snake disorder", "Empty spaces", "Merge potential",
                "Immediate points", "Upward penalty")
    fig, ax = plt.subplots(figsize=(8.3, 4.1), layout="constrained")
    labels = dict(zip(("shape", "disorder", "empty", "pairs", "points", "up_penalty"), features))
    container = ax.barh([labels[row["agent"].removeprefix("Without ")] for row in rows], changes,
                        color=["#297b68" if change > 0 else "#ad6655" for change in changes])
    ax.axvline(0, color="#383d40", linewidth=0.8)
    ax.invert_yaxis()
    ax.set(xlim=(min(changes) - 11, max(changes) + 11),
           xlabel="Mean score change vs Human Strategy (%)",
           title="Removing one heuristic component\n100 games per configuration · seeds 100–199")
    ax.bar_label(container, fmt=lambda x: f"{x:+.1f}%", padding=5)
    save(fig, "02-heuristic-ablation")

    rows = tables["validation"]
    bars(rows, "03-heuristic-validation", "Held-out heuristic validation",
         "500 games per configuration · previously unseen seeds 1000–1499",
         ["Original Human", "No Shape", "No Shape + Less Empty", "Tuned Heuristic"],
         ["#487384", "#b2bbbd", "#b2bbbd", "#297b68"])

    depth_names = AGENTS[5:8]
    if all(name in summary for name in depth_names):
        rows = [summary[name] for name in depth_names]
        fig, axes = plt.subplots(1, 2, figsize=(9, 3.9), layout="constrained")
        fig.suptitle(f"Expectimax search depth\n{title}")
        for ax, key, label in ((axes[0], "mean", "Mean game score"),
                               (axes[1], "decision_ms", "Decision time (ms/move)")):
            points = [(i, row[key]) for i, row in enumerate(rows, 1) if row[key] is not None]
            if points:
                ax.plot(*zip(*points), marker="o", color=palette[2])
            ax.set(xlabel="Search depth (player moves)", ylabel=label)
            ax.set_xticks((1, 2, 3), ("1\nTuned Heuristic", "2", "3"))
            if key == "decision_ms" and points:
                ax.set_yscale("log")
            elif key == "mean":
                ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        save(fig, "04-search-depth")

    timed = [row for row in summary.values() if row["decision_ms"] is not None]
    if timed:
        fig, ax = plt.subplots(figsize=(10, 5.3), layout="constrained")
        ax.plot([row["decision_ms"] for row in frontier], [row["mean"] for row in frontier],
                linestyle="--", color="#676d6e", linewidth=1, label="Pareto frontier")
        offsets = {
            "Random": (-7, -15), "Human Strategy": (-8, -15),
            "Tuned Heuristic": (-8, 13), "Expectimax Depth 2": (8, -18),
            "Expectimax Depth 3": (-7, 12), "Adaptive Expectimax": (8, -18),
            "Expert Expectimax Depth 2": (7, 13), "Adaptive Expert Expectimax": (-7, 9),
        }
        short_names = {"Expert Expectimax Depth 2": "Expert Depth 2",
                       "Adaptive Expert Expectimax": "Adaptive Expert"}
        for row in timed:
            name = row["agent"]
            x, y = row["decision_ms"], row["mean"]
            ax.scatter(x, y, color=colors[name], zorder=3)
            if name in offsets:
                dx, dy = offsets[name]
                ax.annotate(short_names.get(name, name), (x, y), xytext=(dx, dy), textcoords="offset points",
                            ha="left" if dx > 0 else "right", fontsize=9)
        subtitle = f"{title}\nSeparate timing runs" if exploratory else title
        ax.set(xscale="log", xlabel="Mean decision time (ms/move, log scale)",
               ylabel="Mean game score", title=f"Score versus decision time\n{subtitle}")
        ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        ax.margins(x=0.23, y=0.18)
        ax.legend(loc="upper left", frameon=False)
        save(fig, "05-score-efficiency")

    fig, ax = plt.subplots(figsize=(9.2, 0.35 * len(summary) + 2.5), layout="constrained")
    labels = ("Below 512", "512", "1024", "2048", "4096", "8192", "16384+")
    hues = ("#d9dfdf", "#aebdbd", "#88a6af", "#5a8797", "#5374ab", "#3a5087", "#23345b")
    rows = list(summary.values())
    totals = [[100, *(row[f"pct_{tile}"] for tile in TILE_THRESHOLDS), 0] for row in rows]
    left = [0.0] * len(rows)
    for index, (label, hue) in enumerate(zip(labels, hues)):
        widths = [row[index] - row[index + 1] for row in totals]
        if any(widths):
            ax.barh(list(summary), widths, left=left, label=label, color=hue)
        left = [a + b for a, b in zip(left, widths)]
    ax.invert_yaxis()
    ax.set(xlim=(0, 100), xlabel="Share of games (%)", title=f"Maximum tile achieved\n{title}")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=4, frameon=False)
    save(fig, "06-maximum-tiles")


def independent_tables(directory, groups):
    """Write only complete seed pairs for the agents in this phase."""
    summary = {name: summarize(name, games.values(), intervals=True)
               for name, games in groups.items()}
    frontier = pareto(summary)
    directory.mkdir(parents=True, exist_ok=True)
    write_csv(directory / "agent-summary.csv", list(summary.values()))
    comparisons = compare(groups, summary)
    if comparisons:
        write_csv(directory / "matched-comparisons.csv", comparisons)
    if frontier:
        write_csv(directory / "pareto-frontier.csv", frontier)
    return summary, frontier


def seed_label(seeds):
    if not seeds:
        return "none"
    if len(seeds) == 1:
        return str(min(seeds))
    suffix = "" if max(seeds) - min(seeds) + 1 == len(seeds) else " (with gaps)"
    return f"{min(seeds)}–{max(seeds)}{suffix}"


def markdown_table(headers, rows):
    return "\n".join("| " + " | ".join(map(str, row)) + " |"
                     for row in (headers, ["---"] * len(headers), *rows))


def write_independent_analysis(root, manifest, history, records):
    """Analyze each independent phase separately and draft findings from measured values."""
    tables = heuristic_tables(history)
    (root / "data-audit.md").write_text(audit(history), encoding="utf-8")
    for label, rows in tables.items():
        write_csv(root / f"{label}-summary.csv", rows)

    status_rows = []
    main_summary, main_frontier, main_seeds = {}, [], set()
    fast_results = {}
    for label, spec in manifest["plan"].items():
        raw = records[label]
        groups = group_games(raw)
        seeds = set.intersection(*(set(groups.get(name, {})) for name in spec["agents"]))
        excluded = len(raw) - len(seeds) * len(spec["agents"])
        planned = len(spec["agents"]) * spec["count"]
        status = ("Disabled" if not planned else "Complete" if len(raw) == planned else
                  "Partial" if raw else "Pending")
        if label == "expert" and status == "Pending" and manifest.get(
            "last_stop", ""
        ).startswith("Optional expert phase skipped"):
            status = "Skipped"
        seed_range = range(spec["start"], spec["start"] + spec["count"])
        status_rows.append((label.capitalize(), status, seed_label(seed_range), seed_label(seeds),
                            len(seeds), f"{len(raw)}/{planned}", excluded))
        if not seeds:
            continue
        matched = {name: {seed: groups[name][seed] for seed in sorted(seeds)} for name in spec["agents"]}
        summary, frontier = independent_tables(root / label, matched)
        if label == "comprehensive":
            main_summary, main_frontier, main_seeds = summary, frontier, seeds
        if label == "fast":
            fast_results = summary

    if main_summary:
        title = f"{len(main_seeds)} matched games per agent · seeds {seed_label(main_seeds)} · independent"
        make_figures(main_summary, tables, main_frontier, title, root / "figures", False)

    historical = [row for games in history.values() for row in games]
    baseline_path = MATCHED.with_name("matched-baselines-2000-2019.csv")
    if baseline_path.exists():
        historical += read_games(baseline_path)
    independent = [row for games in records.values() for row in games]
    all_games = historical + independent
    peak = max(all_games, key=lambda row: row["score"])
    demo_pool = independent
    if main_summary:
        strongest = max(main_summary, key=lambda name: main_summary[name]["mean"])
        demo_pool = [row for row in independent if row["agent"] == strongest]
    demo = max(demo_pool, key=lambda row: row["score"], default=peak)
    unique_seeds = len({row["seed"] for row in all_games})
    unique_pairs = len({(ALIASES.get(row["agent"], row["agent"]), row["seed"]) for row in all_games})
    sessions = manifest["benchmark_wall_seconds"] / 3600
    game_hours = sum(row["seconds"] for row in independent) / 3600

    def display(value, digits=1):
        return "—" if value is None else f"{value:,.{digits}f}"

    def compare_sentence(a, b):
        old, new = main_summary[a], main_summary[b]
        change = f"{new['mean'] / old['mean'] - 1:+.1%}" if old["mean"] else "undefined % change"
        return f"{a} averaged {old['mean']:,.1f}; {b} averaged {new['mean']:,.1f} ({change})."

    lines = ["# Independent evaluation · findings", "",
             "The project compares eleven policies for the same four-direction game, from "
             "random play to heuristic and probabilistic search. Independent results below "
             "are kept separate from tuning, held-out heuristic validation, and the exploratory "
             "20-seed comparison.", "", "## Benchmark status", "",
             markdown_table(("Phase", "Status", "Planned seeds", "Matched seeds", "Matched N / agent",
                             "Saved / target games", "Unmatched rows excluded"), status_rows), "",
             f"Saved {len(independent):,} independent games. Saved game runtimes sum to "
             f"{game_hours:.2f} h. Recorded benchmark wall time over finalized sessions was "
             f"{sessions:.2f} h, excluding analysis. An abruptly killed session may be absent "
             "from the wall-clock total.", "", manifest.get("last_stop", ""), "",
             "The tables use the intersection of completed seeds across every agent in a phase. "
             "Unmatched games remain in the raw files and can enter the comparison after resumption.", "",
             "## Comprehensive matched comparison", ""]
    if main_summary:
        best = max(main_summary.values(), key=lambda row: row["mean"])
        median_best = max(main_summary.values(), key=lambda row: row["median"])
        fastest = min(main_summary.values(), key=lambda row: row["decision_ms"])
        lines += [
            f"**{best['agent']}** led mean score at **{best['mean']:,.1f}**. "
            f"**{median_best['agent']}** led median score at **{median_best['median']:,.1f}**. "
            f"**{fastest['agent']}** was fastest at **{fastest['decision_ms']:.3f} ms/move**.", "",
            markdown_table(
                ("Agent", "N", "Mean", "95% CI", "Median", "Max", "SD", "512+", "1024+", "2048+",
                 "4096+", "8192+", "16384+", "Moves/game", "s/game", "ms/move"),
                [(row["agent"], row["games"], display(row["mean"]),
                  "—" if row["ci_low"] is None else f"{row['ci_low']:,.0f}–{row['ci_high']:,.0f}",
                  display(row["median"]), row["max"], display(row["score_sd"]),
                  *(f"{row[f'pct_{tile}']:g}%" for tile in TILE_THRESHOLDS),
                  display(row["mean_moves"]), display(row["mean_seconds"], 3),
                  display(row["decision_ms"], 3)) for row in main_summary.values()]), "",
            "Intervals are fixed-seed 2,000-resample percentile bootstrap estimates for each "
            "mean. Paired comparisons report point estimates and matched wins, losses, and ties.", "",
            "Pareto frontier: " + ", ".join(row["agent"] for row in main_frontier) + ".", "",
            "[Paired comparisons](comprehensive/matched-comparisons.csv) · "
            "[Full metrics](comprehensive/agent-summary.csv) · "
            "[Pareto data](comprehensive/pareto-frontier.csv)", "",
        ]
        for tile in (2048, 4096, 8192):
            key = f"pct_{tile}"
            rate = max(row[key] for row in main_summary.values())
            leaders = ", ".join(row["agent"] for row in main_summary.values() if row[key] == rate)
            lines.append(f"- {tile}+ leader at {rate:.1f}% — {leaders}." if rate else
                         f"- No agent reached {tile} on the matched seeds.")
    else:
        lines.append("No fully matched comprehensive seed has finished yet. The historical comparison "
                     "remains available separately.")
    if fast_results:
        fast_best = max(fast_results.values(), key=lambda row: row["mean"])
        lines += ["", f"The [fast-agent phase](fast/agent-summary.csv) used {fast_best['games']} matched "
                  f"seeds. {fast_best['agent']} led it with {fast_best['mean']:,.1f} mean score."]

    ablation = {row["agent"]: row for row in tables["ablation"]}
    round_one = {row["agent"]: row["mean"] for row in tables["tuning-v1"]}
    round_two = {row["agent"]: row["mean"] for row in tables["tuning-v2"]}
    original, *_, tuned = tables["validation"]
    lines += ["", "## Discoveries", ""]
    if main_summary:
        lines += [f"1. **Simple rules.** {compare_sentence(AGENTS[0], AGENTS[1])}",
                  f"2. **Weighted strategy.** {compare_sentence(AGENTS[0], AGENTS[4])}"]
    lines += [
        f"3. **Ablation.** Removing merge potential changed mean score by "
        f"{ablation['Without pairs']['mean_change_pct']:+.1f}%, the largest loss. Removing empty-space "
        f"reward changed it by {ablation['Without empty']['mean_change_pct']:+.1f}%. Removing shape "
        f"gave the largest improvement, {ablation['Without shape']['mean_change_pct']:+.1f}%. "
        f"Removing immediate points changed it by {ablation['Without points']['mean_change_pct']:+.1f}%.",
        f"4. **Tuning on unseen seeds.** Across 500 validation seeds the mean went from "
        f"{original['mean']:,.1f} to {tuned['mean']:,.1f} ({tuned['mean_change_pct']:+.1f}%). "
        f"The 2048 rate went from {original['pct_2048']:.1f}% to {tuned['pct_2048']:.1f}%. "
        f"Doubling the pair weight increased the original mean from {round_one['Original Human']:,.1f} "
        f"to {round_one['Double Pairs']:,.1f}, but reduced the no-shape mean from "
        f"{round_two['No Shape']:,.1f} to {round_two['No Shape + Pairs 0.16']:,.1f}. "
        f"Quadrupling the pair weight under the original setting gave {round_one['Quadruple Pairs']:,.1f}. "
        "These interactions apply to the tested settings.",
    ]
    if main_summary:
        fixed2, fixed3 = (main_summary[AGENTS[i]] for i in (6, 7))
        expert, adaptive = (main_summary[AGENTS[i]] for i in (8, 10))
        lines += [
            f"5. **Probabilistic lookahead.** {compare_sentence(AGENTS[5], AGENTS[6])}",
            f"6. **Depth costs.** {compare_sentence(AGENTS[6], AGENTS[7])} "
            f"Decision time went from {fixed2['decision_ms']:.3f} to {fixed3['decision_ms']:.3f} ms/move.",
            f"7. **Evaluation and selective search.** {compare_sentence(AGENTS[6], AGENTS[8])} "
            f"Expert Depth 2 used {expert['decision_ms']:.3f} ms/move. "
            f"{compare_sentence(AGENTS[7], AGENTS[10])} Adaptive Expert used "
            f"{adaptive['decision_ms']:.3f} ms/move.",
        ]
        if MATCHED.exists():
            exploratory = {name: mean(game["score"] for game in games.values())
                           for name, games in group_games(read_games(MATCHED)).items()}
            lines += ["", "## Exploratory versus independent results", ""]
            for a, b in ((4, 5), (7, 8), (7, 10)):
                old, new = AGENTS[a], AGENTS[b]
                if old not in exploratory or new not in exploratory:
                    continue
                before = exploratory[new] - exploratory[old]
                after = main_summary[new]["mean"] - main_summary[old]["mean"]
                reversal = " The ordering reversed." if before * after < 0 else ""
                lines.append(f"- Exploratory {new} minus {old}: {before:+,.1f} points. "
                             f"Independent difference: {after:+,.1f} points.{reversal}")
    lines += ["", "### Heuristic weights", "",
              markdown_table(("Feature", "Original Human", "Tuned"),
                             [(key, HUMAN_WEIGHTS[key], TUNED_WEIGHTS[key]) for key in HUMAN_WEIGHTS]),
              "", "## Peak game and screenshots", ""]
    for caption, game in (("Highest saved score", peak), ("Independent replay candidate", demo)):
        if caption == "Independent replay candidate" and not independent:
            continue
        ms = game["decision_seconds"]
        timing = "unavailable" if ms is None else f"{1000 * ms / game['moves']:.3f} ms/move"
        lines.append(f"- {caption} — {game['agent']}, seed {game['seed']}, "
                     f"{game['score']:,} points, tile {game['max_tile']:,}, {game['moves']:,} moves, "
                     f"{game['seconds']:.2f} s game time, decision timing {timing}.")
    lines += ["", "Capture the actual agent selector during a normal game and the final board of the "
              "replay candidate. The launch below seeds new games. Select "
              f"**{demo['agent']}**, disable animations, set the shortest delay, and run.",
              "", "```sh",
              f"""uv run --locked python -c 'import play; from game import Game; play.Game = lambda: Game({demo["seed"]}); play.main()'""",
              "```", "", "## Figures", ""]
    if main_summary:
        for stem, caption in (
            ("01-agent-comparison", "Mean score across the matched agents, in development order."),
            ("02-heuristic-ablation", "Mean score changes when individual heuristic weights are set to zero."),
            ("03-heuristic-validation", "Mean score for four heuristic configurations on held-out seeds."),
            ("04-search-depth", "Mean score and decision cost at tuned search depths 1–3."),
            ("05-score-efficiency", "Score versus decision time, with the matched Pareto frontier."),
            ("06-maximum-tiles", "Distribution of each agent's largest tile at game over."),
        ):
            lines.append(f"- [{stem} PNG](figures/{stem}.png) · [SVG](figures/{stem}.svg). {caption}")
        lines += ["", "For a short report, use Figures 1, 2, 3, and 5. Add Figure 4 for a "
                  "search-focused explanation or Figure 6 to emphasize tile outcomes."]
    else:
        lines.append("Independent figures will be generated once a comprehensive seed is fully matched.")
    lines += ["", "## Limitations and project counts", "",
              f"- Eleven strategies and 21 automated tests at implementation freeze. "
              f"{len(historical):,} principal historical game records plus {len(independent):,} "
              f"independent game executions across {unique_seeds:,} distinct seed values and "
              f"{unique_pairs:,} distinct normalized configuration/seed pairs. The copied "
              "220-row exploratory comparison is excluded from these execution totals.",
              f"- Highest observed tile across these records is "
              f"{max(row['max_tile'] for row in all_games):,}.",
              "- Seed variance, sample size, limited weight exploration, and separate tuned and expert "
              "objectives limit generalization. Hardware load and cache state affect timings. Adaptive "
              "search uses one four-empty-cell threshold, and the comparison cannot isolate individual "
              "expert features or establish an optimal policy.",
              "- Expert evaluation adapts Robert Xiao’s MIT-licensed 2048-ai heuristic. "
              "[Upstream evaluator](https://github.com/nneonneo/2048-ai/blob/master/2048.cpp#L73-L138)",
              "", "## Suggested 4–6 page outline", "",
              "1. Motivation and the four-action game.",
              "2. Agent progression and matched-seed evaluation.",
              "3. Ablation and held-out tuning results.",
              "4. Lookahead, expert evaluation, and score–time results.",
              "5. Limitations, what the comparison supports, and the playable demo.",
              "", "## Resume or regenerate", "",
              "Run the original caffeinate command from the repository root to resume. Add "
              "`--analysis-only` to regenerate from the saved rows. See the "
              "[run instructions](../../../docs/experiments.md#independent-unattended-evaluation)."]
    (root / "findings.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, nargs="+", help="fresh benchmark CSVs on disjoint seed batches")
    parser.add_argument("--output-dir", type=Path, help="directory for tables")
    parser.add_argument("--figures-dir", type=Path, help="directory for PNG and SVG figures")
    args = parser.parse_args()
    if args.inputs and not (args.output_dir and args.figures_dir):
        parser.error("fresh benchmark inputs require separate --output-dir and --figures-dir")
    output = args.output_dir or FINAL
    figures = args.figures_dir or RESULTS / "figures"
    if args.inputs and (output.resolve() == FINAL.resolve() or figures.resolve() == (RESULTS / "figures").resolve()):
        parser.error("fresh outputs must be separate from the exploratory tables and figures")
    history = {path: read_games(RESULTS / path) for path in HISTORY}
    audit_text = audit(history)
    games = ([game for path in args.inputs for game in read_games(path)] if args.inputs
             else build_matched(history))
    groups = group_games(games)
    seeds = set(next(iter(groups.values())))
    if set(groups) - set(AGENTS) or any(set(group) != seeds for group in groups.values()):
        raise ValueError("Expected known agents with identical seed coverage")
    if args.inputs and seeds & {game["seed"] for rows in history.values() for game in rows}:
        raise ValueError("Fresh benchmark seeds overlap the historical data")
    qualifier = "independent" if args.inputs else "exploratory"
    title = f"{len(seeds)} games per agent · seeds {min(seeds)}–{max(seeds)}"
    if max(seeds) - min(seeds) + 1 != len(seeds):
        title = title.replace("seeds ", "seeds within ")
    summary = {name: summarize(name, groups[name].values()) for name in AGENTS if name in groups}
    comparisons = compare(groups, summary)
    frontier = pareto(summary)
    tables = heuristic_tables(history)

    output.mkdir(parents=True, exist_ok=True)
    (output / "data-audit.md").write_text(audit_text, encoding="utf-8")
    write_csv(output / "agent-summary.csv", list(summary.values()))
    if comparisons:
        write_csv(output / "matched-comparisons.csv", comparisons)
    if frontier:
        write_csv(output / "pareto-frontier.csv", frontier)
    for key, rows in tables.items():
        write_csv(output / f"{key}-summary.csv", rows)
    make_figures(summary, tables, frontier, f"{title} · {qualifier}", figures, not args.inputs)
    peak = max((game for rows in (*history.values(), games) for game in rows), key=lambda row: row["score"])
    print(f"Peak game: {peak}")
    print("Pareto frontier:", ", ".join(row["agent"] for row in frontier))
    print(f"Tables in {output}, figures in {figures}")


if __name__ == "__main__":
    main()
