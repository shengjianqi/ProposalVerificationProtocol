# Sustained scientific discovery by AI agents

The research goal is to test how much of a scientific investigation can proceed without continuing human direction. Given a broad question, permitted resources and a stopping rule, can an agent propose competing explanations, identify a discriminating observation, acquire evidence within budget and revise its knowledge? The [current development study](SUSTAINED.md) tracks consecutive tests before anyone takes over a scientific decision. We assess the origin of new questions separately.

The [optical study](RESEARCH.md) follows one investigation across two GPT agents. The [follow-up studies](CONTINUITY.md) examine what a successor retained, challenged or missed when a program generated the handoff. The runnable examples below use synthetic inputs and require no model.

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

## Freeze the evidence available at prediction time

The [continuous input adapter](evidence.py) prepares separate local and augmented views for forecast proposals. It preserves the original numeric unit. This step precedes prediction and runs separately from the binary model search above. The example below uses synthetic records. Run it from the repository root.

```python
from asdn.evidence import prepare

request = dict(as_of="2025-01-04T00:00:00Z", target_start="2025-01-05T00:00:00Z",
               target_end="2025-01-06T00:00:00Z", unit="degC",
               local=["site-A"], external=["site-B"])
sample = dict(series="site-A", start="2025-01-01T00:00:00Z", end="2025-01-02T00:00:00Z",
              available="2025-01-03T00:00:00Z", unit="degC", value=-1.75,
              source_sha256="a"*64)
neighbor = dict(sample, series="site-B", value=2.125, source_sha256="b"*64)
late = dict(sample, available="2025-01-08T00:00:00Z", value=4.0, source_sha256="c"*64)
ledger = [sample, neighbor, late]
local, private_local = prepare(request, ledger, external=False)
augmented, private_augmented = prepare(request, ledger, external=True)
assert local["series"]["s0"] == augmented["series"]["s0"]
assert local["series"]["s0"][0]["value"] == -1.75
assert "s1" not in local["series"]
assert augmented["series"]["s1"][0]["value"] == 2.125
```

Use one variable per request. Supply exact UTC second timestamps for half-open intervals. The cutoff must precede or equal the start of the target. For a given series and observation interval, the latest release available by the cutoff wins. A null value withdraws the earlier reading. Ambiguous simultaneous releases, absent availability times and inconsistent units invalidate the input. Distinct windows may overlap and must be handled in the study design. An observation date alone cannot establish when that version was obtainable.

Only pass the first return value to a model. Its aliases follow request order with local series first. It contains relative times, durations, units and continuous readings. Keep the second return value with the data custodian. It records the request and view hashes, series IDs and selected source hashes. The caller must authenticate release times and source digests, check the units and prevent access to the ledger, receipts and target data. This adapter cannot enforce process isolation or prevent identification from distinctive values. [Tests](../test_evidence.py) cover withdrawals, later revisions and access arms.

## Collect forecasts one runner at a time

[packets.issue](packets.py) prepares one separately randomized ticket per arm. The custodian retains the manifest, source ledger, all assignment labels and the predeclared fallback. Deliver just one packet to each isolated runner. The target is the future value of the quantity for s0. The packet specifies the loss, time allowance and relative observation windows. Use a reviewed quantity name and unit without identifiers or answer hints. Even anonymized values can be recognizable.

The example reuses the synthetic request and ledger above. One process plays all roles here solely to test the interface. The four forecasts below have no empirical significance.

