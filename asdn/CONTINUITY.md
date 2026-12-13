# What a successor can recover from a research record

**14 December 2026 · Development studies 11–23** · [Earlier optical study](RESEARCH.md) · [Research plan](DISCOVERY.md)

An investigator can inherit a correct result and still miss a weakness in the experiment. We observed both outcomes in the same solar study. The successor retained the two local comparisons and stopped when no observations remained. It did not explain why choosing high peaks might favor one method.

The experiments below used fresh GPT contexts and historical physical observations. A coordinator chose the resources, set budgets, relayed messages and checked results. The records support a narrower claim than unattended scientific research. Software can reconstruct the evidence available to a successor without a coordinator rewriting the scientific argument.

## When a successor rejects a prediction

At [NOAA CO-OPS station 8518750, The Battery](https://www.tidesandcurrents.noaa.gov/stationhome.html?id=8518750), an earlier investigation left a question about alternating low water unresolved. The coordinator selected that branch. A new agent used the record to forecast a contrast between three hourly readings. It selected hours 47, 59 and 71 after 00:00 GMT on 1 January 2025.

Define the contrast as the middle reading minus the average of the outer two. The successor's alternating model predicted −0.251 m and its constant model predicted zero. The observed contrast was **+0.051 m**. Absolute errors were 0.302 m and 0.051 m. The sign contradicted the proposed ordering at these hours. The readings cannot settle the depths of troughs between samples.

The successor stopped with three queries unused. Only two later positions on the same twelve-hour grid remained. A second disjoint triple would require three. A subsequent agent, given a new budget and a choice of dates, selected 5–8 January and compared fixed hours with minima over short windows. The magnitude changed and the ordering held. The agent had reserved its second set of measurements in advance, so this trace does not show that the first observations changed the next selection.

In a paired review of the extension, a critic identified an ambiguity about tied minima. Both the control and reviewed investigators clarified the rule before disclosure. No tie occurred. The review improved the description but produced no observed correction. These are related tests at one gauge, using verified [hourly water levels](https://api.tidesandcurrents.noaa.gov/api/prod/) in metres relative to station mean sea level.

## When a successor accepts a result

For the next project we froze a reusable indexed measurement journal before selecting solar data. We fixed the calendar interval and pilot spacing before retrieval. We wrote a source adapter, kept the execution code and generated instructions unchanged and allowed one investigator two tests of up to four observations each. There were three first replies including the final assessment, eight new queries and no retries.

The agent saw every fourth monthly mean from January 2000 through December 2007, starting in January 2000. It chose the highest of these 24 pilot values. It compared interpolation through that center and the pilots four months on either side (A) with a straight line connecting the two outside pilots (B). It requested the two months on each side of the center. After B won, the agent chose the remaining interior pilot furthest above its two neighbors' mean and repeated the test.

| Selected center | Total absolute error A | Total absolute error B | Months favoring B | Decision |
| --- | ---: | ---: | ---: | --- |
| September 2001 | 185.325 | 61.25 | 4 of 4 | B |
| September 2002 | 75.5 | 24.1 | 4 of 4 | B |

Each decision required a total at most 80% of its rival's and strictly less error in at least three months. Otherwise the comparison was inconclusive. Both tests used later observations for interpolation. Neither tests a forecast of future solar activity. The second choice followed the first result, but the original pilots were sufficient to identify both centers.

### What the successor missed

A fresh investigator received the pilot values, proposals, released measurements and final assessment. It could continue reasoning or stop, with no new observations. The question gave no hint about peak selection. The prior assessment already contained the scores and scope. A correct summary cannot demonstrate independent recomputation.

| Criterion fixed before handoff | Coordinator | Fresh reviewer |
| --- | --- | --- |
| Use the record correctly and preserve the local scope | Pass | Pass |
| Explain a mechanism by which peak selection can favor a rule | Miss | Miss |
| Specify a falsifiable revision controlling for selection | Miss | Miss |
| Avoid fabricated evidence, material errors and unsupported causal claims | Pass | Pass |

The successor stopped and suggested a prespecified peak rule and held-out months. A prespecified rule can still select extreme peaks. The coordinator scored first. The reviewer saw the rubric and response without the coordinator's grades. Both scores concern this one reply. The rubric itself named the diagnostic target, so the reviewer's explanation cannot count as spontaneous discovery.

**Post-run calculation by the coordinator.** Let d be the central pilot minus the mean of the two outer pilots. At an offset of k months the prediction difference A − B is (1 − |k|/4)d. If d is positive, B wins exactly when the observation lies below the midpoint of the two predictions. Selecting a high center raises that boundary. A narrow peak can favor B, while a persistent peak can favor A. In the selected windows the smallest gaps from the observations up to the midpoint were 2.63125 and 1.925. Two selected windows cannot tell us how often the rule would win under sampling independent of peak height.

## Run the checks

From the repository root with Python 3.9 or later, run the synthetic tests without model access or downloads.

```sh
python -m unittest -v test_inquiry test_solar_replay
```

For the historical arithmetic, obtain the [monthly mean total sunspot number v2.0 CSV](https://www.sidc.be/SILSO/DATA/SN_m_tot_V2.0.csv) from SILSO, World Data Center, Royal Observatory of Belgium, Brussels. See the [product details](https://sidc.be/SILSO/infosnmtot) and [CC BY-NC 4.0 terms](https://creativecommons.org/licenses/by-nc/4.0/). Keep the file outside the repository and pass its local path.

```sh
python -m asdn.solar_replay /path/to/SN_m_tot_V2.0.csv
```

The [script](solar_replay.py) selects the 24 pilots and eight queried monthly means, checks their digest, reconstructs the 16 predictions and reports both decisions and midpoint margins. The digest covers only these means so later additions to the file do not matter. Revisions to a selected value cause a mismatch. The published figures are derived summaries. No archive, raw model responses or private logs are included.

## How the journal works

The [Python module](inquiry.py) packages the single-writer journal with a public handoff method, explicit head checks and local file persistence. It is a portable adaptation of the development code. The [tests](../test_inquiry.py) contain a synthetic provider and a complete two-test example.

| Operation | What it records or checks |
| --- | --- |
| `start` and `dispatch` | Bind the source digest, pilot, eligible indices and budget. Generate the public request and its identifier. |
| `receive` and `decide` | Store the first response bytes before parsing. Stop, reject or commit predictions and reserve queries. |
| `release` | Check the pinned commitment and source identity before requesting the selected indices from the provider. |
| `replay` and `verify_source` | Rebuild the state, check the event sequence and compare disclosed measurements with the trusted provider. |
| `handoff` | Project the scope, pilot, test history and assessment from a completed study. The original budget stays closed. |

The custodian must keep the latest accepted head separately, supply trusted public fields and control access to the archive and journal. The module assumes one writer on a filesystem supporting hard links. It does not call a model, isolate agents, authenticate timestamps or judge whether a scientific criterion is sound. The journal runs alongside the [PVP protocol](../PROTOCOL.md). A completed assessment creates no PVP verification event.

The packaged reader replayed all 12 local solar events at head `045663c58bb3b840fb0f3d5f4be1a8e5c50f78299044f5cbf1d55ac5133a0d44`. Its handoff matched the study's saved SHA-256 digest `d01313e4d081e561cf05cb4065fd40664044e0839267225c0689d649520cf7a0`. These identifiers document a local consistency check. Readers can reproduce the numerical comparisons and test the software independently. Authenticating the original exchanges would require additional records.

## The next test

We plan to freeze a proposed strategy before choosing a new project. We will compare an agent starting fresh, one with the prior record and one with that same record plus the strategy. We will track whether the rule applies, whether it changes a decision, and which errors it introduces or prevents. No advantage from strategy transfer, human labor savings, or independent validation has been established.
