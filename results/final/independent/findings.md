# Independent evaluation · findings

The project compares eleven policies for the same four-direction game, from random play to heuristic and probabilistic search. Independent results below are kept separate from tuning, held-out heuristic validation, and the exploratory 20-seed comparison.

## Benchmark status

| Phase | Status | Planned seeds | Matched seeds | Matched N / agent | Saved / target games | Unmatched rows excluded |
| --- | --- | --- | --- | --- | --- | --- |
| Comprehensive | Complete | 3000–3074 | 3000–3074 | 75 | 825/825 | 0 |
| Fast | Complete | 4000–4499 | 4000–4499 | 500 | 4000/4000 | 0 |
| Expert | Skipped | 5000–5049 | none | 0 | 0/150 | 0 |

Saved 4,825 independent games. Saved game runtimes sum to 6.99 h. Recorded benchmark wall time over finalized sessions was 6.99 h, excluding analysis. An abruptly killed session may be absent from the wall-clock total.

Optional expert phase skipped because the remaining budget was too short.

The tables use the intersection of completed seeds across every agent in a phase. Unmatched games remain in the raw files and can enter the comparison after resumption.

## Comprehensive matched comparison

**Adaptive Expert Expectimax** led mean score at **62,932.8**. **Adaptive Expert Expectimax** led median score at **59,960.0**. **Random** was fastest at **0.025 ms/move**.

| Agent | N | Mean | 95% CI | Median | Max | SD | 512+ | 1024+ | 2048+ | 4096+ | 8192+ | 16384+ | Moves/game | s/game | ms/move |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Random | 75 | 1,078.7 | 954–1,203 | 1,028.0 | 2904 | 541.2 | 0% | 0% | 0% | 0% | 0% | 0% | 116.6 | 0.008 | 0.025 |
| Simple Corner | 75 | 2,042.5 | 1,840–2,266 | 1,892.0 | 4076 | 947.1 | 0% | 0% | 0% | 0% | 0% | 0% | 190.3 | 0.013 | 0.026 |
| Smart Corner | 75 | 3,962.5 | 3,578–4,379 | 3,676.0 | 10540 | 1,745.7 | 26.6667% | 1.33333% | 0% | 0% | 0% | 0% | 310.7 | 0.034 | 0.067 |
| Greedy | 75 | 3,175.3 | 2,858–3,512 | 3,060.0 | 7288 | 1,429.7 | 14.6667% | 0% | 0% | 0% | 0% | 0% | 263.1 | 0.024 | 0.048 |
| Human Strategy | 75 | 12,337.4 | 10,685–14,010 | 12,568.0 | 36360 | 7,267.9 | 84% | 49.3333% | 10.6667% | 0% | 0% | 0% | 750.4 | 0.118 | 0.112 |
| Tuned Heuristic | 75 | 12,501.2 | 10,814–14,289 | 11,852.0 | 35336 | 8,035.1 | 81.3333% | 56% | 20% | 0% | 0% | 0% | 734.4 | 0.114 | 0.110 |
| Expectimax Depth 2 | 75 | 28,268.2 | 25,007–31,428 | 28,252.0 | 62040 | 14,738.1 | 97.3333% | 85.3333% | 66.6667% | 10.6667% | 0% | 0% | 1,476.2 | 6.080 | 4.071 |
| Expectimax Depth 3 | 75 | 42,813.3 | 39,230–46,460 | 37,260.0 | 80596 | 16,271.9 | 100% | 98.6667% | 92% | 33.3333% | 0% | 0% | 2,120.0 | 160.933 | 75.848 |
| Expert Expectimax Depth 2 | 75 | 26,863.6 | 23,791–29,912 | 26,092.0 | 70460 | 14,063.7 | 97.3333% | 92% | 56% | 10.6667% | 0% | 0% | 1,404.0 | 3.069 | 2.140 |
| Adaptive Expectimax | 75 | 37,117.2 | 32,685–41,831 | 35,044.0 | 79536 | 20,174.2 | 98.6667% | 90.6667% | 74.6667% | 32% | 0% | 0% | 1,839.0 | 37.255 | 20.205 |
| Adaptive Expert Expectimax | 75 | 62,932.8 | 55,340–70,595 | 59,960.0 | 174600 | 35,667.4 | 98.6667% | 97.3333% | 92% | 60% | 14.6667% | 0% | 2,895.9 | 63.367 | 21.826 |

Intervals are fixed-seed 2,000-resample percentile bootstrap estimates for each mean. Paired comparisons report point estimates and matched wins, losses, and ties.

Pareto frontier: Random, Simple Corner, Greedy, Smart Corner, Tuned Heuristic, Expert Expectimax Depth 2, Expectimax Depth 2, Adaptive Expectimax, Adaptive Expert Expectimax.

[Paired comparisons](comprehensive/matched-comparisons.csv) · [Full metrics](comprehensive/agent-summary.csv) · [Pareto data](comprehensive/pareto-frontier.csv)

- 2048+ leader at 92.0% — Expectimax Depth 3, Adaptive Expert Expectimax.
- 4096+ leader at 60.0% — Adaptive Expert Expectimax.
- 8192+ leader at 14.7% — Adaptive Expert Expectimax.

The [fast-agent phase](fast/agent-summary.csv) used 500 matched seeds. Expert Expectimax Depth 2 led it with 32,263.5 mean score.

## Discoveries

