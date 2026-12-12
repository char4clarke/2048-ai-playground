# Data audit

| CSV | Configurations | Seeds | Records | Decision timing |
| --- | --- | --- | ---: | --- |
| baseline/results.csv | Random, Simple Corner, Smart Corner, Greedy, Human Strategy | 0–99 | 500 | 0/500 |
| baseline/tuned-baseline.csv | Random, Simple Corner, Smart Corner, Greedy, Human Strategy, Tuned | 0–99 | 600 | 0/600 |
| heuristics/ablation-tuning.csv | Human Strategy, Without shape, Without disorder, Without empty, Without pairs, Without points, Without up_penalty | 100–199 | 700 | 0/700 |
| heuristics/custom-tuning-v1.csv | Original Human, No Shape, Weak Shape, Double Pairs, Quadruple Pairs, Double Empty, Simplified Human, Survival First | 100–199 | 800 | 0/800 |
| heuristics/custom-tuning-v2.csv | Original Human, No Shape, No Shape + Pairs 0.12, No Shape + Pairs 0.16, No Shape + Pairs 0.20, No Shape + Less Empty, No Shape + Less Disorder, No Shape + More Disorder, No Shape + No Up Penalty | 100–199 | 900 | 0/900 |
| heuristics/heuristic-validation.csv | Original Human, No Shape, No Shape + Less Empty, No Shape + More Disorder | 1000–1499 | 2000 | 0/2000 |
| search/search-smoke-1000.csv | Tuned Heuristic, Expectimax Depth 1, Expectimax Depth 2, Expectimax Depth 3 | 1000–1000 | 4 | 4/4 |
| search/search-depth-2-final.csv | Tuned Heuristic, Expectimax Depth 2 | 2000–2099 | 200 | 200/200 |
| search/search-depth-3-final.csv | Tuned Heuristic, Expectimax Depth 2, Expectimax Depth 3 | 2000–2019 | 60 | 60/60 |
| expert/expert-adaptive-pilot-2000-2004.csv | Expert Expectimax Depth 2, Adaptive Expectimax, Adaptive Expert Expectimax | 2000–2004 | 15 | 15/15 |
| expert/expert-adaptive-2005-2019.csv | Expert Expectimax Depth 2, Adaptive Expectimax, Adaptive Expert Expectimax | 2005–2019 | 45 | 45/45 |

5,824 historical records on 800 unique seed values. 942 repeated configuration/seed records agree on score, maximum tile, and moves after mapping equivalent labels.
