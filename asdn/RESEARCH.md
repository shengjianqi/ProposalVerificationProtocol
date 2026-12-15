# Scientific inquiry across agent handoffs

**Development report · 14 December 2026 · Jianqi Sheng**

The [subsequent tide and solar studies](CONTINUITY.md) tested program-generated handoffs. This page preserves the original optical experiment and its proposed next steps.

Can a second investigator pick up a scientific question after the first one leaves? In a development run on a public optical scan, two GPT agents asked three successive questions. Each committed forecasts before receiving the corresponding archived observations. A coordinator transferred the research state between agents. Direct, unattended handoff remains an open engineering and scientific question.

## What a research record should preserve

The [protocol](../PROTOCOL.md) lets a reader replay claims and checks. To continue an investigation, a successor also needs to know which alternatives are still plausible, what evidence would separate them, which observations have already been used and what resources remain. We want the record to support both independent criticism and further work. A paper can describe a particular version of that record.

Our working hypothesis is that an inquiry can continue through four operations.

1. **Propose** competing explanations with predictions that could fail.
2. **Discriminate** by asking which permitted observations could distinguish the explanations.
3. **Acquire** evidence within budget, after recording what each explanation predicts.
4. **Revise** the claims and record contradictions. Continue, branch, replicate or stop based on what remains unresolved.

Whether this structure is minimal depends on the task. We plan to remove or replace each operation and test what the system loses. A single agent may perform several operations.

## Three questions from one scan

The developer selected a previously examined dataset, normalized the position coordinate to [0, 1] and supplied 13 initial readings plus a menu of 23 positions. Each round allowed up to three unused positions. The agents selected the questions, predictions and positions. A coordinator retrieved the requested counts from the archive. No fresh laboratory measurements were made.

| Round | Question and rival forecasts | Absolute error totals in counts | What changed |
| --- | --- | --- | --- |
| 1 · First agent | Is the low central reading an isolated fluctuation in a broad trough (A), or part of a narrower depression (B)? | A 304 · B 184 | B fit better overall, yet the rightmost requested count exceeded its forecast by 131. |
| 2 · First agent | Does the left edge also rise abruptly (A), or is there a more gradual slope (B)? | A 385 · B 205 | Both alternatives overpredicted all three readings. The smaller error for B offered little support for its proposed slope. |
| 3 · Successor | Do the shoulders approximately reflect about 0.50 (A), or does a center nearer 0.48 fit better (B)? | A 88 · B 371 | A met the successor's advance criterion at these three positions. The irregular interior remained unresolved. |

A and B label competing forecasts within a row. They change between rounds. A lower error on a different set of positions cannot establish improvement over time.

### What crossed the handoff

The successor started with a fresh context. The coordinator supplied a compact structured representation of the initial readings, previous questions, rival explanations, forecasts, observations, revised assessment, uncertainty, remaining positions and budget. The successor received no prior conversation or prescribed next question. The coordinator reformatted the saved state and omitted some rationale and earlier position identifiers. That mediation limits what this run establishes.

### Check the arithmetic

The [derived table](optical-errors.csv) gives signed errors in counts, defined as observed minus forecast. Positions are rounded to six decimals for display. The successor required a reduction of at least 100 in total absolute error and a smaller error sum on each side of 0.50. The left side gave 59 versus 255 and the right side 29 versus 116. The total difference was 283. This decision rule compares those particular forecasts. It carries no statistical significance level.

Run the following from the repository root with Python 3.9 or later.

```python
import csv

with open("asdn/optical-errors.csv", newline="", encoding="utf-8") as source:
    rows = list(csv.DictReader(source))

def totals(group):
    return tuple(sum(abs(int(row[key])) for row in group) for key in ("error_A", "error_B"))

for number in ("1", "2", "3"):
    group = [row for row in rows if row["round"] == number]
    print(number, totals(group))

third = [row for row in rows if row["round"] == "3"]
left = totals([row for row in third if float(row["x"]) < 0.5])
right = totals([row for row in third if float(row["x"]) > 0.5])
a, b = totals(third)
print("Criterion met:", b - a >= 100 and left[0] < left[1] and right[0] < right[1])
```

This reproduces the score calculation. It cannot verify when a prediction was made, reproduce a model response, or rule out prior exposure to the archive. The run produced a development trace outside the PVP event log. No PVP verification event is claimed here.

**Data credit.** T. Faleo, F. Steinhauser, G. Weihs, S. Frick and R. Keil, [Supporting Data for the manuscript “Photonic hyperentanglement in polarisation and frequency via joint spectrum shaping”](https://doi.org/10.5281/zenodo.18833943), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We sorted the positions from the first two rows of the InterPair HOM / IndependentHOM scan, rescaled the coordinate, selected the queried positions and subtracted the two forecasts from the reported aggregate counts. The aggregate interpretation is provisional. Exposure and repeatability are unknown here. The replay cannot establish a physical mechanism, a precise center or a new discovery.

## Next steps proposed after the optical study

**First, remove the coordinator's rewrite.** Give a fresh GPT agent the saved machine-readable state and permitted actions. Record exactly where intervention becomes necessary. Then let the agent choose among eligible public physics datasets. Keep failed attempts, unresolved results and justified stops. A run in which an agent only changes measurement positions should be distinguished from one that changes the scientific question.

**Separate knowledge from strategy.** Updating a claim changes what the system knows. Learning changes how it chooses a future investigation. To test learning, freeze the revised strategy and compare it on unseen projects against both a reset agent and an unchanged strategy with access to the same history. To test interaction, count induced errors alongside corrections and include a centralized comparison with the same information and resources.

**Measure scientific quality and labor together.** Statistical methods are available to every workflow. A useful outcome could be less human work at comparable scientific quality. Such a claim requires predefined quality criteria, a measured human baseline and full accounting of preparation, supervision, repair, verification and failed attempts. This run provides none of those comparative estimates.

The first agent cited an observation when changing its question. A matched run with that observation withheld would help assess whether access to it caused the change. One mediated handoff cannot establish sustained autonomy or strategy transfer. See the [experimental milestones](DISCOVERY.md#research-plan) and the [earlier working paper](https://github.com/shengjianqi/ProposalVerificationProtocol/blob/76097ab5b25fa441cbb270d93187da46a79e0321/paper/main.pdf).
