# 2048 AI Playground · findings for the report

2048 offers at most four legal directions at each turn. The project starts
with random, corner, and immediate-score policies, then adds human-inspired
board evaluation, tunes its weights, and uses expectimax to account for random
spawns. Robert Xiao’s rank-based evaluator and adaptive depth explore how much
score a search can gain for its computation budget.

## Matched agent results

These are exploratory results on seeds **2000–2019**, with 20 games per agent.
Five inexpensive agents were run for this comparison. The six remaining
agents use saved games. Score SD is the sample standard deviation. Mean
decision time is total time inside agent calls divided by total moves.
Tile rates mean reaching at least the stated tile.

| Agent | N | Mean | Median | Max | Score SD | 2048+ | 4096+ | 8192+ | s/game | ms/move |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Random | 20 | 1,274.0 | 1,266 | 2,760 | 687.7 | 0% | 0% | 0% | 0.008 | 0.025 |
| Simple Corner | 20 | 2,296.0 | 2,398 | 3,608 | 907.1 | 0% | 0% | 0% | 0.014 | 0.025 |
| Greedy | 20 | 3,524.2 | 3,044 | 7,584 | 1,895.5 | 0% | 0% | 0% | 0.029 | 0.052 |
| Smart Corner | 20 | 3,972.8 | 3,706 | 7,564 | 1,578.5 | 0% | 0% | 0% | 0.035 | 0.067 |
| Human Strategy | 20 | 13,726.4 | 12,466 | 31,948 | 7,977.0 | 20% | 0% | 0% | 0.142 | 0.121 |
| Tuned Heuristic | 20 | 11,842.2 | 11,822 | 36,560 | 7,304.2 | 5% | 0% | 0% | 0.121 | 0.119 |
| Expectimax Depth 2 | 20 | 24,697.4 | 24,986 | 37,996 | 10,598.2 | 60% | 0% | 0% | 5.619 | 4.176 |
| Expectimax Depth 3 | 20 | 42,122.8 | 37,622 | 76,888 | 21,718.9 | 75% | 45% | 0% | 160.926 | 77.709 |
| Expert Expectimax Depth 2 | 20 | 31,251.4 | 31,966 | 71,604 | 17,593.7 | 70% | 15% | 0% | 4.066 | 2.482 |
| Adaptive Expectimax | 20 | 31,609.6 | 32,614 | 66,068 | 14,615.9 | 70% | 10% | 0% | 35.837 | 21.634 |
| Adaptive Expert Expectimax | 20 | 73,283.6 | 70,352 | 156,552 | 28,194.1 | 100% | 85% | 10% | 78.999 | 23.448 |

[Game-level data](final/matched-agents-2000-2019.csv) ·
[Full-precision summary](final/agent-summary.csv) ·
[Source audit](final/data-audit.md)

## Seven findings

1. **Board strategy made a large difference with the same four controls.**
   Human Strategy averaged 13,726.4 points against Random’s 1,274.0, a
   10.77× difference. It won all 20 seed pairs and reached 2048 in four games
   while Random reached it in zero. Adaptive Expert eventually averaged
   57.52× Random’s score.
2. **Merge potential and working space were the most consequential terms
   in the original heuristic on tuning seeds.** Removing merge potential
   reduced mean score by 64.9%, and removing the empty-space reward reduced
   it by 37.8%. Removing the positional shape reward increased mean score by
   14.3%, the largest improvement from removal. Removing immediate merge
   points changed mean score by only +0.4%. This tests the explicit score
   term under the original weights, so it leaves open whether merges or
   immediate points help under other configurations.
3. **Weight effects depended on the other terms.** Doubling the pair weight
   from 0.08 to 0.16 raised the original heuristic mean from 12,295.8 to
   13,661.4. The same increase with shape already disabled lowered the mean
   from 14,056.6 to 11,468.4. Quadrupling the original pair weight to 0.32
   also lowered the mean, to 10,332.9. These paired observations support
   an interaction in this tuning regime.
4. **Tuning helped on the 500 held-out seeds, with a reversal on the 20-seed
   comparison.** On seeds 1000–1499, tuning raised the mean from 11,367.0 to
   13,811.3 (+21.5%) and the 2048 rate from 8.8% to 18.0% (+9.2 percentage
   points). On seeds 2000–2019, it averaged 13.7% below the original and
   won 8 of 20 pairs. Treat the 500-game result as the stronger estimate
   for these two settings and report both observations.
5. **Lookahead increased score and decision cost.** Tuned expectimax
   advanced from 11,842.2 at depth 1 to 24,697.4 at depth 2 (+108.6%), then
   to 42,122.8 at depth 3 (+70.6%). The depth-3 agent won 15 of 20 against
   depth 2, but its mean decision time rose from 4.176 to 77.709 ms,
   about 18.6×. Depth 1 is the tuned one-move policy, verified behaviorally.
