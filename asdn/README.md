# Autonomous Scientific Discovery Network

The [discovery loop](DISCOVERY.md) accepts competing models, checks their observable differences and plans a sequence under a budget. Its synthetic example compares a submitted proposal with a fixed generation rule. The original two-reading demonstration below uses a simpler selection score.

This optional experiment asks whether predictive differences can select the next measurement without first registering a written claim. It runs independently of the PVP log format. Each run uses a fixed set of models and synthetic outcomes. It uses no network service, external model or instrument.

From the repository root run `python -m asdn.demo`. The JSON lists the prior weights, forecasts for outcome one, selection score, observed bit and posterior weights in each round.

| Measurement | Model A | Model B | Model C | Cost |
| --- | ---: | ---: | ---: | ---: |
| X | 1/4 | 1/4 | 3/4 | 1 |
| Y | 1/4 | 3/4 | 1/4 | 1 |

Each entry is the probability of a one. The selector maximizes the weighted variance of these probabilities divided by measurement cost. Ties go to the first listed measurement. The score describes disagreement about the next bit. It does not measure expected entropy reduction or guarantee an optimal sequence.

1. The initial weights are equal. X and Y tie at 1/18, so X is selected. The program freezes the forecasts in memory before updating on the synthetic outcome zero. Bayes' rule gives weights (3, 3, 1)/7.
2. Y now scores 3/49, exceeding X at 3/98. After observing a synthetic one on Y, the weights are (3, 9, 1)/13. The demonstration ends after these two observations.

The update assumes conditionally independent observations given the model and selected experiments. If no available experiment separates positive-weight models, the selector returns no plan. Agreement can reflect a shared modeling error. An observation assigned zero probability by every active model makes the update undefined and raises an error. The demonstration neither authenticates timestamps nor generates a new theory. Its JSON is a calculated trace, separate from the two PVP event types.

## Reproduce the complete example

Run these two commands from the repository root or the directory containing a standalone copy of `asdn/`. Choose a new directory name.

```sh
python -m asdn.workflow create experiment
python -m asdn.workflow check experiment
```

The example saves each selected plan before supplying the next synthetic reading. The first three measurements X, Y, Z lead to a conflict. A replacement family receives two additional measurements Z, Y. The final weights in model order are (9, 3, 81, 27, 3, 1)/124. The example uses a preset outcome sequence for each experiment. Its cost is five units.

For an optional PVP evidence trail, run the following pair in the full checkout.

```sh
python -m asdn.workflow create recorded --pvp
python -m asdn.workflow check recorded --pvp
python pvp.py recorded/checked.json --extends recorded/prior.json
python -m asdn.bridge check recorded/run2.json recorded/run3.json recorded/checked.json control
```

Both versions produce the same seven snapshots, `run0.json` through `run3.json` and `rev0.json` through `rev2.json`. With `--pvp` the example also saves a proposal in `prior.json` before supplying the third reading and a challenge in `checked.json` afterward. The challenge remains an external report. No written claim is needed to choose an experiment.

Creation refuses an existing directory. After an interrupted write, use a new path. Checking regenerates the example in memory, compares parsed JSON digests and rejects extra or missing files. Use the same flags for both commands. The printed SHA-256 values cover the parsed contents of each file, independent of formatting. This verifies the packaged example against the local code and table. It cannot authenticate timestamps or observations. For other input data use the individual commands below.

## Verify the example at a reviewed commit

Use a clean, reviewed PVP checkout and Git. The check executes code from the current commit. Obtain the full commit ID independently, confirm it equals `git rev-parse HEAD` and replace `COMMIT` below with that ID. Keep the generated example and receipt outside the checkout, in separate locations. Start with unused paths.

```sh
python -m asdn.workflow create ../recorded --pvp
python -m asdn.receipt create ../workflow.json --revision COMMIT --folder ../recorded
python -m asdn.receipt verify ../workflow.json --revision COMMIT --folder ../recorded
```

