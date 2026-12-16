# Proposal Verification Protocol (PVP)

**What is the least an AI agent must leave behind for another to find and correct its mistakes?**

Draft 0.1.0 · Python 3.9+ · Standard library only

## Our position · Science needs a continuing capacity for self-correction

An agent can be wrong. So can every agent that reviews its work. If all of them rely on the same faulty calibration, unanimous agreement adds no independent measurement. **A scientific record should let a later investigator challenge the calibration, trace which conclusions depend on it, and preserve the ones that still hold.**

We think scientific knowledge can develop without a mandatory submission, review and acceptance sequence. A check can itself contain the error. A correction must remain open to challenge, even after the original investigators have left. Peer criticism is valuable wherever it changes what someone can inspect, reproduce or test.

In our [quantum sensing example](#try-the-counterexample), a single counterexample overturns “the sensor always has an advantage.” The calculation at ideal coherence survives. A system that discards both statements has made a second mistake.

**[Read the research position](SELF_CORRECTION.md) · [中文版](SELF_CORRECTION.zh-CN.md) · [Replay the example](#try-the-counterexample)**

### What PVP does today

PVP records two kinds of events, `propose` and `verify`. They describe edits to an evolving record. They impose no permanent investigator roles or final acceptance step. The reader replays checks and withdrawals. **Whether agents can autonomously find a bad premise and repair its consequences across successive handoffs remains an open question.**

## Earlier work · Verification after feedback

**What must a verifier know when an agent can change its prediction or stop after seeing evidence?** In a synthetic example, omitting one disclosed sign gives a false positive risk of **2.74% per start** and **5.48% per submission**. A verifier that counts only starts can miss the problem.

At the same 5% false positive rate, accounting for the disclosed information raises detection from **39.43%** with fresh observations alone to **49.92%** with calibrated reuse. These are exact probabilities for one specified model and one final test. [Reproduce the calculation](verification/) with `python -m verification.disclosure`.

The [two-detector study](verification/STUDY.md) asks whether two AI agents can choose a measurement, use its answer and commit one forecast. The linked materials document the design and code. They provide no independent demonstration of sustained self-correction.

## Companion paper · Scientific handoffs

**Companion paper** · Jianqi Sheng, [*The minimal structure of scientific discovery by AI agents*](paper/main.pdf)

Working paper · 15 December 2026 · [Single-file LaTeX](paper/main.tex) · [Three vector figures](docs/figures.pdf) · [Build and verify](paper/) · [Project website](https://shengjianqi.github.io/ProposalVerificationProtocol/)

What must an AI agent leave for its successor when the next scientific question is still unknown? For a constructed spectrum with 601 comparisons, preserving current and future three-pair peak tests takes 488 transmitted bits without a read. One read before the question saves one bit. Waiting for the question reduces the optimum to **217–239 bits**. These bounds count the message alone. The archive and public decoding table are separate.

[![The first agent commits a message before it knows the question. A successor can consult the archive or update the message as new observations arrive.](docs/overview.png)](docs/figures.pdf)

The paper establishes information requirements for a synthetic problem. The [earlier studies and software archive](paper/#earlier-versions) cover different questions.

## How much evidence must a successor inherit?

**[How much can a high score hide?](asdn/POOLED_SPECTRA.md#a-smallest-test-for-loss-of-the-first-group)** · A fixed policy that discards the first group of synthetic spectra can still answer 74 of 75 questions correctly. With a three-bit handoff and two later reads, 25 histories are necessary and sufficient to expose that loss under exhaustive testing. For a single question, the [best sampling design](asdn/POOLED_SPECTRA.md#which-single-question-best-detects-early-loss) raises the minimum error from 1/6 to 1/4. Run `python -m asdn.pooled_message --retention` to replay five policies.

**[What must a successor inherit if the study could end at any step?](asdn/POOLED_SPECTRA.md#a-single-policy-for-every-stopping-time)** · With five lookups, two groups of synthetic spectra need no message if the study ends there. If it might continue, two bits must already survive to guarantee the shortest final message at every stop. The [proof and executable check](asdn/POOLED_SPECTRA.md#which-continuing-records-work-at-every-stop) characterize every optimal continuing record for two free bits per group and at least two lookups. Run `python -m asdn.pooled_message` to compare the costs.

**[When one lookup answers two questions](asdn/POOLED_SPECTRA.md)** · Consider six groups of two synthetic spectra. Once the control group is known, five lookups guarantee all twelve answers if the two spectra in each group always differ. If they differ with probability 99%, five lookups still give a 95.1% chance of getting everything right, but a guarantee takes ten. Run `python -m asdn.pooled_spectra` for the exact probabilities.

**[Keeping a handoff updatable](asdn/PERSISTENCE.md)** · With one lookup before the question is known, a three-pair window summary can be updated without consulting the archive. Two extra possible message values above the single-handoff minimum suffice at every length. One cannot suffice throughout. Run `python -m asdn.persistent_windows` for the proof certificate and a 601-join example.

**[Minimum information for a scientific handoff](asdn/MINIMAL.md)** · 15 December 2026. Suppose an investigator must leave a record before learning which part of a spectrum the next investigator will ask about. In a constructed ten-pair example, one bit answers the whole-spectrum question. Answering any three-pair window takes seven bits. Any two-pair window takes nine.

**[When to consult the archive](asdn/MINIMAL.md#when-to-consult-the-archive)** · After one new pair arrives, the successor can answer one three-pair question with eight bits without archive access, seven bits with one lookup before learning the window, or four bits with one lookup after learning it. Run `python -m asdn.window_timing` to verify all three minima. These constructed examples extend the December 13 manuscript.

**[How the message grows with the archive](asdn/MINIMAL.md#bounds-for-arbitrary-lengths)** · With one lookup after learning the question, the published certificates bound the minimum for 601 old joins between 217 and 239 bits. The upper bound allows an exponentially large public table. Run `python -m asdn.window_rate` for the lower bound and `python -m asdn.window_239_verify` for the improved upper bound.

## From one investigator to the next

**[From a wave spectrum to a revised decision rule](asdn/SUSTAINED.md)** · 14 December 2026. After six observation requests and six successor assessments, a new investigator questioned whether any single exponent could fit each spectrum. A critic then identified an ambiguity in the reporting rule. A successor proposed a correction. The research run required coordination. The correction has passed a logic check and awaits independent evaluation.

Run `python -m asdn.continuation` to compare the rules across all 64 possible binary patterns. Run `python -m unittest -v test_continuation` to exercise the [restartable controller](asdn/continuation.py) with a scripted transport. Both run offline. The controller stores the request before submission, accepts one audited reply, and distinguishes an agent's decision to stop from budget exhaustion.

**[When evidence changes the next observation](asdn/SUCCESSION.md)** compares plans recorded before and after access to measurements in three physics studies. One successor moved its entire observation window. None of the three studies established that the new evidence prompted a new physical question. Run `python -m asdn.succession_demo` to inspect a synthetic handoff and recompute the geomagnetic counts.

**14 December 2026 · [Research update and reproducible checks](asdn/CONTINUITY.md).** A fresh GPT agent inherited a tidal study, tested a new prediction and stopped when the remaining hours could not support a second disjoint test. In a solar study, a successor correctly retained two local results but missed how selecting extreme peaks could favor one interpolation rule.

In the [earlier optical study](asdn/RESEARCH.md), a coordinator rewrote the handoff. The new [inquiry journal](asdn/inquiry.py) generates the record from saved events and releases requested observations only after a commitment. The coordinator still chose sources and relayed messages. These development studies predate any independent test of sustained autonomy or strategy improvement. They are separate from the working paper.

Run the offline handoff and scoring tests with `python -m unittest -v test_inquiry test_solar_replay`. No data download or model access is needed for these tests.

## From a proposal to the next observation

The [research plan](asdn/DISCOVERY.md#research-plan) links three capabilities. An agent proposes competing predictions, checks which differences the available observations can resolve, then chooses a measurement under a budget. It revises the claim, records unresolved conflicts and decides whether another investigation is justified. A well-supported decision to stop is a valid outcome.

[Run the synthetic example](asdn/DISCOVERY.md#run-the-example) with Python and the standard library. Two explanations agree on the original settings and disagree after an instrument swap. A fixed rule independently selects the same grouping as the submitted candidate. The example shows how to detect that tie before spending the observation budget.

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

## Install project skills

Use a reviewed local checkout and an existing, trusted project directory. From the PVP root replace `PROJECT` with that directory and choose the host. The examples use the [Codex project skill location](https://developers.openai.com/api/reference/cli) and the [Claude Code project skill location](https://code.claude.com/docs/en/skills).

```sh
python manage_skill.py install codex propose-claim PROJECT
python manage_skill.py install codex verify-claim PROJECT
python manage_skill.py install claude propose-claim PROJECT
python manage_skill.py install claude verify-claim PROJECT
```

Each command installs one self-contained directory under `.agents/skills/` for Codex or `.claude/skills/` for Claude Code. The package includes the guide, protocol, starter log, builder, reader and a checksum receipt. The manager operates offline. It does not start an agent or change global settings. Review the installed files before enabling them in a trusted project session. Ask the agent to propose a scoped claim or check an existing claim. Use the project root for working files.

For example, check an installed Codex reader independently from the target project root.

```sh
python -B .agents/skills/verify-claim/pvp.py .agents/skills/verify-claim/template.json
```

Expect a final `challenged` state with `reported_only` set to true. Use `-B` to avoid generating bytecode inside the package. Save all logs outside skill directories.

For maintenance run the following from the checkout you want to use. Substitute the same host, skill name and project as for installation.

| Command | Effect |
| --- | --- |
| `python manage_skill.py check codex verify-claim PROJECT` | Check the local receipt and compare every packaged file with this checkout. |
| `python manage_skill.py update codex verify-claim PROJECT` | Replace an intact installation with files from the reviewed checkout. Repeat for each desired skill. |
| `python manage_skill.py remove codex verify-claim PROJECT` | Remove only the named, intact installation. Project data and sibling skills remain in place. |

Install refuses an existing destination. Update and removal stop on changed, missing or extra files, including bytecode, and on redirected skill paths. Back up local changes independently before resolving a mismatch. The receipt detects accidental changes. It cannot authenticate its own contents or the checkout. Use one writer at a time. Updates stage files beside the destination and attempt rollback on activation failure. After an interruption inspect any remaining `.pvp-*` staging folder for a backup before proceeding.

## Resources

The optional [ASDN experiment](asdn/) selects measurements from competing forecasts without requiring a written claim. Run `python -m asdn.demo` to inspect a synthetic two-round update. To follow a conflict through model revision and fresh measurements, [reproduce the complete example](asdn/README.md#reproduce-the-complete-example) with or without a PVP log.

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
| [Candidate verification](RELEASE.md) | Test a committed revision in a fresh local checkout and verify snapshot receipts |
| [Contributing](CONTRIBUTING.md) | Suggest new methods with reproducible fixtures |

The skill files are instructions for compatible coding agents. The examples run offline with Python alone. The full test suite (`python -m unittest -v`) and snapshot commands also require Git.

## Scope

The [Agentic Publication Protocol](https://github.com/LionSR/AgenticPublicationProtocol) inspired this repository's organization. APP packages a paper for agents. PVP starts with individual claims and replayable evidence. It is an independent experiment with a different format. The current reader assumes a trusted editor of a local log. It does not automate peer review, authenticate authors, establish novelty, or decide whether a claim is safe to reuse.