6. **Expert Depth 2 was the faster search option.** It averaged 31,251.4,
   26.5% above Tuned Depth 2 while using 0.59× its mean decision time.
   It averaged 25.8% below Tuned Depth 3 across all 20 seeds despite
   outperforming that agent on four of the initial five pilot seeds.
   Adaptive Tuned averaged 25.0% below fixed tuned depth 3 while using
   0.28× its decision time.
7. **Adaptive Expert had the highest mean score in this comparison.** It
   averaged 73,283.6, up 74.0% from Tuned Depth 3, with 18 wins in 20
   pairs and about 0.30× its mean decision time. It reached at least
   2048 in every game, 4096 in 17, and 8192 in two. Better evaluation and
   selective lookahead are plausible explanations. These runs evaluate
   whole agents, so they cannot isolate the contribution of one expert
   feature, caching, or the depth threshold.

## Original and tuned weights

| Feature | Human Strategy | Tuned Heuristic |
| --- | ---: | ---: |
| Positional shape | 3.0 | 0.0 |
| Snake disorder penalty | 2.0 | 3.0 |
| Empty spaces | 0.12 | 0.12 |
| Merge potential | 0.08 | 0.08 |
| Immediate merge points | 0.15 | 0.15 |
| Upward-move penalty | 0.25 | 0.25 |

[Exploratory ablation](final/ablation-summary.csv) ·
[Tuning round 1](final/tuning-v1-summary.csv) ·
[Tuning round 2](final/tuning-v2-summary.csv) ·
[Held-out validation](final/validation-summary.csv)

## Selected paired comparisons

Changes, score multipliers, win/loss/tie counts, and decision-time ratios
refer to the second agent relative to the first. Percentage points show the
change in the fraction reaching at least 2048.

| Comparison | Mean score change | Score factor | W/L/T | 2048 change (pp) | Decision time factor |
| --- | --- | --- | --- | --- | --- |
| Random → Human Strategy | +977.4% | 10.77× | 20/0/0 | +20 | 4.909× |
| Human Strategy → Tuned Heuristic | -13.7% | 0.86× | 8/12/0 | -15 | 0.985× |
| Tuned Heuristic → Tuned D2 | +108.6% | 2.09× | 16/4/0 | +55 | 35.092× |
| Tuned D2 → Tuned D3 | +70.6% | 1.71× | 15/5/0 | +15 | 18.609× |
| Tuned D2 → Expert D2 | +26.5% | 1.27× | 11/9/0 | +10 | 0.594× |
| Tuned D3 → Expert D2 | -25.8% | 0.74× | 5/15/0 | -5 | 0.032× |
| Tuned D3 → Adaptive Tuned | -25.0% | 0.75× | 9/11/0 | -5 | 0.278× |
| Expert D2 → Adaptive Expert | +134.5% | 2.34× | 19/1/0 | +30 | 9.447× |
| Tuned D3 → Adaptive Expert | +74.0% | 1.74× | 18/2/0 | +25 | 0.302× |
| Random → Adaptive Expert | +5652.2% | 57.52× | 20/0/0 | +100 | 952.854× |

The observed score/time [Pareto frontier](final/pareto-frontier.csv) contains
Random, Simple Corner, Greedy, Smart Corner, Tuned Heuristic, Human Strategy,
Expert Depth 2, Adaptive Tuned, and Adaptive Expert. Fixed tuned depths 2 and
3 are dominated by Expert Depth 2 and Adaptive Expert, respectively. Several
frontier points have very similar timings or scores, making their membership
sensitive to timing noise and the sample of seeds.

## Figures and suggested captions

1. [Agent comparison](figures/01-agent-comparison.png) · [SVG](figures/01-agent-comparison.svg).
   Mean score for all 11 strategies on 20 shared seeds, ordered by project
   progression. The strongest observed configuration was Adaptive Expert.
2. [Heuristic ablation](figures/02-heuristic-ablation.png) · [SVG](figures/02-heuristic-ablation.svg).
   Mean score change after dropping one feature on 100 exploratory seeds.
   Pair and empty-space removal had the largest costs; shape removal helped.
3. [Heuristic validation](figures/03-heuristic-validation.png) · [SVG](figures/03-heuristic-validation.svg).
   Four finalist configurations on 500 previously unseen seeds. The tuned
   configuration averaged 21.5% more than the original.
4. [Search depth](figures/04-search-depth.png) · [SVG](figures/04-search-depth.svg).
   Mean tuned score and decision cost at depths 1–3 on the same 20 seeds.
   The time panel uses a log scale.
