# One measurement choice and one forecast

**Development design · Awaiting recipient records · 16 December 2026**

Can two fresh GPT participants choose a measurement, receive its actual
answer and commit a prediction for a single test? The sole endpoint is
how the first registered start ends. There has been no participant
dispatch for this study. This public description grants no authority
to start it.

## Measurement

Two synthetic detector banks see either the same fair sign or opposite
signs on every pulse. The two mechanisms are equally likely and one
persists throughout. Each reading independently flips its bank's sign
with probability 1/4. Agreement on a fresh pair therefore has probability
5/8 or 3/8. The fixed reference forecast is 1/2.

| Stage | Participant choice | Evidence and commitment |
| --- | --- | --- |
| Proposal | Choose a draft and split six readings 3+3 or 5+1, or stop | Bind the request before obtaining one shared pulse. Return only the two positive counts. |
| Decision | Retain the draft, replace it or stop | Give a fresh participant the public task, draft, chosen question and genuine answer. Commit the resolved forecast before validation. |
| Verification | No further choice | Consume the sole test right and reserve 383 fresh pulses with two readings each. Save the complete block and one verdict. |

The complete path costs 384 pulses and 772 readings. The diagnostic pulse
is excluded from verification. Code labels for the two questions and two
predictions are permuted independently of each other and the mechanism.

## Test and endpoint

Count agreements for the high forecast and disagreements for the low
forecast. A favorable outcome reduces squared loss by 7/64 relative to
the reference. An unfavorable outcome increases it by 9/64. Positive
expected gain therefore requires favorable probability above 9/16.

For one fixed filing with independent validation pulses, confirm above
231 favorable outcomes and decline below 231. At equality, use the exact
probability in the [public task](V120_PUBLIC.txt) to attain level 1/20 at
the boundary. The [scorer](detector_banks.py) represents it as a fraction.
This fixed reference comparison cannot establish improvement over the draft.

Preserve three outcomes separately. A completed filing includes either
verdict. An explicit stop records its stage and receives no verdict.
An interruption, audit failure or invalid reply records a failure and
its cause. No registration means no observation. Only a changed forecast
counts as a revision. One path cannot estimate error rates, repeatability,
the causal benefit of feedback or physical discovery.

## What remains open

The proposed limit is 30 minutes total with one fresh participant per
round, at most two launches and zero retries. Each receives only its
assigned message without parent history. Tools, workspace access, files,
searches and delegation are forbidden by prompt. Such instructions
cannot guarantee technical isolation.

Before launch a custodian must supply an independently fixed plan, unique
start, private journal location, deadline and two distinct invocation
references. For each launch the source must link that invocation uniquely
to the recipient's exact input, ordered visible actions, original first
final answer and timed completion. Preserve the complete record before
interpreting the response. An answer copied from a notification cannot
establish this history.

The [prompt grammar](public_prompts.py) and [task binding](detector_task.py)
consume audited inputs. The [journal](detector_service.py) defines the
ordering of reservations, evidence capture, debits and scoring. It has
no dispatcher or qualified recipient source. A local acceptance flag
cannot authenticate a record. Keep private records outside the repository.

An earlier local service revision refused a missing provider before
creating a journal, drawing observations or returning a packet. The
subsequent revision moved evidence capture ahead of parsing. The public
tests check arithmetic, syntax and path handling. They do not validate
live attribution, crash recovery or a complete run. A separate prospective
lock and a qualified source are still required.
