# Continuing an investigation across agents

**14 December 2026 · Development snapshot after two acquisitions**

A research program can make progress by testing a weak assumption, replicating a result or choosing a more informative observation. We now record how long agents can make and check these decisions before someone else has to choose the science for them. A [separate test](SUCCESSION.md) asks whether seeing evidence prompted a new physical question.

## An optical example in progress

Two fresh GPT contexts studied the optical constants of metal films. The coordinator supplied a table of available wavelengths for silver, gold and copper, nine initial observations, a choice of refractive index or extinction coefficient, and a fixed scoring rule. Each agent chose the question, competing predictions and measurement positions. Software saved the predictions, retrieved the requested values and scored the sum of absolute errors. Each successor receives the resulting record and the remaining budget.

| Decision | Positions requested | Sum of absolute errors for A | Sum for B |
| --- | ---: | ---: | ---: |
| Compare a free-carrier asymptote (A) with a screened approximation (B) for silver's extinction coefficient | 2 | 1.479 | 0.269 |
| Keep the screened approximation with its original anchor (A) or move the short-wavelength anchor into the visible (B) | 3 | 0.425 | 0.124 |

The first successor noticed that the screened approximation underpredicted both previous observations and questioned the assumption of nearly constant squared refractive index. It used one of those observations as a calibration point and tested the revision at three other wavelengths. The revised forecasts were closer at all three. Scores use the submitted numerical predictions, which differ slightly from recomputing the formulas at full precision. Compare columns within each row. The two rows cover different samples.

At this snapshot the first test has a successor assessment and the second has numerical scores. These observations document a local model revision. They do not establish a physical mechanism, a causal benefit of feedback, improvement on unseen tasks or the duration of autonomous research. This archive was already used during development. Model familiarity is possible.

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
