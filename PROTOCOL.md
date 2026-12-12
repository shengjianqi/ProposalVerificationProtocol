# Proposal Verification Protocol

Draft 0.1.0 defines an ordered UTF-8 JSON array. The protocol version is pinned by the reader and the Git revision containing the log. For reproducibility cite both the revision and prefix length. The two operations modify the record. Reading a snapshot has no effect on it.

## Common rules

Each event has a unique string `id` within the log. All strings are nonempty and have no surrounding whitespace. Duplicate fields, unknown fields, missing fields, invalid types, and references to later records are errors. The reader never runs instructions or retrieves URLs from a record. An empty log is valid.

Treat a committed prefix as immutable. For corrections append a new proposal with a fresh ID or a verification withdrawing a specific check. A Git diff can reveal prefix edits. The program does not enforce append-only storage.

## Propose

Supply exactly `op` set to `propose`, `id`, `predicate`, `scope`, and `challenge` as strings. The predicate identifies a proposition. Scope describes assumptions, units, resources and quantifiers. Challenge describes evidence that could undermine it. For a built-in predicate, its registered meaning controls. The scope and challenge are explanatory metadata and cannot redefine the predicate. Use a different identifier for a different proposition.

## Verify

Supply exactly `op` set to `verify`, `id`, `target` naming an earlier proposal, `method`, and an `evidence` object.

| Method | Required evidence fields | Semantics |
| --- | --- | --- |
| `report` | `outcome`, `source`, `observation` | Record the stated outcome of support, challenge or inconclusive as a string. Mark it reported only. |
| `ghz.witness.v1` | `N`, `numerator`, `denominator` | Calculate the exact gain for a rational coherence. |
| `withdraw` | `check`, `reason` | Disable an active verification of the same target. Keep the history. |

Withdrawal is itself a verification event. It cannot be withdrawn. Reinstating evidence takes a new check. No permission layer exists in this single-editor profile.

## Phase estimation

The predicate `ghz.uniform_gain.v1` asserts that for every integer N ≥ 2 and coherence 0 < v ≤ 1 the gain G = N v^(2N−2) exceeds one. Each probe acquires the same phase with independent dephasing. Compare an N-probe GHZ block and N equatorial single probes at equal probe count, with ideal preparation and local quadrature parity measurements. The block fringe contrast is v^N and the phase multiplier is N. At quadrature the two probabilities are 1/2 with derivative magnitudes N v^N / 2. Summing squared derivatives divided by probabilities gives N² v^(2N). The independent probes give N v².

The checker accepts integers 2 ≤ N ≤ 64 and 0 < numerator ≤ denominator ≤ 10^9. These are implementation limits on witnesses. If G ≤ 1, return `challenge`. Otherwise return `inconclusive`. A finite collection of favorable points cannot prove this universal claim. The check tests the formula and leaves the physical assumptions unverified.

## Replay

Process the selected prefix in order. Show the affected claim's status and active check IDs after every event. Separate the presence of active support from that of active challenges.

| Support | Challenge | State |
| --- | --- | --- |
| absent | absent | open |
| present | absent | supported |
| absent | present | challenged |
| present | present | disputed |

Inconclusive checks affect neither flag. This view includes external reports. Do not interpret it as a probability, decision to rely, or vote count. A client that needs stronger evidence must inspect the methods, trust assumptions and shared dependencies. Invalid records produce exit code 2. See [the example](examples/phase.json) and [tests](test_pvp.py).
