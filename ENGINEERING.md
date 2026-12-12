# Engineering checks

The reference is [APP 1.1.0 at caa9b4b](https://github.com/LionSR/AgenticPublicationProtocol/tree/caa9b4bb4462c74943f58c4708c8e87f99f69ce2). APP distributes a publication and an agent. PVP distributes claims and checks. The comparison asks what a new reader can independently verify. It does not imply APP compatibility or certification.

| APP reference capability | PVP evidence | Remaining work |
| --- | --- | --- |
| Versioned protocol and repository layout | [Draft 0.1.0](PROTOCOL.md), [schema](schemas/pvp-0.1.0.schema.json), `python pvp.py --version` | Preserve existing fixtures and test migration before any incompatible version |
| Preparation and reader workflows | [Template](template/log.json), [agent guide](AGENTS.md) and two local skills | Exercise initialization, proposal, verification and reuse from a fresh checkout |
| Reproduction and validation | `python -m unittest -v` and [computed witness](examples/phase.json) | Add CI and an independent end-to-end example covering conflicts and withdrawals |
| Traceable publication manifest | `python pvp.py examples/phase.json --extends examples/phase-start.json` checks event continuity | Bind snapshots to version, digest and source revision. A baseline file alone does not prove origin |
| Agent installation and updates | [Local skill files](skills/) | Verify install and update paths in isolated Codex and Claude Code environments |
| Release preparation and review | [Contribution guidance](CONTRIBUTING.md) | Establish a reproducible release checklist and document reuse permissions when decided by the owner |

## Verification record

The initial revision `86e54a8` passed 11 unit tests. The extension reader passed all 18 tests on Python 3.12, including [seven CLI tests](test_cli.py). The phase example was open after event two and challenged after event three. The template's challenge was marked `reported_only`. No hosted CI result is implied by local tests.

The [schema checks](check_schema.py) passed with Python 3.12 and jsonschema 4.25.1. They cover the examples and template, 15 structural failures and seven structurally valid inputs that must fail replay. Existing arrays were replayed without conversion.

Next, automate the reader and schema checks on clean checkouts.