```python
from asdn import packets
from asdn.forecast import ARMS

study = dict(task="trial-01", quantity="daily maximum temperature", budget_s=60,
             minimum_gain="0.25", fallback="0.5",
             methods={arm: "fixture-" + arm for arm in ARMS})
jobs, manifest = packets.issue(request, ledger, study)
issued = packets.fingerprint(manifest)
returns, hashes = {}, {}
for arm, point in zip(ARMS, [None, 1, 3, 2]):
    job = jobs[arm]
    reply = packets.respond(job, point=point, claim="Synthetic prediction",
                            assumptions="The observation windows stay aligned.",
                            challenge="Compare absolute error on the same target.",
                            abstention_reason="Insufficient history" if point is None else None)
    saved = packets.receive(manifest, arm, job, reply,
                            started="2025-01-04T00:00:01Z", received="2025-01-04T00:01:01Z")
    returns[arm] = saved
    hashes[arm] = packets.fingerprint(saved)
audit = packets.reconcile(request, ledger, manifest, returns,
                          issue_hash=issued, return_hashes=hashes)
assert audit["screen"]["abstentions"] == ["agent_local"]
```

Archive the issue fingerprint before dispatch and each return fingerprint at first receipt, independently of the files being checked. Use custodian UTC times. The clock starts at delivery, no earlier than the evidence cutoff. A return must be within the declared seconds and strictly before the target starts. Invalid or late returns fail validation. Retain them separately under the study's missing-response policy. An explicit null forecast requires a reason. The four-arm screen runs only on a complete set of valid returns.

The checks bind content and detect swaps even between identical views. They cannot prove timestamps, authenticate runners, prevent retries or enforce equal compute, network restrictions and process isolation. Independent evaluation needs controls for all of these. Keep the original task, execution logs and first submissions with the custodian. See [tests](../test_packets.py) for changed sources, late revisions and altered predictions.

## Retain the first response and account for missing predictions

[attempts.audit](attempts.py) adds a separate accounting step to the packet example. Freeze this policy before dispatch. Record the first arrival digest immediately and the full trace digest at closure, in an independent archive. Preserve arrival order even within the same UTC second. Close strictly after the full time allowance and before the target starts. Reserve at least one whole second for closure after the deadline.

```python
import json
from asdn.attempts import audit as audit_attempts

logs, first, closed = {}, {}, {}
for arm in ARMS:
    saved = returns[arm]
    arrivals = [dict(received=saved["received"], raw=json.dumps(saved["response"]))]
    if arm == "fixed_local":
        arrivals = []  # synthetic missing response
    first[arm] = packets.fingerprint(arrivals[0]) if arrivals else None
    logs[arm] = dict(issue_sha256=issued, packet_sha256=packets.fingerprint(jobs[arm]),
                     started=saved["started"], closed="2025-01-04T00:01:05Z", arrivals=arrivals)
    closed[arm] = packets.fingerprint(logs[arm])

account = audit_attempts(request, ledger, manifest, logs, issue_hash=issued,
                         first_hashes=first, trace_hashes=closed)
assert account["arms"]["agent_local"]["status"] == "abstained"
assert account["arms"]["fixed_local"]["status"] == "no_response"
assert account["predicted"] == 2 and account["strict_replay"] is None
```

Only the first arrival counts. A later correction cannot replace malformed JSON or a refusal. A late first arrival counts as late even if malformed. An explicit abstention, a malformed or late response and an empty closed log use the predeclared fallback with separate status codes. Report prediction coverage alongside any comparison of effective forecasts. Only valid predictions and explicit abstentions enter strict replay. Missing logs, altered commitments, incompatible bindings or invalid delivery times raise errors. Preserve affected tasks in the study ledger and investigate custody before inference. The hashes cannot prove arrival order or completeness. [Tests](../test_attempts.py) exercise retries, time limits and custody failures.

## Separate system performance from submitted predictions

[scoring.score](scoring.py) replays the attempt logs and binds one later reading to the issue, series, target interval and unit. The following example continues the synthetic attempt audit. Use a separate custodian to verify availability, provenance, the adjudication version and independently archived commitments. The target must stay outside the input ledger.

