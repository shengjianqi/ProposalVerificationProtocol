# Contributing

Start with the smallest claim or example that reveals a limitation. Describe the expected outcome, scope, and a case the change should reject. Use synthetic or redistributable data.

For a new verification method, document its predicate and evidence fields in PROTOCOL.md. Add deterministic tests for success, inconclusive evidence, and invalid input. Never run arbitrary code from an event. Keep the default reader offline and dependency-free. Run `python -m unittest -v` and the two example commands in README.md before requesting review.

## Schema checks

Keep the [versioned schema](schemas/pvp-0.1.0.schema.json), reader and fixtures consistent. For schema development only, run the following commands in an isolated Python 3.12 environment.

```sh
python -m pip install jsonschema==4.25.1
python check_schema.py -v
```

The contract tests check the schema itself, valid examples, malformed structures and records that require semantic rejection at replay. Preserve these distinctions when adding new tests. A future incompatible wire format needs a new version, a separate schema and explicit migration tests against the original fixtures.
