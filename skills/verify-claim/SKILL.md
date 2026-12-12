---
name: verify-claim
description: Challenge or support an existing PVP claim with a reproducible scoped check.
---

Read PROTOCOL.md. Locate the proposal and replay the prior prefix. Inspect assumptions and try a counterexample before treating a successful case as support. For ghz.uniform_gain.v1 use ghz.witness.v1 with exact integer input fields. Otherwise use report only when an actual observation and source exist. Never invent an outcome.

Append a new verification to a working copy. Run `python pvp.py PATH --extends BASELINE` with the trusted original as BASELINE. Stop if this comparison fails. Identify the event ID and whether evidence was computed or reported. Preserve inconclusive outcomes. Withdraw a check only with an explicit reason and authorization.