```python
from asdn.scoring import score

target = dict(issue_sha256=issued, series="site-A", unit="degC", value="1.5",
              start=request["target_start"], end=request["target_end"],
              available="2025-01-07T00:00:00Z", source_sha256="d"*64)
scored = score(request, ledger, manifest, logs, issue_hash=issued,
               first_hashes=first, trace_hashes=closed, outcome=target)
assert scored["submitted_gaps"]["agent_change"] is None
assert scored["submitted_gaps"]["augmented_difference"] == "1"
```

System margins use the predeclared fallback and the three absolute-error comparisons below. A submitted gap is the absolute difference between two actual predictions. It is null if either prediction was absent, even if both fallback values are known. A nonzero gap can be too small to matter or already reproduced by another reference.

For sensitivity analysis, allow each absent forecast to take any real value independently. Its possible absolute errors then span zero to infinity. Each margin is a signed sum of errors plus a constant. Set missing errors to zero at a finite bound. A missing term with negative sign makes the lower bound unbounded, and a positive sign makes the upper bound unbounded. A null endpoint in `completion_bounds` marks that side as unbounded. These are mathematical ranges over hypothetical completions, not confidence intervals. A missing outcome cannot be replaced by a missing forecast. Record missing outcomes separately.

In the [tests](../test_scoring.py) both methods predict 3 locally and 5 with extra information. For an outcome of 5, losing just the fixed augmented reply and substituting 15.375 makes all three system margins positive. No different augmented forecast was submitted. Report coverage and retain the original denominator before interpreting any system advantage.

## Compare fixed forecasts on the same history

[lagged.predict](lagged.py) takes the first output of `prepare` for one local series and optionally one external series. By default each must contain exactly 34 consecutive periods of the same duration as the target. The latest observation ends three periods before the target ends. For a daily target starting 12 hours after the cutoff, the most recent input ends 36 hours before the cutoff. Prepare just the planned windows and keep missing records missing. The caller must verify the two series use the same physical quantity and scale.

The fixed references are persistence and direct ridge regression. For levels L indexed from 0 to 33, fit the three-step change L[i+3] − L[i] at origins i = 1 through 30. Predictors are the last local change at i and, in the augmented fit, the last external change at i. Minimize the sum of squared errors plus 0.1 times the sum over slopes of squared slope times the centered predictor sum of squares. The intercept is free. Drop constant predictors. At origin 33 add the fitted change to L[33]. The 30 overlapping training rows do not constitute independent evaluation cases.

Two additional rules use the local ridge forecast b. Write f for the correlation of external changes with local changes three periods later, r for the opposite direction and d for the last external change. Compare b + max(0, f − r) d / 2 with b + max(0, f) d / 2. Holding the divisor fixed isolates the effect of removing r. Both abstain for undefined correlations. Unavailable windows yield nulls for the affected methods. Retain abstentions and apply the declared fallback when scoring. Fix the method and decimal rounding before submitting to the four-arm screen.

A negative reverse correlation alone can activate the first rule. This synthetic example has exactly zero forward correlation.

```python
from itertools import accumulate
from asdn.lagged import predict

def history(changes):
    return [dict(duration_s=2, end_age_s=69-2*i, value=x)
            for i, x in enumerate(accumulate([0] + changes))]

dl = [0]*33
dl[3:5] = dl[28:30] = [1, -1]
dx = [0]*3 + [-x for x in dl[:-3]]
view = dict(unit="degC", target_duration_s=2, target_offset_s=1,
            series={"s0": history(dl), "s1": history(dx)})
out = predict(view)
assert (out["forward"], out["reverse"]) == (0, -1)
assert out["forward_only"] == out["local_ridge"]
assert out["directional"] - out["local_ridge"] == 0.5
```

This counterexample limits the interpretation of the rule. An adjustment cannot establish a positive forward association or identify transport. These are fixed software controls. Their skill relative to domain methods and agents requires independent testing. See [the tests](../test_lagged.py) for the release boundary, collinearity and missing observations.

### When the two series arrive at different times

