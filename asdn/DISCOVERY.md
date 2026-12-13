# Which observation would change the decision?

The research goal is to test three capabilities across scientific fields. An agent should propose competing predictions, assess which differences can be resolved and select the next observation under a budget. After each observation the agent updates its predictions. A single field supplies a test of this approach. The research question stays the same when a particular proposal fails.

## Run the example

From the repository root, use Python 3.9 or newer. Pick fresh output paths. The commands refuse to replace an existing file.

```sh
python -m asdn.candidates asdn/examples/discovery/task.json rule.json --compare asdn/examples/discovery/candidate.json
python -m asdn.discovery asdn/examples/discovery/task.json asdn/examples/discovery/candidate.json start.json
python -m asdn.discovery asdn/examples/discovery/task.json asdn/examples/discovery/candidate.json first.json --observe start.json cross1 0
python -m asdn.discovery asdn/examples/discovery/task.json asdn/examples/discovery/candidate.json last.json --observe first.json cross2 1
python -m unittest -v test_discovery
```

The [task](examples/discovery/task.json) has four synthetic pilot records. All cold readings used instrument A and all warm readings used B. The references assume a shared rate or a rate specific to the condition. The [submitted model](examples/discovery/candidate.json) assigns a rate to each instrument. Its challenge describes what could weaken the explanation. Both supplied bits are illustrative. No instrument or external AI service runs here.

| Observation | Shared | Condition | Instrument |
| --- | ---: | ---: | ---: |
| Repeat warm on B | 1/2 | 3/4 | 3/4 |
| Observe cold on B | 1/2 | 1/4 | 3/4 |
| Observe warm on A | 1/2 | 3/4 | 1/4 |

Entries are forecasts of outcome one before either query. The first cross measurement has the same expected value as the second, so the planner selects the earlier ID. With the two supplied outcomes the final model weights are 18/193, 315/386 and 35/386. The fixed and adaptive designs tie at approximately 0.30145 expected bits. For the condition and instrument pair alone, even an optimal decision rule with equal prior odds has average error 37/160 under this two-unit budget. This error averages over possible readings.

## Three checks

1. **Proposal.** The public task specifies the feature order, references, pilot labels, budget and available records. Each menu row contains only a unique ID, feature values and a positive integer cost. A separate submission names an author and provides each model's ID, claim, grouping and challenge. The program interprets the grouping. A reviewer must check that the prose and grouping agree. With equal initial model weights and independent uniform rate priors, a group with s successes in n binary trials predicts (s+1)/(n+2). Trials are conditionally independent given the rates. Pilot observations also update model weights. Selecting a model after seeing the pilot can bias the resulting weights, so use fresh evidence to score scientific claims.
2. **Discrimination.** For each model pair the program searches every affordable query tree for the largest total variation distance between transcript distributions. At a node with path probabilities p and q, stopping contributes |p−q|/2. Continuing contributes the sum over the two child nodes. With equal priors the smallest error is (1−TV)/2. A zero distance means no permitted sequence separates the pair. The cheapest disagreement identifies one hypothetical history and query where predictions differ. It need not be the most informative experiment. Pairwise optimal trees can differ.
3. **Design and update.** Minimize the expected terminal entropy of model identity under the remaining budget. Compare with the best fixed subset under that same prior. Compare these planning scores with actual predictive performance separately. The planner consumes each record at most once. It recomputes the saved plan before accepting a bit and rejects changes or an unplanned query. These hashes help detect accidental changes. A separate data custodian is needed for blind evaluation.

The fixed proposal rule enumerates unused single features and pairs, ranks each by its smallest attainable pairwise TV across references and abstains if none has a positive score. Ties favor fewer features and then input order. All attempts remain in rule.json. The optional comparison runs after the rule selects. In this example the instrument grouping scores 39/112 and the joint grouping scores 1/4. The submitted prediction differs from both original references, but the fixed rule also selects the instrument. Look for `rule_status` equal to `equivalent` and `vs_rule_tv` equal to `"0"`. Positive TV shows a possible difference. Only independent scoring can establish better prediction.

The exact search targets small tasks. Generation accepts up to eight features. Planning rejects inputs above a conservative 50,000 weighted state estimate. Probabilities and TV use fractions. Entropy uses floating point and treats changes within 1e-12 bits as ties. Replay with the same code and Python environment. Inputs must exclude hidden labels and identifying hints. This module does not issue PVP verification events.

## Research plan

| Milestone | Required evidence |
| --- | --- |
| Generate proposals | Freeze early inputs and strong references. Record real agent submissions, including failures and abstentions. Identify at least one testable difference for each distinct proposal. |
| Evaluate discrimination | Compare predicted resolution with independently adjudicated outcomes. Include difficult and indistinguishable tasks. Check sensitivity to measurement bias, dependence and model misspecification. |
| Evaluate design | Compare fixed, classical adaptive and agent choices at matched information access, costs and error rates. Separate benefits of outside evidence from benefits of the decision method. |
| Test transfer | Freeze the procedure before revealing an entire held-out field. Count independent studies, group shared instruments and report missing outcomes and failures. |

Current evidence is a software check on synthetic records. Open-ended theory generation, scientific novelty, an agent advantage and cross-field transfer remain unvalidated. Retrospective access to an archive cannot establish savings in laboratory time. The [working paper](../paper/main.pdf) is available separately.
