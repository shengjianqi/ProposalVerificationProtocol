# When evidence changes the next observation

**14 December 2026 · Development studies in optics, ocean waves and geomagnetism**

Two GPT investigators initially requested the same three days of geomagnetic observations. One then received earlier measurements and moved its entire request to a different window. The other received those measurements later and kept the original dates. Both tested the physical comparison they had already proposed.

This distinction matters for a system that is meant to continue research. A change in sampling can be useful even when the question stays fixed. Conversely, an investigator can ask a different question from its predecessor without needing the predecessor's latest observations to formulate it.

## Did moving all three dates change the result?

Both windows had already been acquired, so we could apply the same forward rule to both without obtaining another measurement. The rule counts elevated intervals followed immediately by another elevated interval. Each window had three eligible elevated intervals and one hit. The daily counts were (2, 1, 0) on April 5–7 and (1, 2, 0) on April 12–14. The quiet third day guarantees that each elevated interval has an observable successor.

Under uniform placement conditional on daily counts, reversing the first 16 three-hour slots maps the two sets of possible placements onto each other and preserves the number of adjacent pairs. In each window, 162 placements give zero hits, 61 give one and one gives two. Both upper tails are **62/224**, and both decisions are inconclusive. The demo reports the two enumerations under `retrospective_windows`.

Only the earlier window was tested prospectively with this rule. The later window was originally tested under a different requirement for neighbors. The retrospective calculation shows why changing a sampling plan alone cannot establish scientific progress. It cannot tell us what an agent would have chosen without feedback.

## Try the checks

From the repository root, with Python 3.9 or later, run

    python -m asdn.succession_demo
    python -m unittest -v test_succession

The [demo](succession_demo.py) uses only the standard library. Its first output is a **scripted synthetic example**. Both actors propose indices 2 and 3. One changes to 3 and 4. The journal charges four requests, retrieves three distinct positions and gives each recipient only its two requested observations. Add `--save NEW_DIRECTORY` to keep the synthetic journal for inspection. The example refuses an existing destination.

The second output recomputes two conditional counts from the published summaries below. The reader can check the arithmetic without the historical model exchanges. The example cannot authenticate the exchanges, establish what reached a model or reproduce a stochastic investigation.

## A comparison fixed before new observations

In each of three projects a coordinator recorded a predecessor's proposed test, pilot measurements, queried positions and remaining resources. Two fresh GPT contexts independently proposed their next investigation without the newly acquired values. One received the values before committing. The other received them after committing. Neither received the predecessor's verdict. Each could stop. Committed requests consumed separate budgets, with duplicate positions retrieved once. The coordinator relayed the messages and checked the decisions.

We asked two questions. Did the successor test a different physical relation or explanation from the predecessor? Did the successor change its own prospective question in response to a specific measurement? We required both, followed by actual acquisition and assessment, for evidence of a new question triggered by the measurements. **None of these three projects met that criterion.** This is a descriptive result on selected development projects. The initial plans may anchor subsequent choices. Investigator draws and prior knowledge were uncontrolled. These cases do not estimate an average effect of disclosure.