For a **new** study, fix a permitted range of integer horizons before inspecting the archive. A custodian may call `lagged.common_window` with the full as-of ledger. The horizon h counts periods between the last input end and the target end. After applying the release and withdrawal rules in `prepare`, select the smallest permitted h with both series present. Reject misaligned intervals. Require consecutive input ends at distances h through 2h + 30 inclusive for both series. A gap at that point stops the attempt even if an older complete window exists. Log both failures (`no_common_end` or `incomplete_history`) and successes.

For example, if the newest common observation ends eight periods before the target ends, use 39 levels. At each of 30 origins i = 1 through 30, fit L[i+8] − L[i]. Forecast from origin 38. In general use h in both the direct regression and the two lag correlations and forecast from origin 30 + h. The final change at the forecast origin still spans one period.

```python
from asdn import evidence, lagged

def fixed_controls(request, ledger):
    rows, audit = lagged.common_window(request, ledger, min_horizon=3, max_horizon=8)
    if rows is None:
        return None, audit
    controls = []
    for external in (False, True):
        view, _ = evidence.prepare(request, rows, external=external)
        controls.append(lagged.predict(view, horizon=audit["horizon"]))
    return controls, audit
```

Keep the full ledger and audit private. Commit the horizon bounds, input snapshot and selection before issuing packets. Use the selected rows for every arm and replay. Local runners receive only their restricted view. This tests additional readings given a shared observation window. External availability can affect the chosen origin, so the comparison says nothing about the best forecast possible with all recent local data. Report coverage and losses by horizon. The code cannot certify when a record first became public.

### What did matching the two histories cost?

Also register a local reference using its own latest permitted origin. Run it on the original ledger even if the shared window fails. It ignores external releases. An absent local origin yields `no_local_end`, and a gap after selecting the origin yields `incomplete_history`. Apply the same prespecified abstention policy to every comparison.

```python
def recent_local(request, ledger):
    rows, audit = lagged.local_window(request, ledger, min_horizon=3, max_horizon=8)
    if rows is None:
        return None, audit
    view, _ = evidence.prepare(request, rows, external=False)
    return lagged.predict(view, horizon=audit["horizon"]), audit
```

On the same targets let L be the loss of the local rule on the shared window, A the augmented loss and F the latest local loss. The gain over the latest local policy is F − A = (L − A) − (L − F). For losses 5, 3 and 1 respectively, adding readings improves the matched forecast by 2 but loses 2 to the latest local forecast. Changing the origin changes the training window too. The difference L − F measures the whole policy change. Record all three losses on the same denominator before aggregation.

### Can a reported reading favor a proposal over every reference?

Use [grid_advantage](forecast.py) for a single scalar target when the instrument or archive reports values on a known arithmetic grid. Fix the unit, spacing, origin, proposed point, reference set and minimum gain before seeing the reading. Provide integers or decimal strings. Keep the original forecasts at their submitted precision. A missing forecast requires separate handling.

```python
from asdn.forecast import grid_advantage

result = grid_advantage("0.5", {"left": 0, "right": 1}, spacing=1)
assert result["continuous_upper"] == "1/2"
assert result["grid_upper"] == "-1/2"
assert not result["strictly_possible"]
```

The proposal could beat either reference individually. It cannot beat both on the same integer reading. For a proposal p and references b, the simultaneous absolute-error gain at y is the minimum over b of |y − b| − |y − p|. Each term is nondecreasing up to p and nonincreasing after p, so the minimum has the same property. Its unrestricted maximum occurs at p. On the grid origin + k × spacing for integer k, testing the grid neighbors immediately below and above p suffices. An on-grid p needs only one test.

The result gives exact rational bounds, one hypothetical maximizing reading (lower neighbor on a tie), and the limiting references there. Strict feasibility requires a gain above the specified minimum. Further physical constraints may lower the bound. The example reading is neither a forecast nor an observation. This check gives no probability of success. Do not infer measurement noise or scientific relevance from the reporting interval, or discretize a continuous outcome to apply this test.

## Can one outcome support all three comparisons?

