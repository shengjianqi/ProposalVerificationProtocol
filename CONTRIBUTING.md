# Contributing

Start with the smallest claim or example that reveals a limitation. Describe the expected outcome, scope, and a case the change should reject. Use synthetic or redistributable data.

For a new verification method, document its predicate and evidence fields in PROTOCOL.md. Add deterministic tests for success, inconclusive evidence, and invalid input. Never run arbitrary code from an event. Keep the default reader offline and dependency-free. Run `python -m unittest -v` and the two example commands in README.md before requesting review.
