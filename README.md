# Proposal Verification Protocol (PVP)

**A research prototype for exchanging scientific claims and checking them without a manuscript.**

Draft 0.1.0 · Python 3.9+ · Standard library only

An agent proposes a scoped claim. Another agent supplies a check. A reader can replay the history, see which checks remain active, and inspect exactly what changed. The project explores the two-operation model in *The Minimal Structure of Scientific Discovery*, a manuscript in development.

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
python -m unittest -v
```

The claim is that a GHZ block always gives more local phase information than equally many independent probes under the specified model.

| Event | Exact gain | What the reader learns |
| --- | ---: | --- |
| Register the universal claim | — | Open |
| Check the ideal point | 2 | One favorable case leaves the universal claim open |
| Check coherence 3/5 | 18/25 | A counterexample challenges the claim |

The checker calculates each ratio from the witness. It cannot certify an instrument or infer that the noise model holds in a lab. [Inspect the assumptions](PROTOCOL.md#phase-estimation).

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

## Start a record

Copy [the starter log](template/log.json) into your own working directory. Give each event a unique ID. Append new evidence and keep previous observations intact. The [protocol](PROTOCOL.md) defines the record and replay rules. A result marked `reported_only` comes from a declaration that the program has not independently checked.

| Resource | Use |
| --- | --- |
| [Agent guide](AGENTS.md) | Interpret records and describe uncertainty |
| [Propose a claim](skills/propose-claim/SKILL.md) | State scope, assumptions and a possible challenge |
| [Verify a claim](skills/verify-claim/SKILL.md) | Run a check and preserve negative or inconclusive outcomes |
| [Reference implementation](pvp.py) | Replay a whole log or a prefix as JSON |
| [JSON Schema](schemas/pvp-0.1.0.schema.json) | Check the structure of a draft 0.1.0 log before replay |
| [Tests](test_pvp.py) | Check conflicts, withdrawals and invalid records |
| [Engineering checks](ENGINEERING.md) | Review tested capabilities, limitations and next steps |
| [Contributing](CONTRIBUTING.md) | Suggest new methods with reproducible fixtures |

The skill files are instructions for compatible coding agents. No plugin installation, account or network access is required for the example.

## Scope

The [Agentic Publication Protocol](https://github.com/LionSR/AgenticPublicationProtocol) inspired this repository's organization. APP packages a paper for agents. PVP starts with individual claims and replayable evidence. It is an independent experiment with a different format. The current reader assumes a trusted editor of a local log. It does not automate peer review, authenticate authors, establish novelty, or decide whether a claim is safe to reuse.
