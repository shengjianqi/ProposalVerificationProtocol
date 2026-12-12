# Autonomous Scientific Discovery Network

This optional experiment asks whether predictive differences can select the next measurement without first registering a written claim. It runs independently of the PVP log format. The prototype has a fixed set of models, two possible measurements and synthetic outcomes. It uses no network service, external model or instrument.

From the repository root run `python -m asdn.demo`. The JSON lists the prior weights, forecasts for outcome one, selection score, observed bit and posterior weights in each round.

| Measurement | Model A | Model B | Model C | Cost |
| --- | ---: | ---: | ---: | ---: |
| X | 1/4 | 1/4 | 3/4 | 1 |
| Y | 1/4 | 3/4 | 1/4 | 1 |

Each entry is the probability of a one. The selector maximizes the weighted variance of these probabilities divided by measurement cost. Ties go to the first listed measurement. The score describes disagreement about the next bit. It does not measure expected entropy reduction or guarantee an optimal sequence.

1. The initial weights are equal. X and Y tie at 1/18, so X is selected. The program freezes the forecasts in memory before updating on the synthetic outcome zero. Bayes' rule gives weights (3, 3, 1)/7.
2. Y now scores 3/49, exceeding X at 3/98. After observing a synthetic one on Y, the weights are (3, 9, 1)/13. The demonstration ends after these two observations.

The update assumes conditionally independent observations given the model and selected experiments. If no available experiment separates positive-weight models, the selector returns no plan. Agreement can reflect a shared modeling error. An observation assigned zero probability by every active model makes the update undefined and raises an error. The demonstration neither authenticates timestamps nor generates a new theory. Its JSON is a calculated trace, separate from the two PVP event types.

## What if all three models make the same mistake?

Run `python -m asdn.compare --budget 6` from the repository root. This benchmark adds a third measurement Z. Every candidate predicts a zero on Z with certainty. The program enumerates both observation outcomes and random action choices with rational arithmetic. Budgets from 0 to 12 are accepted. All measurements cost one unit.

The two columns describe **different synthetic worlds**. In both, a hidden model is drawn uniformly once and determines the X and Y probabilities above.

- **Error** is the probability of selecting the wrong model by maximum posterior weight after the budget is spent. Here every Z reading is zero, as predicted.
- **Detection** is the chance of seeing at least one unexpected one on Z by the same deadline. Here each visit to Z independently returns one with probability 1/3. A one ends the run. A zero carries no information about which model controls X and Y.

| Policy | How it spends six measurements | Error | Detection |
| --- | --- | ---: | ---: |
| cycle | Repeat X, Y, Z in order | 11/32 | 5/9 |
| uniform | Draw independently from X, Y, Z with equal probability | 93391/279936 | 269297/531441 |
| greedy | Choose the largest posterior variance of forecasts | 419/2048 | 0 |
| guarded | Reserve every third trial for Z and use greedy selection otherwise | 35/128 | 5/9 |

Greedy has the lowest classification error among these four policies, yet never checks Z. Every finite X or Y history leaves positive weight on all three models, so X and Y keep a positive score while Z scores zero. The guarded policy spends two trials on Z and detects a discrepancy with probability 1 − (2/3)². It assumes the designer has already chosen which measurement to reserve.

For this particular menu, maximizing model information gain makes the same choices as greedy variance. All X and Y conditional entropies equal the binary entropy of 1/4. Both criteria therefore prefer the predictive mean closer to 1/2, with ties resolved in menu order. Z has zero information gain under the candidate family. This equivalence need not hold for other menus.

The [tests](../test_compare.py) also calculate the cycle and uniform error probabilities directly from joint likelihoods, without using posterior updates. These are exact probabilities for the stated assumptions, with no claim about performance on observed data.