Before observing one continuous target, the custodian can use [forecast.screen](forecast.py) to check four locked point predictions. Use the same ledger and request as in the example above. In this synthetic software test the four predictions are supplied by hand. The arm names describe the intended experiment.

```python
from asdn.forecast import ARMS, screen

submissions = {}
for arm, value in zip(ARMS, [0, 1, 3, 2]):
    receipt = private_augmented if arm.endswith("_augmented") else private_local
    submissions[arm] = dict(view_sha256=receipt["view_sha256"], unit="degC", point=value,
                            claim=f"The point forecast is {value} degC.",
                            assumptions="The target interval and scale are fixed.",
                            challenge="Compare absolute error on the same target.")
check = screen(request, ledger, submissions, minimum_gain=0, fallback="0.5")
assert check["max_joint_margin"] == "0"
assert not check["possible_for_one_target"]
```

Let A and B be absolute errors for the agent using local and augmented evidence. Let C and D be the corresponding errors for the fixed method. All four use the same unknown value. The margins are

* A − B − δ, the agent's improvement beyond the minimum gain
* D − B, its advantage with both methods using augmented evidence
* (A − B) − (C − D), its additional improvement relative to the fixed method.

The screen maximizes the smallest margin over every real target. Each difference is constant outside the forecast range and linear between adjacent forecasts. Checking the forecasts and pairwise line intersections in each interval suffices. In this example each separate maximum is positive. Beating the augmented reference requires a target below 1.5, while improving more than the fixed method requires one above 1.5. The three strict conditions cannot hold together.

Use integers or decimal strings for points, the nonnegative minimum gain and the predeclared local fallback. A null point records an abstention and uses the fallback. A positive joint margin establishes only mathematical possibility. The screen estimates neither statistical power nor observed improvement. Its result applies to a single target. Keep all attempts in a study and assess aggregate margins separately. View hashes check consistency with the provided inputs. Independent process isolation, matched budgets, commitment times and genuine agent provenance require separate controls. [Tests](../test_forecast.py) compare the exact calculation with an independent grid for 512 integer cases.

## Can a single fixed blend reproduce the proposal?

A proposed forecast may be a rescaling of an existing adjustment. For example, set the base b to the local ridge forecast and the alternative a to b plus the last external change. The directional rule above always lies between these two points. Each prediction can therefore be reproduced by some blend b + α(a − b), with 0 ≤ α ≤ 1. To test whether the rule does anything beyond constant shrinkage, require the **same** α on every target.

[blend.screen](blend.py) uses a frozen group of forecasts before outcomes arrive. The two synthetic tasks below have identical endpoints. The proposal uses opposite endpoints. A separate coefficient can match each prediction, but no shared coefficient can match both.

```python
from asdn.blend import screen as blend_screen

rows = [dict(id=str(i), unit="degC", weight=1, base=0, alternative=1, proposal=i)
        for i in (0, 1)]
result = blend_screen(rows, minimum_gain="0.5")
assert result["per_target_max_gain"] == "0"
assert result["shared_max_gain"] == "1/2"
assert result["closest_shared_coefficients"] == ["0", "1"]
assert not result["can_exceed_minimum"]
```

For any outcome y, proposal p and reference q, the absolute error improvement |y − q| − |y − p| is at most |p − q|. Setting each outcome equal to its proposal attains equality **simultaneously for every reference**. Thus the greatest possible weighted mean improvement over the best shared blend in hindsight equals the minimum weighted mean distance from the proposal to that family. This is exact for unconstrained real targets. Physical restrictions can lower the bound.

For nonzero d = a − b the distance is |d| times the distance from α to (p − b)/d. The minimizing interval is the weighted median interval of these ratios, with weights multiplied by |d|, clipped to [0, 1]. Zero steps add constant loss. If all steps vanish every coefficient minimizes. Allowing separate coefficients gives the mean distance to the individual endpoint intervals. [Tests](../test_blend.py) enumerate 729 pairs of integer forecast triples, checking both bounds by varying outcomes and coefficients.

