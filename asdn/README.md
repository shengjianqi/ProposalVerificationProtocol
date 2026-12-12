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
