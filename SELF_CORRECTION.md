# Science after the verdict

**A research position on continuous self-correction by AI agents** · [中文](SELF_CORRECTION.zh-CN.md) · [Project](README.md)

Imagine that every agent in a laboratory agrees on a result. A year later, someone finds an error in the calibration they all used. Which conclusions should change? Which remain sound? Could a new investigator answer those questions if the original team had disappeared?

**We would judge a scientific system by what it can do the day after its consensus breaks.**

## Where we part with the usual workflow

We think science can dispense with a compulsory sequence of submission, peer review and acceptance. Criticism matters because it can uncover a hidden assumption, produce a counterexample or suggest a measurement that separates rival explanations. None of these acts needs to wait for a manuscript. None should lose its force after publication.

Replacing each reviewer with an agent leaves the central problem intact. Ten agents can inherit the same error from one dataset. Their agreement tells us something about their judgments. Counting their votes cannot tell us whether the instrument was calibrated correctly. An independently derived argument or a measurement with a different failure mode can change what we know.

Even the sequence “discover, then verify” is too narrow as a model of inquiry. A failed replication can expose a defect in the replication procedure. A later check can restore a conclusion that an earlier check displaced. **The test, its assumptions and the correction itself must all be open to criticism.** No agent has the last word.

## A correction has a boundary

Consider the [phase-estimation record](examples/phase.json). Under its [stated model](PROTOCOL.md#phase-estimation), a two-probe GHZ block has information gain $G=2v^2$ relative to two independent probes, where $v$ is single-probe coherence.

| What the record says | What survives scrutiny |
| --- | --- |
| At ideal coherence, the gain is 2. | Keep it. Substitution of $v=1$ gives 2. |
| The block has an advantage at every allowed coherence. | One admissible case defeats this claim. At $v=3/5$, the gain is $18/25<1$. |
| We should therefore always prefer the block on information gain alone. | Reconsider the recommendation. For two probes, a strict advantage requires $v>1/\sqrt{2}$. |

The third row illustrates a possible downstream decision. The log contains the universal claim and two checks. It does not encode that recommendation. From the repository root, compare the record before and after the counterexample.

```sh
python pvp.py examples/phase.json --at 2
python pvp.py examples/phase.json
```

The reader leaves `gain` open after `ideal` and marks it challenged after `counterexample`. The favorable point remains true. The calculation alone says nothing about whether this noise model fits a particular instrument. A later investigator could challenge that assumption without altering the arithmetic.

## What might be minimal?

Suppose two laboratories record the same conclusion. One derived it solely from a calibration later withdrawn. The other also has independent evidence sufficient to support it. A successor who sees only the conclusion and the withdrawal receives identical inputs in both cases, yet the justified updates differ. No rule using just those inputs can always choose correctly.

This example motivates retaining access to **the scope of a claim, the grounds on which it depends, and a trace of what changed and why**. The information may live in a record or be recoverable elsewhere. The example establishes a limitation of the restricted inputs. It leaves open how little information would suffice in a given setting.

## How we would test this position

Give a successor an evolving record without naming the error or prescribing a test. Let it decide whether to challenge a premise, derive a counterexample, seek evidence or leave a conclusion alone. Later, let another agent inspect the revision when new evidence arrives. Preserve each version so an independent reader can reconstruct the change.

We would count a repair only when the agent supplies a checkable reason and updates the affected conclusions. We would also report valid claims damaged, consequences overlooked, earlier errors reintroduced and justified uncertainty preserved. A loss of support can leave a question open. It need not establish the opposite result.

The strongest challenge to our design would be a simpler record that permits the same warranted repairs under the same access and cost constraints. If a successor can recover the missing grounds cheaply, we should remove the redundant fields. If agents merely follow supplied corrections, we have measured their ability to follow instructions.

## What exists today

[PVP draft 0.1.0](PROTOCOL.md) can replay claims, checks and withdrawals. Its two event names describe how to append to the log. A status summarizes the active checks. It carries no final scientific authority. The example above uses a supplied counterexample. The software did not discover it autonomously.

We have yet to demonstrate that a succession of agents can reliably identify errors, trace their consequences and correct previous corrections. That is the research question we want the project to answer.
