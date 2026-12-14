# Continuing an investigation across agents

**14 December 2026 · Development report**

A research program can make progress by testing a weak assumption, replicating a result or choosing a more informative observation. We now record how long agents can make and check these decisions before someone else has to choose the science for them. A [separate test](SUCCESSION.md) asks whether seeing evidence prompted a new physical question.

## A question that survived the end of a run

An investigator chose ocean waves from a coordinator-supplied archive menu. Six paired tests used [NOAA/NWS National Data Buoy Center spectral densities](https://www.ndbc.noaa.gov/data/historical/swden/) from January 2023. The forecasts anchored a power law at 0.20 Hz and compared exponents 4 and 5 at 0.25 and 0.30 Hz. Each test received a successor assessment. The dates and exponents followed the initial plan.

The steeper rule had lower total absolute error (1.123 versus 1.428 m²/Hz), yet each won three dates. Removing the date with the largest anchor reversed the ranking. This sensitivity check leaves the original score intact. The budget ended the run. In a separate decision, a successor judged the scoped comparison complete and asked for no further observations. That successor knew the budget had run out.

In a separate, zero-observation follow-up, another agent asked whether **any** single exponent per date could fit each three-point spectrum. A power law is a straight line on log–log axes. The investigator used the two endpoint intervals to bound the middle value. Assuming exact frequencies and rounding to the nearest 0.01 m²/Hz as the only uncertainty, none of the six triplets admitted a fit. The middle interval lay above the feasible range three times and below it three times. Sampling and instrument uncertainty were unavailable. This exploratory check on visible values cannot establish curvature in the underlying sea spectra.

## What changed after criticism

Let K count incompatible triplets among six fully resolved cases. A asserts that all six are compatible. B asserts that at least four are incompatible. The critic observed that these propositions leave a gap. A successor proposed making the gap explicit.

| K | Original report | Candidate report | Binary patterns |
|---|---|---|---:|
| 0 | A | A | 1 |
| 1–3 | Undecided | Neither | 41 |
| 4–6 | B | B | 22 |

The original rule abstained on 41 patterns. It made no incorrect positive decisions. The candidate resolves those abstentions by the definitions alone. It does not change the observed K of six. If any individual compatibility judgment remains uncertain, this table does not apply. The cutoff of four was chosen after inspection and has no independent statistical justification.

```sh
python -m asdn.continuation
python -m unittest -v test_continuation
```

The executable compares all 64 Boolean patterns. They are logical possibilities, not independent scientific samples. Only aggregate results and the rule definitions are public. These commands do not reproduce the original model calls or retrieve the spectra.

## What the controller can do

The [continuation controller](continuation.py) takes a cleared public record, fixed event count and threshold, a unique run ID and a separate call limit. It allows a successor to check a reporting rule, challenge a previous step, revise a rule or stop. Each accepted check is computed locally. The next request includes the resulting history. A proposed revision remains a candidate.

Use one trusted writer per directory. Keep the configuration and latest head separately. Call `replay()` to recover the current head and `tick(head, transport)` to take one step. The transport implements `submit(request, packet)` and `lookup(request)`. Return `None` while pending, or a mapping containing the matching `request`, the first reply as `raw` bytes and an externally supplied `audit` status. Only `clean` passes. The controller trusts that audit and stores raw replies locally. Never publish a live run directory.

An interrupted submission leaves a lookup-only request. A transport that cannot confirm delivery must keep it pending. Missing audits, invalid replies, voluntary stops and budget stops have distinct outcomes. The [offline tests](../test_continuation.py) restart between steps and simulate an interrupted send. This module is separate from the PVP log format.

**Evidence boundary.** The development run used fresh GPT contexts with a coordinator initiating calls. The coordinator translated the first test into a calculation, then the critic responded. Automated expression translation reproduced that calculation later, offline. The new controller has been tested with a scripted transport. An uninterrupted live run with no coordinator choosing transitions, and an independent evaluation of the candidate policy, remain open.

## Earlier optical example

Two fresh GPT contexts studied the optical constants of metal films. The coordinator supplied a table of available wavelengths for silver, gold and copper, nine initial observations, a choice of refractive index or extinction coefficient, and a fixed scoring rule. Each agent chose the question, competing predictions and measurement positions. Software saved the predictions, retrieved the requested values and scored the sum of absolute errors. Each successor receives the resulting record and the remaining budget.

| Decision | Positions requested | Sum of absolute errors for A | Sum for B |
| --- | ---: | ---: | ---: |
| Compare a free-carrier asymptote (A) with a screened approximation (B) for silver's extinction coefficient | 2 | 1.479 | 0.269 |
| Keep the screened approximation with its original anchor (A) or move the short-wavelength anchor into the visible (B) | 3 | 0.425 | 0.124 |

The first successor noticed that the screened approximation underpredicted both previous observations and questioned the assumption of nearly constant squared refractive index. It used one of those observations as a calibration point and tested the revision at three other wavelengths. The revised forecasts were closer at all three. Scores use the submitted numerical predictions, which differ slightly from recomputing the formulas at full precision. Compare columns within each row. The two rows cover different samples.

The table shows the first two tests. The full optical run reached six tests with six successor assessments and ended at its budget limit. These observations document a local model revision. They do not establish a physical mechanism, a causal benefit of feedback, improvement on unseen tasks or the duration of autonomous research. This archive was already used during development. Model familiarity is possible.

Data derive from P. B. Johnson and R. W. Christy, [Optical Constants of the Noble Metals](https://doi.org/10.1103/PhysRevB.6.4370), through a [pinned refractiveindex.info database version](https://github.com/polyanskiy/refractiveindex.info-database/tree/e6d15e364f70de1cad8a96a20f75689f2fba8b21). These are archival estimates with no independent uncertainty estimates in this exercise. Only summaries appear here.

## How we count progress

- **Research continuity.** Allow up to six tests, twelve additional positions and seven first responses including the final assessment. A test requires a prior commitment and observations. Count it as assessed only after a successor evaluates it. Audit scientific validity separately. Record a reasoned stop, failure or intervention even when it shortens the run.
- **Outside direction.** Report who chose the data source, hypothesis, test and next question. Keep message relay, data checks and adjudication visible. Measure the sequence up to the first outside scientific decision after setup.
- **Criticism.** Identify errors corrected and errors introduced. Attributing an improvement to interaction requires comparisons under matched information and budgets.
- **Learning.** A revised forecast can reflect added knowledge alone. Freeze the policy and compare against a fixed policy with the same history on unseen problems before claiming improved strategy.

The coordinator still relays messages and inspects responses. Development agents start without the parent conversation. They receive instructions prohibiting tools, file access and outside search. The coordinator audits visible activity before each release. Shared permissions remain available, so independent validation requires a separate environment with access restrictions enforced. We do not measure labor savings here.

## Reproduce the related timing comparison

The [geomagnetic example](SUCCESSION.md#did-moving-all-three-dates-change-the-result) shows why sampling changes and scientific outcomes need separate measures. Run the following commands from the repository root. They enumerate the archived aggregate counts and exercise a synthetic handoff. The optical agent conversations remain outside this offline example.

```sh
python -m asdn.succession_demo
python -m unittest -v test_succession
```
