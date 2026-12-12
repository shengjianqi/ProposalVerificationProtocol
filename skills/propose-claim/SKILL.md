---
name: propose-claim
description: Draft a scoped scientific claim as a PVP proposal and check its log.
---

Read PROTOCOL.md and inspect template/log.json. Determine the exact claim, quantifier, assumptions, resource comparison and a possible adverse observation. Use a fresh event ID and a versioned predicate. If the meaning changes, use a new predicate. Keep the previous record intact. Work on a copy if no target log was specified.

Append a proposal to the array. Run `python pvp.py PATH` with the log path. Report the ID, scope and unresolved assumptions. Registration alone supplies no evidence.