1. **Simple rules.** Random averaged 1,078.7; Simple Corner averaged 2,042.5 (+89.3%).
2. **Weighted strategy.** Random averaged 1,078.7; Human Strategy averaged 12,337.4 (+1043.7%).
3. **Ablation.** Removing merge potential changed mean score by -64.9%, the largest loss. Removing empty-space reward changed it by -37.8%. Removing shape gave the largest improvement, +14.3%. Removing immediate points changed it by +0.4%.
4. **Tuning on unseen seeds.** Across 500 validation seeds the mean went from 11,367.0 to 13,811.3 (+21.5%). The 2048 rate went from 8.8% to 18.0%. Doubling the pair weight increased the original mean from 12,295.8 to 13,661.4, but reduced the no-shape mean from 14,056.6 to 11,468.4. Quadrupling the pair weight under the original setting gave 10,332.9. These interactions apply to the tested settings.
5. **Probabilistic lookahead.** Tuned Heuristic averaged 12,501.2; Expectimax Depth 2 averaged 28,268.2 (+126.1%).
6. **Depth costs.** Expectimax Depth 2 averaged 28,268.2; Expectimax Depth 3 averaged 42,813.3 (+51.5%). Decision time went from 4.071 to 75.848 ms/move.
7. **Evaluation and selective search.** Expectimax Depth 2 averaged 28,268.2; Expert Expectimax Depth 2 averaged 26,863.6 (-5.0%). Expert Depth 2 used 2.140 ms/move. Expectimax Depth 3 averaged 42,813.3; Adaptive Expert Expectimax averaged 62,932.8 (+47.0%). Adaptive Expert used 21.826 ms/move.

## Exploratory versus independent results

- Exploratory Tuned Heuristic minus Human Strategy: -1,884.2 points. Independent difference: +163.8 points. The ordering reversed.
- Exploratory Expert Expectimax Depth 2 minus Expectimax Depth 3: -10,871.4 points. Independent difference: -15,949.7 points.
- Exploratory Adaptive Expert Expectimax minus Expectimax Depth 3: +31,160.8 points. Independent difference: +20,119.5 points.

### Heuristic weights

| Feature | Original Human | Tuned |
| --- | --- | --- |
| shape | 3.0 | 0.0 |
| disorder | 2.0 | 3.0 |
| empty | 0.12 | 0.12 |
| pairs | 0.08 | 0.08 |
| points | 0.15 | 0.15 |
| up_penalty | 0.25 | 0.25 |

## Peak game and screenshots

- Highest saved score — Adaptive Expert Expectimax, seed 3038, 174,600 points, tile 8,192, 7,312 moves, 153.09 s game time, decision timing 20.880 ms/move.
- Independent replay candidate — Adaptive Expert Expectimax, seed 3038, 174,600 points, tile 8,192, 7,312 moves, 153.09 s game time, decision timing 20.880 ms/move.

Capture the actual agent selector during a normal game and the final board of the replay candidate. The launch below seeds new games. Select **Adaptive Expert Expectimax**, disable animations, set the shortest delay, and run.

```sh
uv run --locked python -c 'import play; from game import Game; play.Game = lambda: Game(3038); play.main()'
```

## Figures

- [01-agent-comparison PNG](figures/01-agent-comparison.png) · [SVG](figures/01-agent-comparison.svg). Mean score across the matched agents, in development order.
- [02-heuristic-ablation PNG](figures/02-heuristic-ablation.png) · [SVG](figures/02-heuristic-ablation.svg). Mean score changes when individual heuristic weights are set to zero.
- [03-heuristic-validation PNG](figures/03-heuristic-validation.png) · [SVG](figures/03-heuristic-validation.svg). Mean score for four heuristic configurations on held-out seeds.
- [04-search-depth PNG](figures/04-search-depth.png) · [SVG](figures/04-search-depth.svg). Mean score and decision cost at tuned search depths 1–3.
- [05-score-efficiency PNG](figures/05-score-efficiency.png) · [SVG](figures/05-score-efficiency.svg). Score versus decision time, with the matched Pareto frontier.
- [06-maximum-tiles PNG](figures/06-maximum-tiles.png) · [SVG](figures/06-maximum-tiles.svg). Distribution of each agent's largest tile at game over.

For a short report, use Figures 1, 2, 3, and 5. Add Figure 4 for a search-focused explanation or Figure 6 to emphasize tile outcomes.

## Limitations and project counts

- Eleven strategies and 21 automated tests at implementation freeze. 5,924 principal historical game records plus 4,825 independent game executions across 1,375 distinct seed values and 9,807 distinct normalized configuration/seed pairs. The copied 220-row exploratory comparison is excluded from these execution totals.
- Highest observed tile across these records is 8,192.
- Seed variance, sample size, limited weight exploration, and separate tuned and expert objectives limit generalization. Hardware load and cache state affect timings. Adaptive search uses one four-empty-cell threshold, and the comparison cannot isolate individual expert features or establish an optimal policy.
- Expert evaluation adapts Robert Xiao’s MIT-licensed 2048-ai heuristic. [Upstream evaluator](https://github.com/nneonneo/2048-ai/blob/master/2048.cpp#L73-L138)

## Suggested 4–6 page outline

1. Motivation and the four-action game.
2. Agent progression and matched-seed evaluation.
3. Ablation and held-out tuning results.
4. Lookahead, expert evaluation, and score–time results.
5. Limitations, what the comparison supports, and the playable demo.

## Resume or regenerate

Run the original caffeinate command from the repository root to resume. Add `--analysis-only` to regenerate from the saved rows. See the [run instructions](../../../docs/experiments.md#independent-unattended-evaluation).
