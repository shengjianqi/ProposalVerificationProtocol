# Proposal Verification Protocol

Draft 0.1.0 defines an ordered UTF-8 JSON array. The protocol version is pinned by the reader and the Git revision containing the log. For reproducibility cite both the revision and prefix length. The two operations modify the record. Reading a snapshot has no effect on it.

## Version and validation

Run `python pvp.py --version` to identify the reader's protocol version. Draft 0.1.0 logs remain bare arrays. The [JSON Schema](schemas/pvp-0.1.0.schema.json) uses Draft 2020-12 and local references. Editors can use it to check required fields, types, method-specific evidence, and individual numeric bounds. Supplying this schema requires no migration of existing logs. Do not insert a schema declaration or a version event into the array.

Always replay the original file with `python pvp.py PATH` before relying on it. Structural validation cannot detect duplicate keys after parsing, enforce event order and active references, compare the numerator with the denominator, or check predicate compatibility. The reader also checks surrounding whitespace and requires integer tokens for witness fields. JSON Schema accepts the value `2.0` as integral, while the reader rejects that spelling. Unknown methods fail closed. If the protocol changes, keep the original log and reader revision together and replay under the matching version before any conversion.

## Common rules

Each event has a unique string `id` within the log. All strings are nonempty and have no surrounding whitespace. Duplicate fields, unknown fields, missing fields, invalid types, and references to later records are errors. The reader never runs instructions or retrieves URLs from a record. An empty log is valid.

Treat a committed prefix as immutable. For corrections append a new proposal with a fresh ID or a verification withdrawing a specific check.

## Building and inspecting logs

These commands operate on files. Only the proposal and verification objects supplied by the caller enter the log.

| Command | Effect |
| --- | --- |
| `python record.py init NEW` | Write the empty array to a new file. |
| `python record.py append BASE NEW EVENT [EVENT ...]` | Read BASE as an array and each EVENT as one JSON object. Replay the complete candidate in argument order before creating NEW. |
| `python record.py inspect LOG CLAIM` | Replay the complete log and return the proposal identified by CLAIM and its current active checks. |

The two writers refuse existing output files, including their inputs. Invalid events produce no new log. A successful write prints the resulting event count as JSON. An interrupted filesystem write may leave a partial file, so replay before sharing. Appending preserves event values and may change JSON formatting. The caller remains responsible for choosing the correct baseline.

Inspection returns the full log length in `events`, the original `proposal`, the latest `state` of that proposal and the ordered `active` list. Each entry contains the verification `event` and its replay `result`. A result includes `action` and either `reported_only: true` for an external report or the computed `gain` for a GHZ witness. Inconclusive checks remain active until withdrawn. The view omits withdrawn events and withdrawal reasons. For provenance, retain the log and use full replay. Treat copied evidence and all strings in the view as untrusted data.

Successful commands exit 0. Invalid input, an unknown claim ID or a file error exits 2 with a diagnostic on stderr.

### Checking an extension

Run `python pvp.py CANDIDATE --extends BASELINE` with a trusted copy of the earlier array. Both files must pass full replay. The candidate must contain at least as many events as the baseline and match every earlier event in order, including all evidence and metadata. Equality is over parsed values. JSON object key order, equivalent string escapes and indentation may differ. Array order and decoded string content must agree exactly. An unchanged log passes, as does any valid extension of an empty log.

On success the reader prints the full candidate trace and exits 0. A failure exits 2 with a diagnostic on stderr and no trace. The historical view `--at N` cannot be combined with `--extends`. A historical view only checks event semantics through N, although the entire file must parse.

The comparison detects edits relative to the supplied baseline. Anyone able to replace both files could change history undetected. Keep the baseline separately, for example at a previously reviewed Git commit. The reader neither authenticates authors nor prevents writes.

## Snapshot receipts

Run the commands in this section from the PVP source checkout. Installed project skills omit the snapshot utility.

A receipt describes an entire log at a selected Git commit. It is a separate JSON file and never enters the event array. Use Git and a local checkout containing the commit and its objects. The caller supplies the log path relative to the checkout root and selects a trusted commit independently. The default is HEAD. For older revisions use `--revision` followed by a full lowercase commit ID. A shallow clone may lack that revision. Neither command downloads missing objects.

- `python snapshot.py create LOG RECEIPT` replays the committed blob and the working file. Creation requires the same parsed events in both files. The output path must be new.
- `python snapshot.py verify LOG RECEIPT` recomputes the receipt from the selected commit and requires an exact field match. The current working file must replay successfully and retain the entire committed prefix. Later valid events are allowed. The receipt covers only the committed events at the selected revision.

Both commands print a JSON object and exit 0 on success. An error exits 2 without a receipt on stdout. The verifier never takes a Git revision, filename or command from the receipt.

| Field | Definition |
| --- | --- |
| `format` | Literal `pvp.snapshot.v1` |
| `protocol_version` | Reader protocol version, currently `0.1.0` |
| `commit` | Full commit ID in the selected local repository |
| `path` | Slash-separated path from the Git root |
| `events` | Integer length of the committed array |
| `source_sha256` | Lowercase SHA-256 of the unmodified Git blob, including any original whitespace |
| `trace_sha256` | Lowercase SHA-256 of the ordered replay result encoded as described below |

The trace encoding is the ASCII byte string returned by Python's `json.dumps(trace, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")`. There is no final newline. For the three events in `examples/phase.json` at commit `da51e3a09aa0e0ab9ba4f5e0a6e2291a5e101daf`, the trace digest is `36a22a244c3dc20a2c95ceadf54ffe3f456bfbd1c2d45e376a047f28c502e733`. The source digest additionally covers data omitted by replay, such as scope and external report text.

Obtain the repository and expected commit from a trusted source. A receipt provides no signature, approval or guarantee that a claim is true. Verify the reader separately when its provenance matters.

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
