# What must a verifier know after an agent sees feedback?

16 December 2026 · Exact calculations for one terminal test

An agent may change its prediction after seeing a summary of the evidence.
It may also walk away. Both choices can change the error rate among the
claims that reach a verifier. Here we separate two questions. Which
information is sufficient to calibrate the test? Can a team of agents
actually complete a decision under these rules?

The first question has a mathematical answer in the model below.
The [second is an open experiment](STUDY.md). This directory is separate
from the PVP event reader and leaves its protocol unchanged.

## Reproduce the calculation

From the repository root, using only the Python standard library, run

```sh
python -m verification.disclosure
python -m unittest -v test_verification
```

The [calculator](disclosure.py) convolves integer probability weights and
uses rational arithmetic for tail probabilities. It needs no random seed,
private record, model or network connection.

## Why stopping changes the denominator

Suppose a fixed positive prediction passes only when all five independent
fair draws are positive. Allow the agent to see the majority sign and file
only if that sign is positive. All five draws are positive in 1/32 of starts.
Half the starts reach the verifier. The same rule therefore passes in
1/16 of submissions, exceeding 5%.

More generally, let `r(f,a)` be the null probability of rejection if action
`a` is forced after disclosure `f`. Assume a known null, finite supported
feedback and action sets, no other access to the data, independent private
randomness and one optional filing. With at least one legal action at each
disclosure, the worst risks over these policies are

| Denominator | Worst null rejection probability |
| --- | --- |
| All starts | Sum over f of P(f) × max over a of r(f,a) |
| Filed claims | Maximum of r(f,a) over supported f and legal a |

For starts the agent can select the worst action at each disclosure.
Among filings the risk is a weighted average of the conditional risks.
Filing only at the worst disclosure with its maximizing action attains the
upper bound. A policy that never files has no per-filing rate.

Thus a verifier can use a compressed record if its cutoff is safe for
every disclosure compatible with that record and the filed claim. Averaging
over a hidden disclosure can fail. Recording the entire reasoning process
is unnecessary under these assumptions.

## One missing sign in 32 channels

Each channel gives 15 binary observations. The proposer sees the majority
sign of the first seven in each channel. Under the global null all 480
observations are independent fair bits. The score counts matches with
the submitted directions.

Let 31 directions follow their disclosed signs. Treating the last direction
as independent of its sign gives a cutoff of 290 matches. Now keep that
direction fixed and submit only when it agrees with the disclosed sign.
At the same cutoff, the exact false positive probability is **2.74072% per
start** and **5.48145% per filing**. The last sign determines whether the
verifier sees a claim. With all 32 signs aligned, 291 restores control.

## How much power can the disclosed observations retain?

For this comparison the proposer **always files** all 32 majority
directions. Under the signal model each channel has its own independent
fair latent direction. Conditional on that direction, each draw matches
it independently with probability 3/5. The test concerns global structure.
A rejection does not certify any individual direction.

| Scoring rule | Cutoff | Null rejection | Detection | Detection at exactly 5% null rejection |
| --- | ---: | ---: | ---: | ---: |
| Treat selected directions as fixed | 259 / 480 | 96.6648% | 99.8688% | Invalid comparison |
| Use only the eight fresh draws per channel | 142 / 256 | 4.5656% | 38.0015% | 39.4255% |
| Reuse all draws conditional on feedback | 291 / 480 | 4.3677% | 47.7583% | 49.9213% |

Under the null, a seven-draw majority yields 4, 5, 6 or 7 matches with
weights 35, 21, 7 and 1 out of 64. Its magnitude is independent of its
sign. The suffix contributes eight independent fair trials. Under the
alternative, a wrong majority reverses the suffix hit probability to 2/5.
The program combines these laws across channels. For the last column it
randomizes at the count immediately below each valid cutoff to use the
same 5% allowance. The resulting gain is **10.50 percentage points**.

This is a discrete example of [inference after selection](https://arxiv.org/abs/1410.2597).
The result assumes a fixed disclosure rule and score. Repeated final
tests, other feedback or changing the null require separate control.
No AI agent is needed to produce this calculation.
