---
name: propose-claim
description: Draft a scoped scientific claim as a PVP proposal and check its log.
---

Read PROTOCOL.md and inspect template/log.json. Determine the exact claim, quantifier, assumptions, resource comparison and a possible adverse observation. Use a fresh event ID and a versioned predicate. If the meaning changes, use a new predicate. Keep the previous record intact. Work on a copy if no target log was specified.

For a new record use `python record.py init BASELINE` with an unused filename. For an existing record use the trusted original as BASELINE. Write the proposal as a single JSON object in EVENT. Run `python record.py append BASELINE PATH EVENT` with a new output PATH and then `python pvp.py PATH --extends BASELINE`. Stop on any validation error. Report the ID, scope and unresolved assumptions. Registration alone supplies no evidence.
