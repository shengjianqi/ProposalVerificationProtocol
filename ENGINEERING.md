# Engineering checks

The reference is [APP 1.1.0 at caa9b4b](https://github.com/LionSR/AgenticPublicationProtocol/tree/caa9b4bb4462c74943f58c4708c8e87f99f69ce2). APP distributes a publication and an agent. PVP distributes claims and checks. The comparison asks what a new reader can independently verify. It does not imply APP compatibility or certification.

| APP reference capability | PVP evidence | Remaining work |
| --- | --- | --- |
| Versioned protocol and repository layout | [Draft 0.1.0](PROTOCOL.md), [schema](schemas/pvp-0.1.0.schema.json), `python pvp.py --version` | Preserve existing fixtures and test migration before any incompatible version |
| Preparation and reader workflows | [Template](template/log.json), [agent guide](AGENTS.md) and two local skills | Exercise initialization, proposal, verification and reuse from a fresh checkout |
| Reproduction and validation | [CI workflow](.github/workflows/check.yml), `python -m unittest -v` and [computed witness](examples/phase.json) | Independently exercise conflicts and withdrawals end to end |
| Traceable publication manifest | [Snapshot receipts](PROTOCOL.md#snapshot-receipts) bind a committed log and its replay to two digests. [Tests](test_snapshot.py) cover changes after publication | Integrate receipts into release checks. Origin and authorship require independent trust |
| Agent installation and updates | [Local skill files](skills/) | Verify install and update paths in isolated Codex and Claude Code environments |
| Release preparation and review | [Contribution guidance](CONTRIBUTING.md) | Establish a reproducible release checklist and document reuse permissions when decided by the owner |

## Verification record

The initial revision `86e54a8` passed 11 unit tests. The extension reader passed all 18 tests on Python 3.12, including [seven CLI tests](test_cli.py). The phase example was open after event two and challenged after event three. The template's challenge was marked `reported_only`. No hosted CI result is implied by local tests.

The [schema checks](check_schema.py) passed with Python 3.12 and jsonschema 4.25.1. They cover the examples and template, 15 structural failures and seven structurally valid inputs that must fail replay. Existing arrays were replayed without conversion.

The reader suite also passed locally on Python 3.14. All six check commands in the workflow passed on a clean Git export of `e4ff590` using an isolated Python 3.12 environment with the schema dependency installed. Check the [Actions runs](https://github.com/shengjianqi/ProposalVerificationProtocol/actions/workflows/check.yml) for hosted results by commit.

The [first hosted run](https://github.com/shengjianqi/ProposalVerificationProtocol/actions/runs/48969800322) passed on Linux with Python 3.9 and 3.14 and on Windows with Python 3.12. A local receipt for `examples/phase.json` at `da51e3a` reproduced the three-event trace. The reader still runs without Git. Snapshot creation, verification and their integration tests require Git.

The [first snapshot run](https://github.com/shengjianqi/ProposalVerificationProtocol/actions/runs/48970849057) exposed a Windows path mismatch in temporary checkouts. Snapshot verification now resolves the checkout root before comparing paths. A separate test rejects redirected log files on systems supporting symlinks.

Next, exercise a complete workflow from an empty log through independent reuse, including disputes and withdrawals.
