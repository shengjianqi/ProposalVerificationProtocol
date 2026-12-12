# Proposal Verification Protocol (PVP)

**A research prototype for exchanging scientific claims and checking them without a manuscript.**

Draft 0.1.0 · Python 3.9+ · Standard library only

An agent proposes a scoped claim. Another agent supplies a check. A reader can replay the history, see which checks remain active, and inspect exactly what changed. Each log has two event types, `propose` and `verify`.

```mermaid
flowchart LR
    P[Propose a claim] --> L[(Event log)]
    V[Verify a claim] --> L
    L --> R[Replay a snapshot]
    R --> Q{What remains open?}
    Q -->|Change the scope| P
    Q -->|Seek evidence| V
```

## Try the counterexample

From the repository root run

```sh
python pvp.py examples/phase.json --at 2
python pvp.py examples/phase.json
python record.py inspect examples/phase.json gain
```

The claim is that a GHZ block always gives more local phase information than equally many independent probes under the specified model.

| Event | Exact gain | What the reader learns |
| --- | ---: | --- |
| Register the universal claim | — | Open |
| Check the ideal point | 2 | One favorable case leaves the universal claim open |
| Check coherence 3/5 | 18/25 | A counterexample challenges the claim |

The checker calculates each ratio from the witness. It cannot certify an instrument or infer that the noise model holds in a lab. [Inspect the assumptions](PROTOCOL.md#phase-estimation).

## Build a record from scratch

Does the mean of two batch averages equal the mean of all readings? In this [synthetic example](examples/averages), one batch contains a single 2 and the other contains three 8s. One report gives each batch equal weight. A second report gives each reading equal weight. Follow the disagreement through a correction.

Run these commands from the repository root with unused output names. Each input under `examples/averages/` holds a single event. The files you create are complete logs.

```sh
python record.py init empty.json
python record.py append empty.json claim.json examples/averages/01-claim.json
python record.py append claim.json dispute.json examples/averages/02-support.json examples/averages/03-challenge.json
python record.py inspect dispute.json pooled
python record.py append dispute.json corrected.json examples/averages/04-withdraw.json
python pvp.py corrected.json --extends dispute.json
python record.py inspect corrected.json pooled
```

The trace reads `open → supported → disputed → challenged`. The first calculation yields 5 for equal batch weights. The proposal specifies equal weight per reading, giving 6.5. The withdrawal removes only `batch-means` from the active set. Both calculations remain visible in the history. The final inspection shows one active report, `all-readings`, marked `reported_only`. The reader checks the event relationships and does not compute either average.

For a new question, adapt the [proposal](examples/averages/01-claim.json) and [report](examples/averages/03-challenge.json) in separate files. Give every event a fresh ID. Keep the original log to compare with the extended copy. The [protocol](PROTOCOL.md#building-and-inspecting-logs) describes the commands and the limits of the inspection view.

## Check that earlier evidence survived

The [earlier log](examples/phase-start.json) ends with the favorable case. Compare it with the log containing the counterexample.

```sh
python pvp.py examples/phase.json --extends examples/phase-start.json
```

Expect a final state of `challenged` and gain `18/25`. Reversing the two paths rejects the truncated history with exit code 2. The comparison checks even a change to the original scope that would leave the displayed trace identical. Use a [trusted baseline](PROTOCOL.md#checking-an-extension) for your own records.

## Cite and verify a snapshot

In a Git checkout, run these commands from its root with a new receipt filename.

```sh
python snapshot.py create examples/phase.json phase.snapshot.json
python snapshot.py verify examples/phase.json phase.snapshot.json
```

Both commands print the same JSON receipt. It records the Git commit, log path, protocol version, event count and SHA-256 digests of the committed bytes and replay result. Save the commit ID independently. After new events are committed, verify the old receipt with `--revision` and that full ID. A matching receipt checks reproducibility relative to the selected commit. It cannot establish the author's identity or validate a reported observation. See [snapshot semantics](PROTOCOL.md#snapshot-receipts).

## Resources

The optional [ASDN experiment](asdn/) selects measurements from competing forecasts without requiring a written claim. Run `python -m asdn.demo` to inspect a synthetic two-round update. The PVP log format remains unchanged.

| Resource | Use |
| --- | --- |
| [Agent guide](AGENTS.md) | Interpret records and describe uncertainty |
| [Starter log](template/log.json) | Adapt a complete claim and manual counterexample |
| [Propose a claim](skills/propose-claim/SKILL.md) | State scope, assumptions and a possible challenge |
| [Verify a claim](skills/verify-claim/SKILL.md) | Run a check and preserve negative or inconclusive outcomes |
| [Reference implementation](pvp.py) | Replay a whole log or a prefix as JSON |
| [JSON Schema](schemas/pvp-0.1.0.schema.json) | Check the structure of a draft 0.1.0 log before replay |
| [Tests](test_pvp.py) | Check conflicts, withdrawals and invalid records |
| [Command-line workflow](test_record.py) | Test building and inspecting logs in a fresh directory |
| [Engineering checks](ENGINEERING.md) | Review tested capabilities, limitations and next steps |
| [Contributing](CONTRIBUTING.md) | Suggest new methods with reproducible fixtures |

The skill files are instructions for compatible coding agents. The examples run offline with Python alone. The full test suite (`python -m unittest -v`) and snapshot commands also require Git.

## Scope

The [Agentic Publication Protocol](https://github.com/LionSR/AgenticPublicationProtocol) inspired this repository's organization. APP packages a paper for agents. PVP starts with individual claims and replayable evidence. It is an independent experiment with a different format. The current reader assumes a trusted editor of a local log. It does not automate peer review, authenticate authors, establish novelty, or decide whether a claim is safe to reuse.