| Historical observations | What the successors did | What changed after the initial plan |
| --- | --- | --- |
| [Optical constants of noble metals](https://doi.org/10.1103/PhysRevB.6.4370) | Moved from a test of real permittivity to a comparison involving relative optical loss | Both had already proposed that comparison. One later cited a relevant measurement. Neither changed its design |
| [NOAA NDBC wave spectra](https://www.ndbc.noaa.gov/data/historical/swden/) | Compared normalized frequency distributions at two California buoys | Both had planned the shape comparison. The early recipient added the original discrepancy as a diagnostic |
| [GFZ Potsdam three-hour ap index](https://kp.gfz.de/en/data) | Tested clustering in adjacent time intervals | Both initially selected April 12–14. The early recipient changed to April 5–7. Their different definitions of persistence predated disclosure |

In the wave study the added diagnostic exposed a reversal on the same observations. On 7 January 2023, the high-frequency discrepancy minus the low-frequency discrepancy was +0.3470 when comparing spectral densities directly and −0.0738 after normalizing each band's distribution separately. Both contrasts were negative on January 22. Only the normalized comparison determined the successor decision. Neither date reached the required magnitude of 0.10 on that measure. The result was inconclusive. These differences describe the two observations and do not establish the origin of the waves.

## Why the geomagnetic calculation needs a separate check

The predecessor chose April 2019 and inspected four pilot days. It classified a three-hour interval as elevated when the native ap index was at least 15. The index was used without conversion to a local magnetic field. It then requested April 8, 9 and 11, using April 10 as fixed neighbor information. A focal elevated interval had to have both neighbors inside the four-day window. The measured fraction with at least one elevated neighbor was 2/4. The strict isolated-peak rule required less than one half. The persistence rule required at least two thirds and an upper tail at most 0.05. Neither held.

Under the declared reference model the elevated flags are placed uniformly within each day with daily counts held fixed. The three requested days had counts 3, 1 and 0. Only the first interval of April 10 matters for this enumeration, and it was elevated. There were no missing inputs. The left edge can change the number of eligible elevated intervals. Of 448 placements, 58 with three eligible intervals and 206 with four reached at least one half. The exact upper tail is **264/448**. One successor reported **259/448** while retaining the correct inconclusive decision. The difference is five placements and exceeds rounding error.

The early recipient cited the activity on April 8 and its absence on April 11 when moving its next observation window earlier. On April 5–7 it counted elevated intervals followed by another elevated interval. The observed fraction was 1/3. With daily counts 2, 1 and 0, all 224 placements qualify. A pair occurs within the first day in 56 placements and across midnight in seven, with one overlap. The tail is 62/224. The decision was inconclusive. The delayed recipient used the two-sided rule on April 12–14. Only two elevated intervals remained eligible after excluding the left edge, below the minimum of three. It correctly withheld a test. These different rules and date windows prevent a comparison of which investigator chose better.

## How the two-recipient journal works

The [succession module](succession.py) extends the research workflow alongside the [earlier inquiry journal](inquiry.py). It does not change the PVP log format or create verification events. A trusted single writer calls the following operations.

| Operation | Responsibility |
| --- | --- |
| `Session.start` | Bind a reviewed source, pilot, parent test, collected rows, available indices, two recipients, early recipient and per-recipient allowance. Keep the returned digest separately |
| `view` | Produce the public projection for one recipient. The first stage includes measured indices and withholds their values. The commitment stage reveals the values to the early recipient |
| `Session.answer` | Bind supplied reply bytes to the expected projection. Prospective requests spend nothing. Commitments reserve each investigator's requested positions. A stop or malformed reply ends that route |
| `pending` and `Session.put` | After all active commitments, obtain the union once and record exactly those rows. Final projections include the common parent data and each recipient's own readings |
| `summary` and `Session.load` | Close with the computed accounting and replay under the retained digest. A returned decision records receipt of a structurally acceptable object. Its science requires separate checking |

Keep the complete journal private. Only transmit reviewed projections. A trusted caller supplies the allocation, authenticates recipients, preserves first replies and timings, checks safety and scientific feasibility, and handles acquisition failures. Log digests detect changes relative to a retained version. They cannot attest to external delivery, enforce tool isolation or prevent a recipient from recognizing a public dataset.

The same development module replayed two earlier histories and then ran the geomagnetic succession prospectively. This portable adaptation replayed all three local succession journals with unchanged terminal digests. Only the synthetic fixture is distributed. The earlier optical study had a wording deviation and an allocation cue in a later reader review. That review cannot serve as blinded validation. The wave and geomagnetic studies retained first outputs directly but lacked exact inbound message records. None measured human time savings or demonstrated long-term autonomous operation or strategy improvement.

## Data and attribution

Optical data were tabulated by P. B. Johnson and R. W. Christy and accessed through the [refractiveindex.info database](https://github.com/polyanskiy/refractiveindex.info-database). Wave summaries use NOAA National Weather Service, National Data Buoy Center stations 46013 and 46042. See the [NDBC measurement definitions](https://www.ndbc.noaa.gov/measdes.shtml). The interpretations are the investigators' own. No agency endorsement is implied.

Geomagnetic summaries derive from the definitive planetary ap index of GFZ German Research Centre for Geosciences, Potsdam, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The study selected days, thresholded the index and computed conditional counts. See [Matzka et al. (2021)](https://doi.org/10.1029/2020SW002641) for the index definitions. No observational archives or private transcripts are included.