5. [Score and efficiency](figures/05-score-efficiency.png) · [SVG](figures/05-score-efficiency.svg).
   Score versus aggregate decision time per move on the 20 matched seeds,
   with the empirical Pareto frontier dashed. Timings come from separate runs.

For a short report, use **Figures 1, 2, and 5**. Add Figure 3 when the validation
reversal is central to the discussion. Figure 4 can be omitted if the
depth/time comparison is stated in the text.

## Scope, counts, and limitations

- **11 distinct strategies and 21 automated tests.** Depth 1 is an equivalent
  control. The 11 historical files hold **5,824 game records**. Adding the
  100 timed baseline games gives **5,924 principal game records on 800
  distinct seed values**. The 220-row combined CSV reuses those records and
  adds zero runs. Earlier verification reruns used to recover tuning settings
  are outside these dataset counts.
- The audit found zero missing or duplicate agent/seed rows within the
  recorded experiments and zero outcome discrepancies across 942 repeated
  records with equivalent labels. Earlier baseline and heuristic files lack
  decision timing. The final matched comparison uses timed baseline games
  and saved search/expert records. Timing remains sensitive to load, run
  order, and cache state. Exact early settings for Simplified Human and
  Survival First are unavailable.
- Expensive agents have only 20 matched games here. The expert pilot and
  earlier exploratory results influenced later selection. Tuning covered a
  limited set of weights, and the experiment did not establish an optimal
  strategy. Expert and human-inspired search have different objectives and
  terminal scoring. The expert evaluator adapts externally developed work.
  [Xiao’s 2048-ai evaluator](https://github.com/nneonneo/2048-ai/blob/master/2048.cpp#L73-L138)
  · [MIT notice](../LICENSE-2048-ai)
- **Peak saved game** was Adaptive Expert Expectimax on seed **2005**, with
  **156,552 points**, an **8192** tile, and **6,480 moves**.
  [Saved game records](expert/expert-adaptive-2005-2019.csv)

## GUI screenshots

One screenshot can show the agent picker open on an ordinary mid-game board.
A second can show the 8192 tile and score from the saved peak game. The GUI
has no built-in seed control, but this local launch injects the selected seed
without editing the GUI. Select **Adaptive Expert Expectimax**, turn off
animations, set the delay slider to its minimum, and click **Run**. The
headless record took considerably less time than a GUI replay may take.

```sh
uv run --locked python -c 'import play; from game import Game; play.Game = lambda: Game(2005); play.main()'
```

## Independent follow-up runs

The saved datasets contain no seeds at or above 3000. The comprehensive run
is the better choice if the report’s main claim concerns Adaptive Expert
versus fixed depth 3. The faster run answers whether Expert Depth 2 improves
the fixed depth-2 trade-off across more seeds.

```sh
# All 11 agents on 30 fresh seeds. Estimate: about 2 h 23 min.
uv run --locked python benchmark.py --all-agents --games 30 --start-seed 3000 --time-decisions --progress --output results/final/independent-all-3000-3029.csv

# Optional extension to 50 total seeds. Combined estimate: about 3 h 58 min.
uv run --locked python benchmark.py --all-agents --games 20 --start-seed 3030 --time-decisions --progress --output results/final/independent-all-3030-3049.csv

# Faster eight-agent comparison on a separate 100 seeds. Estimate: about 17 min.
uv run --locked python benchmark.py --agents Random "Simple Corner" Greedy "Smart Corner" "Human Strategy" "Tuned Heuristic" "Expectimax Depth 2" "Expert Expectimax Depth 2" --games 100 --start-seed 3100 --time-decisions --progress --output results/final/independent-fast-3100-3199.csv
```

The estimates multiply mean seconds per game from the matched data by the
requested game counts and sum across agents. Later seeds can yield longer or
shorter games. The runner flushes completed game rows and rejects an existing
output path. To split a run into batches, use distinct seed ranges and
filenames. To resume an interrupted run, inspect the saved rows and run each
unfinished agent from its first missing seed into a new file. Leave out
agents already complete.

Generate separate tables and figures from fresh results. Pass additional
nonoverlapping batch files after `--inputs` if applicable. The two historical
heuristic figures remain explicitly tied to their original seed ranges.
The search-depth panel requires the complete depth series.

```sh
# Regenerate the historical comparison and figures.
uv run --locked --with matplotlib==3.11.2 python analyze.py

# Regenerate for a completed independent run.
uv run --locked --with matplotlib==3.11.2 python analyze.py --inputs results/final/independent-all-3000-3029.csv --output-dir results/final/independent-all-tables --figures-dir results/figures/independent-all
```
