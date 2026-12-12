# Candidate verification

Run these checks only on a reviewed checkout. The test suite executes project code. The checker uses local Git objects and Python, makes no release, and requires no GitHub credentials. It never chooses a revision from a log or receipt.

## Check the candidate

1. Start in a clean Git checkout of the intended revision. Compare `git rev-parse HEAD` with the full commit ID obtained independently. Review the changes, tracked file list and any new example data. Keep private inputs and credentials out of the repository.
2. For the full check use Python 3.12 with the development dependency `jsonschema==4.25.1` already installed in an isolated environment. Run `python check_release.py --schema --revision FULL_ID`, replacing `FULL_ID` with the independently reviewed full lowercase commit ID. A mismatch stops the check before cloning or running the candidate tests. With only the standard library and Git, omit `--schema` and expect `schema_tests` to be null.
3. Inspect the JSON on stdout and test diagnostics on stderr. Save any output outside the checkout. Exit code 2 indicates a failed check. A successful run records the commit, tree, protocol version, runtime, test counts and skips, three snapshot receipts and synthetic policy scores.
4. Confirm that the commit still matches the intended revision. Inspect skipped tests and check the [hosted jobs](https://github.com/shengjianqi/ProposalVerificationProtocol/actions/workflows/check.yml) at that exact commit. The full schema and candidate checks run on the Windows Python 3.12 job. Both Linux jobs also run the reader and unit tests.

The optional `--revision` checks the current HEAD. It never switches the source to a different version. Without this option the checker uses the current clean HEAD. CI supplies the commit selected for the workflow run. Matching a commit cannot authenticate the source of the expected ID or the checker itself.

The checker rejects a dirty source, including untracked files visible to Git. It creates a temporary local clone without hard links, checks out the selected commit, runs the suites and checks for changes again. The unit tests include installed skill commands in disposable projects, standalone ASDN sessions, revisions and PVP mapping. The checker separately exercises the example CLIs and verifies receipts against committed blobs. It pins both the original phase file digest and the ordered trace digest to guard against silent changes. An intentional change to those fixtures requires a compatibility review.

The candidate also creates and checks the [five-reading example](asdn/README.md#reproduce-the-complete-example) in a temporary directory. It requires the expected measurement sequence, cost and reported challenge. For an inspectable copy, [create and verify a workflow receipt](asdn/README.md#verify-the-example-at-a-reviewed-commit) using an independently reviewed commit ID and output paths outside the checkout.

The checker pins the complete example summary from [1bd3e59](https://github.com/shengjianqi/ProposalVerificationProtocol/commit/1bd3e59adcf13abd99eeeef399004f1a0366cbac) and independently hashes the nine generated JSON files. It uses sorted keys, compact separators, ASCII escapes and no trailing newline. This catches coordinated changes to the generator and replay logic even when both produce the same new result. If the check fails, compare the affected inputs and outputs with the pinned revision before considering any change to the compatibility baseline.

## Validate skill metadata

The [Agent Skills specification](https://agentskills.io/specification) recommends a [reference library](https://github.com/agentskills/agentskills/tree/83021e2be457a9b6679148719c1f6074f0ad975e/skills-ref) for checking skill metadata. The Windows CI job runs this separate development check in a temporary environment. To repeat it locally with Git and uv, review the pinned dependency first. The first run needs network access unless the dependencies are already cached.

```sh
uv run --isolated --python 3.12 --with "skills-ref @ git+https://github.com/agentskills/agentskills.git@83021e2be457a9b6679148719c1f6074f0ad975e#subdirectory=skills-ref" python -B check_skills.py -v
```

The checks compare the source names and descriptions with those after installation and update in disposable Codex and Claude Code projects. They also require rejection of a missing description and a mismatched folder name. This tests metadata only. The installer and standard unit tests run offline without the library.

## Check Codex discovery

With Git and a trusted native Codex CLI on PATH, optionally run `python check_codex.py`. This starts the local [Codex app server](https://developers.openai.com/codex/app-server/) over standard input and output. It creates a temporary Git project and separate home directories, omits account variables, and points proxy variables at a closed loopback address. These settings provide no network sandbox. Use a network-isolated environment if required. The probe only initializes the connection and lists skills. It sends no prompt and starts no model turn.

Check the CLI version and four JSON lists. Expect empty lists before installation and after removal, and both PVP names after installation and update. Each refresh checks the project, paths, repository scope, enabled flags and nonempty descriptions. A missing host or failed check exits with code 2. The standard candidate check uses fixtures and never starts Codex.

## Review before any public release

- Compare the protocol version, schema, reader and migration notes. Retain the earlier logs and test their replay. Check the [engineering comparison](ENGINEERING.md) for outstanding gaps.
- Repeat the [quick start](README.md#try-the-counterexample) and [ASDN session](asdn/README.md#record-and-replay-a-synthetic-session) as a new user. Check host-specific skill discovery separately when claiming support in a live agent session.
- Review provenance, redistribution permissions, known limitations and release notes with the project owner. No license or owner approval is inferred from a public checkout.

A successful report records local observations. It cannot certify a scientific result, host discovery, repository ownership, remote CI status or permission to publish. This procedure does not create tags, upload assets, sign artifacts or grant reuse rights.