Supply positive weights, effective forecasts after declared fallbacks, and a nonnegative minimum as integers or decimal strings. Use one unit and a unique ID per distinct target. Retain abstentions and unavailable cases in a separate study ledger. Freeze the cohort, weights, rounding, endpoint rules and information access in advance. The returned interval describes coefficients closest to the submitted predictions. It is neither an uncertainty interval nor a trained comparator. The bound concerns an entire reference family and one absolute-loss contrast. It does not establish skill, replace the four-arm comparison or justify selecting cases after outcomes arrive.

### Which tasks rule out a shared blend?

[blend.compatible](blend.py) asks whether one coefficient in [0, 1] can reproduce **every** submitted point within a predeclared absolute tolerance. It uses the same input rows as the preceding example. Positive weights matter to the mean loss calculation above. Every row must pass this separate check regardless of its weight.

```python
from asdn.blend import compatible

rows = [dict(id=str(i), unit="u", weight=1, base=0, alternative=1, proposal=i)
        for i in (0, 1)]
assert compatible(rows, tolerance="0.5")["coefficients"] == ["1/2", "1/2"]
assert compatible(rows, tolerance="0.49")["conflict"] == ["1", "0"]
```

For base b, alternative a and prediction p, solve |b + t(a − b) − p| ≤ tolerance for t. Each task gives a closed interval, the full range or the empty set. Intersect all intervals with [0, 1]. A single impossible task supplies a witness. Otherwise an empty intersection has a two-task witness given by the largest lower bound and the smallest upper bound. Ties follow input order. A nonempty result gives the exact endpoints as rational strings.

For a new task, map both endpoints through its blend and sort the two values. After expanding each side by the tolerance, any submission outside that interval rules out all previously compatible coefficients. Freeze the same two reference rules, the tolerance and the proposed procedure across tasks. A conflict concerns numerical reproducibility by that particular family. It establishes neither a new mechanism nor better accuracy. Keep the full task denominator when recording conflicts.

## Test a shared coefficient with two observations

[contrast.plan](contrast.py) addresses a different question from the loss bound. Assume two future observations are jointly Gaussian with known conditional standard deviations and correlation. The null mean is b + λs, where b is the base vector, s is the alternative minus the base and λ is any shared real number. This includes every convex blend. The proposed mean p lies between the endpoints on each coordinate. Fix the two targets, predictions, noise and test size before observing either target.

Take c = (−s₂, s₁) and reverse its sign if necessary so that c·(p−b) is nonnegative. Because c·s = 0, the statistic c·(Y−b) divided by the standard deviation of c·Y is standard normal under every null coefficient. Under the proposal its mean is the reported separation and its variance is one. Reject above the one-sided normal quantile for the specified size. If the signal vanishes, a shared coefficient can reproduce the proposal. The program abstains and records zero rejection probability under both models.

In this synthetic example the proposal drops a correction on one target and keeps it on another. Two dropped corrections would both be consistent with λ = 0. An observation where the proposal agrees with the alternative can therefore be essential.

```python
from asdn.contrast import plan, evaluate

pair = [dict(id=k, unit="u", base=0, alternative=3, proposal=p, sigma=1)
        for k, p in [("a", 0), ("b", 3)]]
locked = plan(pair, correlation="0.5", size="0.05")
assert locked["separation"] == 3
observations = {"a": dict(unit="u", value=0), "b": dict(unit="u", value=3)}
assert evaluate(pair, locked, observations)["decision"] == "reject"
```

Use integer or decimal string inputs. Save the original rows and plan independently and replay with the same Python version. Replay checks consistency only. Searching over outcomes, repeated looks or errors in the conditional covariance can invalidate calibration. Missing outcomes require a prespecified handling rule. Rejection challenges the shared model under these assumptions. It cannot by itself verify the proposed mean, a mechanism or an agent advantage. [Tests](../test_contrast.py) cover signed corrections, correlated noise, abstention and replay.