Both receipt commands require the supplied ID to match the clean local HEAD. Each regenerates and checks the nine files in a disposable local clone. With `--folder` it also checks the specified files against that reconstruction. Omit this option to reproduce the packaged example without receiving a copy of the nine files. The verifier never uses a path, revision or command from the receipt.

The `asdn.receipt.v1` JSON contains the commit ID, Git tree ID and complete workflow summary with parsed file digests. Verification recomputes the whole object. A matching receipt establishes that the reviewed revision reproduces the stated synthetic example. It cannot establish who ran it, approval to publish, the timing of observations or their independence. For one committed PVP event log use the separate [snapshot command](../PROTOCOL.md#snapshot-receipts).

## Record and replay a synthetic session

Run from the repository root with fresh output paths. Each command prints the current status, remaining budget and next frozen plan. Keep each plan before supplying its observation.

```sh
python -m asdn.session start asdn/examples/menu.json run0.json
python -m asdn.session observe run0.json run1.json --id s1 --experiment X --bit 0
python -m asdn.session observe run1.json run2.json --id s2 --experiment Y --bit 1
python -m asdn.session observe run2.json run3.json --id s3 --experiment Z --bit 1
python -m asdn.session replay run3.json --extends run2.json
```

The [table](examples/menu.json) adds a scheduled control Z after two adaptive choices. All models assign probability zero to a one on Z. The last observation therefore costs one unit, has Brier loss one for every model and ends in `model_conflict` with no posterior. To test the alternative, repeat the last observation command with a new output path and `--bit 0`. That branch ends in `budget_exhausted` and retains weights (3, 9, 1)/13.

For a custom `asdn.table.v1` file, keep the same fields and use UTF-8 JSON. Model order determines every vector. Identifiers use 1 to 64 ASCII letters, digits, underscores, periods or hyphens. Use quoted nonnegative fractions such as `"3/4"` or integers such as `"0"`, with up to 12 digits per component. Initial weights must sum to one. Costs are positive JSON integers and the budget is a nonnegative JSON integer.

Each `schedule` entry fixes a measurement by name or uses `null` for greedy choice among affordable measurements. After the list ends, selection stays greedy. With no affordable action the session stops. If only an alternative action is affordable at a scheduled step, the session stops with `schedule_unaffordable`. A greedy step with only zero scores stops immediately with `no_disagreement`, even if a later control was planned.

Each `asdn.run.v1` file includes the table, completed rounds and pending plan. The per-model Brier loss is (forecast probability of one − observed bit)². Replay recomputes every derived field. It rejects repeated observation IDs, mismatched actions and outcomes after a stop. Output files are created exclusively. Keep a trusted earlier run separately and use `--extends` to compare its table and completed rounds. The same inputs determine its pending plan. Replay alone cannot detect a consistently regenerated history, verify the time of a forecast, authenticate an observation or identify reused data given a fresh ID. Use small tables and short runs because exact fractions grow with the history.

## How much do repeated readings tell us?

A fresh ID can label a copy. The optional sensitivity check below asks how the same synthetic history would score under three assumptions about dependence. Use fresh output paths.

```sh
python -m asdn.session start asdn/examples/repeats.json x0.json
python -m asdn.session observe x0.json x1.json --id r1 --experiment X --bit 1
python -m asdn.session observe x1.json x2.json --id r2 --experiment X --bit 1
python -m asdn.session observe x2.json x3.json --id r3 --experiment X --bit 1
python -m asdn.dependence x3.json
```

For each experiment, draw its first response from the model. At each repeat independently choose to copy the last observed bit for that experiment with probability c. Otherwise draw a fresh response. Even if another experiment intervened, the next probability of one is c times the last bit plus (1 − c) times the original forecast.

| Copy probability | Probability of the observed path | Posterior weight of high | Next greedy choice |
| ---: | ---: | ---: | --- |
| 0 | 7/32 | 27/28 | X |
| 1/2 | 43/128 | 147/172 | Y |
| 1 | 1/2 | 3/4 | Y |

With equal initial weights, the first one on X gives odds of 3 to 1 for high. If c is 1/2, the next two ones each multiply the odds by only 7/5. The forecast difference for another X shrinks from 1/2 to 1/4. Y has yet to be tried and its difference remains 1/3, so it takes priority at equal cost.

The checker first replays the source and includes its digest in the report. It holds the recorded actions fixed, recomputes the likelihood of the bits and the model weights, then applies the original schedule and remaining budget to conditional forecasts. If the path becomes impossible, the report gives the first conflicting observation ID and no posterior or next choice for that assumption. The next choice is hypothetical. The source session and its pending plan stay unchanged.

These settings describe three possible data sources. The check cannot identify a copied reading, establish independence or correct arbitrary correlations. The likelihood is conditional on using the recorded decision rule, even when another rule would have chosen different actions. Compare the [independent enumeration](../test_dependence.py) of all sixteen outcomes of X, Y, X, X.

## Map one transition to PVP

This optional adapter runs from the PVP checkout. The session commands above still work with the ASDN package alone. Use the frozen `run2.json` and its immediate successor `run3.json` from the example. For a prospective check, perform the first block before taking the third observation and retain the two inputs to the check independently.

```sh
python record.py init empty.json
python -m asdn.bridge propose run2.json control proposal.json
python record.py append empty.json prior.json proposal.json
python pvp.py prior.json --extends empty.json
python record.py inspect prior.json control
```

The proposal asserts that every possible synthetic response to the specified experiment has positive probability under the frozen mixture. After recording the third observation, run the following commands.

```sh
python -m asdn.bridge report run2.json run3.json prior.json control report.json
python record.py append prior.json checked.json report.json
python pvp.py checked.json --extends prior.json
python record.py inspect checked.json control
python -m asdn.bridge check run2.json run3.json checked.json control
```

In this example the observed one on Z has probability zero. The result is a `challenge` to the mixture's support claim. A positive probability, including one, yields `inconclusive`. A single compatible response cannot establish that the mixture covers all possible responses. Models with zero prior weight at this step do not contribute to the mixture.

The predicate suffix binds the complete pre-observation run. The report ID and source bind the complete successor. Each digest is the lowercase SHA-256 of the parsed run serialized with the [snapshot trace encoding](../PROTOCOL.md#snapshot-receipts). Keep both runs alongside the log. The adapter replays both sessions, checks exactly one new round, recomputes the probability from the frozen plan and compares the complete proposal and active report. It reports the overall claim state separately, so other evidence can still produce a dispute. A withdrawn or altered report fails this check.

The PVP reader treats this as an external `report` with `reported_only` set to true. Success confirms that the supplied records agree. It cannot establish provenance, timing, experimental independence or scientific validity. Anyone who controls all three files can regenerate a consistent history. This example uses synthetic data only.

## Test replacement models on fresh observations

Use the conflicting `run3.json` from the session example. Its last round has no posterior. Keep it intact and allocate two additional cost units explicitly.

```sh
python -m asdn.revise start run3.json rev0.json --budget 2
python -m asdn.revise observe run3.json rev0.json rev1.json --id s4 --experiment Z --bit 0
python -m asdn.revise observe run3.json rev1.json rev2.json --id s5 --experiment Y --bit 1
python -m asdn.revise replay run3.json rev2.json --extends rev0.json
```

The rule `split.quarters.v1` takes the weights **immediately before** the conflict. For each positive-weight parent at zero-based index i, it creates two candidates named `m<i>.low` and `m<i>.high`. They predict a one on the conflicting experiment with probabilities 1/4 and 3/4 respectively. They split the parent's weight equally and retain its predictions on the other experiments. The replacement table must fit the same fraction limits as the original. The first action repeats the conflicting experiment. Subsequent actions use greedy selection among affordable measurements.

The original one on Z motivates a revision and contributes no score to the new candidates. In `rev0.json` the six candidates have weights (3, 3, 9, 9, 1, 1)/26 and no observations. After the fresh zero on Z, the high group has total weight 1/4 and Y is selected. The final Y reading exhausts the new budget. The three original units and two new units together cost five.

Each `asdn.revision.v1` file contains the parent digest, rule and a child run. Replay requires the original parent file, regenerates the replacement table and checks the complete child run. Reusing any parent observation ID fails. Retain the initial revision separately and supply it to `--extends` to bind the budget and any completed prefix. These checks cover one parent and one child. They cannot detect a duplicated measurement under a new ID or establish independence.

The fixed pair of probabilities is a design choice. A conflict could arise from a recording error, an unsuitable experiment or a problem with several model assumptions. This narrow rule cannot distinguish those causes. If the observed frequency lies outside the two proposed rates, both replacements can still be wrong.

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

## Can detection improve at the same error?

Run these commands to find the highest possible detection probability at each baseline's classification error in the same synthetic worlds.

```sh
python -m asdn.frontier --budget 2 --trees
python -m asdn.frontier --budget 6
```

With two trials the minimum error is 3/8. Greedy attains it with zero detection. The first tree in the output achieves the same error and detection 5/36.

```json
["X", ["Y", "A", "B"], ["Z", "C", "hit"]]
```

Each array gives a measurement followed by its zero and one branches. Letters A through C are final model choices. A hit ends the run. After X returns zero, use Y. After X returns one, C has posterior weight 3/5 and remains a most likely model after either outcome of any remaining measurement. Spending that trial on Z preserves the minimum error. The chance of a hit is (5/12)(1/3).

| Six-trial baseline | Error cap | Baseline detection | Maximum detection |
| --- | ---: | ---: | ---: |
| cycle | 11/32 | 5/9 | 5405/6804 |
| uniform | 93391/279936 | 269297/531441 | 19970285/25509168 |
| greedy | 419/2048 | 0 | 33185/82944 |
| guarded | 35/128 | 5/9 | 2635/3888 |

The program builds the upper boundary of attainable (error, detection) pairs for budgets 0 through 8. It considers every first action. For X and Y it combines the two continuation trees with their predictive probabilities. For Z a hit contributes only to detection and a zero continues the tree. These operations are affine in each continuation's scores, so mixtures of child trees produce mixtures of their combined scores. Discarding dominated points and retaining only the upper convex boundary therefore suffices at every step.

Each vertex has a deterministic tree, available with `--trees`. Between adjacent vertices choose one tree at random before the first measurement. For an error cap a between x and u, use the tree at u with probability (a − x)/(u − x). The reported `detection_gap` subtracts baseline detection from the maximum at the baseline error cap. This calculation assumes known independent response laws and a fixed menu. It does not fit those laws or select a preferred error cap.

## Follow a decision tree one reading at a time

Choose a zero-based vertex from the preceding benchmark before collecting any observations. Vertex 0 minimizes error and then maximizes detection at that error. The following synthetic run takes the right branch after X.

```sh
python -m asdn.session start-frontier tree0.json --budget 2 --vertex 0
python -m asdn.session observe tree0.json tree1.json --id x1 --experiment X --bit 1
python -m asdn.session observe tree1.json tree2.json --id z1 --experiment Z --bit 1
python -m asdn.session replay tree2.json --extends tree1.json
```

The first file freezes the complete tree, including the alternative branch that would select Y after a zero on X. Inspect the pending plan before supplying each bit. The final command reports `model_conflict` and decision `hit`. A zero on Z instead gives `budget_exhausted` and decision `C`. Use a fresh output file for each branch. The [PVP mapping](#map-one-transition-to-pvp) accepts the last two snapshots. The conflict can also start a [new comparison](#test-replacement-models-on-fresh-observations).

This mode embeds an `asdn.frontier.v1` table in the usual `asdn.run.v1` session. Replay regenerates the specified vertex and checks the menu, weights, tree, error, detection and shifted probability before following any branch. The plan rule is `frontier`. The output probabilities describe repeated synthetic runs under the benchmark laws. The terminal decision describes this path alone. Keep a trusted initial snapshot and the checkout revision. Regeneration cannot prove when the vertex was selected. Older readers that only support `asdn.table.v1` reject the new table. Existing schedules and their replay behavior are unchanged.
