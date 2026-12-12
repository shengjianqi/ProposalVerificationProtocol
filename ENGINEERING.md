# Engineering checks

The reference is [APP 1.1.0 at caa9b4b](https://github.com/LionSR/AgenticPublicationProtocol/tree/caa9b4bb4462c74943f58c4708c8e87f99f69ce2). APP distributes a publication and an agent. PVP distributes claims and checks. The comparison asks what a new reader can independently verify. It does not imply APP compatibility or certification.

| APP reference capability | PVP evidence | Remaining work |
| --- | --- | --- |
| Versioned protocol and repository layout | [Draft 0.1.0](PROTOCOL.md), [schema](schemas/pvp-0.1.0.schema.json), `python pvp.py --version` | Preserve existing fixtures and test migration before any incompatible version |
| Preparation and reader workflows | [Record builder and inspector](record.py), [template](template/log.json), [worked example](README.md#build-a-record-from-scratch) and [installed workflow tests](test_manage_skill.py) | Verify invocation by actual host sessions |
| Reproduction and validation | [CI workflow](.github/workflows/check.yml), [computed witness](examples/phase.json), [dispute and withdrawal tests](test_record.py) and [complete ASDN example](asdn/README.md#reproduce-the-complete-example) | Repeat the documented commands against the final release candidate |
| Traceable publication manifest | [Snapshot receipts](PROTOCOL.md#snapshot-receipts) bind a committed log and its replay to two digests. The [workflow receipt](asdn/README.md#verify-the-example-at-a-reviewed-commit) binds nine generated files to a reviewed commit and Git tree | Origin, authorship and release approval require independent evidence |
| Agent installation and updates | [Offline project installer](README.md#install-project-skills) for Codex and Claude Code with checksum verification and removal. [Codex discovery probe](check_codex.py) | APP uses plugin marketplaces. PVP distributes project directories. Claude Code discovery remains unverified |
| Release preparation and review | [Checklist](RELEASE.md), [offline candidate checker](check_release.py) and [failure cases](test_release.py) | Document reuse permissions when decided by the owner. No tagged release is implied |

## Verification record

The initial revision `86e54a8` passed 11 unit tests. The extension reader passed all 18 tests on Python 3.12, including [seven CLI tests](test_cli.py). The phase example was open after event two and challenged after event three. The template's challenge was marked `reported_only`. No hosted CI result is implied by local tests.

The [schema checks](check_schema.py) passed with Python 3.12 and jsonschema 4.25.1. They cover the examples and template, 15 structural failures and seven structurally valid inputs that must fail replay. Existing arrays were replayed without conversion.

The reader suite also passed locally on Python 3.14. All six check commands in the workflow passed on a clean Git export of `e4ff590` using an isolated Python 3.12 environment with the schema dependency installed. Check the [Actions runs](https://github.com/shengjianqi/ProposalVerificationProtocol/actions/workflows/check.yml) for hosted results by commit.

The [first hosted run](https://github.com/shengjianqi/ProposalVerificationProtocol/actions/runs/48969800322) passed on Linux with Python 3.9 and 3.14 and on Windows with Python 3.12. A local receipt for `examples/phase.json` at `da51e3a` reproduced the three-event trace. The reader still runs without Git. Snapshot creation, verification and their integration tests require Git.

The [first snapshot run](https://github.com/shengjianqi/ProposalVerificationProtocol/actions/runs/48970849057) exposed a Windows path mismatch in temporary checkouts. Snapshot verification now resolves the checkout root before comparing paths. A separate test rejects redirected log files on systems supporting symlinks.

The [snapshot rerun](https://github.com/shengjianqi/ProposalVerificationProtocol/actions/runs/48970964200) passed all three jobs. The record builder was then tested in a clean export. All 11 reader and builder commands in the quick start completed. The averages example progressed from open to supported, disputed and challenged. Its remaining evidence was labeled as a report. Local Python 3.12 ran 29 tests with one symlink test skipped for lack of OS privileges. The three schema checks passed.

## Experimental model selection

The optional [ASDN prototype](asdn/) uses competing binary forecasts to choose measurements. Five [tests](test_asdn.py) cover adaptive selection, cost, frozen predictions, indistinguishable models, impossible observations and invalid menus. The synthetic run selected X and then Y. The local suite ran 34 tests with one Windows symlink test skipped. The three schema checks passed. These tests do not establish scientific discovery or a performance advantage.

The [policy benchmark](asdn/README.md#what-if-all-three-models-make-the-same-mistake) compares four strategies at equal budgets. Run `python -m asdn.compare --budget 6`. Seven [comparison tests](test_compare.py) include independent probability calculations and a regression check of every published fraction. The local suite ran 41 tests on Python 3.12 with one symlink check skipped for lack of privileges. All three schema checks passed.

The [session example](asdn/README.md#record-and-replay-a-synthetic-session) ran in a temporary directory containing only the ASDN package with Python 3.12 and site initialization disabled. Both branches after X and Y matched the expected outcomes on Z. Seven [session tests](test_session.py) exercise forecast freezing, replay, prefix comparison, input validation and stop conditions. The full local suite ran 48 tests with one Windows symlink skip. The three schema checks passed. A trusted prefix can expose a rewritten history, but it cannot establish whether the observations were independent.

The optional [ASDN adapter](asdn/README.md#map-one-transition-to-pvp) maps an immediate session extension to an existing PVP proposal and external report format. Seven [mapping tests](test_bridge.py) cover zero and nonzero probability, inactive models, edited histories, replay, disputes, withdrawals and the command line. The reader, event schema and committed log prefixes remain unchanged. An adapter check can match the evidence to the supplied runs but cannot establish their origin.

The [revision example](asdn/README.md#test-replacement-models-on-fresh-observations) generates two new forecasts per active model after a zero-probability response. Eight [revision tests](test_revise.py) include both possible fresh responses, immutable parent forecasts, cross-session ID reuse, changed budgets, inactive models and the original adapter digest. The rule tests one change at a time and assumes fresh observations. It cannot infer the cause of a discrepancy.

Nine [installer tests](test_manage_skill.py) exercise project-local installation in both directory layouts, isolated proposal and verification workflows, protocol command paths, invalid source descriptions, version drift, rollback, removal, local changes and redirected paths where supported. Two [reference checks](RELEASE.md#validate-skill-metadata) validate both source skills and compare their metadata after installation and update in each layout. Neither host is launched. The pinned APP installation guide also covers marketplace registration and activation inside each host.

The [candidate checker](RELEASE.md) can require a caller-supplied commit before cloning. It tests a fresh local checkout, verifies committed receipts and compares the original phase file and replay digests. Seven [tests](test_release.py) cover a pinned detached shallow checkout, mismatched IDs, stale CLI input, untracked and staged changes, source edits during validation, altered compatibility fields and empty test discovery. Owner decisions about reuse permissions remain open.

On Windows, Codex CLI 0.177.1 listed neither PVP skill in a fresh project, both as enabled at repository scope after installation and update, and neither after removal. All four listings used the same local server with forced refresh. The [fixture tests](test_codex.py) run without a CLI. Repeat the [optional live probe](RELEASE.md#check-codex-discovery) separately for other versions. Discovery alone says nothing about model behavior.

The [repeated-reading check](asdn/README.md#how-much-do-repeated-readings-tell-us) rescores a validated session under three assumptions about copied responses. Six [tests](test_dependence.py) cover exact likelihoods, next choices, conflicts, schedules, altered histories and CLI use with the ASDN package alone. The calculation preserves the source session. It cannot authenticate data provenance.

The [workflow tests](test_workflow.py) compare all seven synthetic snapshots byte for byte between the standalone run and the run with optional PVP evidence. They also exercise the reader and adapter separately and reject a different final reading even when its revision replays consistently. The packaged example checks reproducibility under a fixed table and synthetic response sequence.

The [workflow receipt tests](test_workflow_receipt.py) create a temporary Git repository and reproduce a reviewed commit in another checkout. They cover a separately supplied folder, changed evidence, duplicate fields, wrong revisions, local edits and refusal to overwrite a file. A receipt records a reproducible computation without signing or releasing anything.

The [tradeoff benchmark](asdn/README.md#can-detection-improve-at-the-same-error) computes the best detection at each baseline error cap for the fixed synthetic menu. Five [frontier tests](test_frontier.py) rescore every returned tree through eight trials, independently optimize each supporting line through six trials, and check interpolation, limits and the command line. The existing policy scores and session format are unchanged.

The [tree session](asdn/README.md#follow-a-decision-tree-one-reading-at-a-time) freezes one benchmark vertex before the first bit. Five [integration tests](test_frontier_session.py) cover all branches through three trials, changes to unused branches, prefix checks, standalone commands, dependence scoring, PVP reports and revision after a conflict. A stored tree can be checked against the benchmark. The session cannot authenticate its observations.