## Check whether a common offset explains the apparent difference

[affine.plan](affine.py) allows the base to have an unknown shared offset as well as an unknown coefficient on the step s. For two different steps these two free parameters can fit any pair of means. Even precise measurements cannot separate the proposal from this enlarged family on that pair. If the steps coincide, only one parameter combination is identifiable and a difference between the proposed changes can still be tested.

Suppose the null mean is b + γ1 + λs and the proposed mean is p plus a possible common offset. Assume a known common conditional standard deviation σ and a known correlation ρ between every two errors, with jointly Gaussian errors and −1/(n−1) < ρ < 1. Subtract the mean from both s and p−b. Remove the projection of the latter onto the centered step unless the step is constant. The resulting vector c is orthogonal to the constant and to s. Its dot product with Y−b has null mean zero, proposed mean ‖c‖² and variance σ²(1−ρ)‖c‖². The plan abstains when c vanishes. Otherwise it applies a one-sided normal test in the predeclared direction.

```python
from asdn import affine

rows = [dict(id=str(i), unit="u", base=0, alternative=s, proposal=h)
        for i, (s, h) in enumerate([(-3, 0), (3, 3), (0, 0)])]
settings = dict(sigma=1, correlation="0.5", size="0.05")
assert affine.plan(rows[:2], **settings)["status"] == "indistinguishable"
locked = affine.plan(rows, **settings)
assert locked["coefficients"] == ["1/2", "1/2", "-1"]
readings = {r["id"]: dict(unit="u", value=r["proposal"]) for r in rows}
assert affine.evaluate(rows, locked, readings)["decision"] == "reject"
```

Here the last target has identical forecasts under both endpoint rules. Its measurement constrains the offset. Fix the entire design before observing any responses. Adding a target changes the budget. Nearly identical steps may allow a very large fitted slope because the null parameters are unrestricted. State any scientific constraints separately. The same numeric input and replay conventions apply as in the paired test. [Tests](../test_affine.py) include equal steps, exact rank checks and invariance to offsets and slopes.

## Research plan

| Milestone | Required evidence |
| --- | --- |
| Complete a research cycle | Record who proposed each question, the competing predictions, the observation chosen, its cost, the independent check and the resulting revision. Preserve negative results, unresolved conflicts and requests for help. |
| Sustain inquiry | Count consecutive scientifically defensible tests assessed by a successor before outside intervention. Include replication, error checks and measurement refinement. Record justified stops separately. |
| Identify a new question prompted by evidence | Trace a different physical proposition to a specific finding, commit predictions and run a fresh test. Compare plans before and after disclosure and runs with and without that finding. |
| Transfer an investigation | Give a fresh agent the saved state, data permissions, available tools and remaining budget. Test whether it can reconstruct an unresolved question and choose a defensible next action without a summary from the coordinator. |
| Measure quality and labor | Compare human-led, fixed automated and agent-led workflows on matched tasks. Define quality floors and noninferiority margins in advance. Measure setup, supervision, repairs, review, compute and elapsed time, including failed runs. |
| Attribute corrections | Compare a single agent, interacting agents and a centralized method with equivalent information and resources. Count both corrected and newly introduced errors. |
| Test strategy transfer | Compare a reset system, a fixed policy with memory and an updated policy under matched conditions. Freeze the policy before testing it on new projects and a held-out field. |

The [optical development run](RESEARCH.md) documents a mediated handoff on one historical dataset. Sustained autonomy, scientific novelty, labor savings and cross-field transfer remain unvalidated. A workflow could offer value at comparable scientific quality through lower human effort. That claim requires measured human baselines. The [working paper](https://github.com/shengjianqi/ProposalVerificationProtocol/blob/76097ab5b25fa441cbb270d93187da46a79e0321/paper/main.pdf) describes the earlier theory.
