# Contributing to 4n6Schema

Thank you for improving forensic interoperability. This project is an early draft; compatibility
and clarity matter more than the number of fields.

## Ways to contribute

- Report ambiguities or validator defects using the GitHub issue templates.
- Propose missing forensic entities, fields, code lists, or export profiles.
- Write *fictional* example data and tests for real-world classes of workflows.
- Discuss how other forensic tools can import/export without private API dependencies.

## Schema proposal checklist

1. Describe the use case and why an existing record or `extensions` cannot represent it.
2. Give field name, type, required/optional status, cardinality, and semantics.
3. Explain how it affects Shadow Matrix, Artifact Matrix, and at least one neutral consumer.
4. Address provenance, privacy/sensitivity, chain of custody, and backward compatibility.
5. Add/modify schema rules, field catalog, example JSON, validator tests, and documentation.
6. State whether it impacts a CASE/UCO mapping or other standards alignment.

## Validate locally

```bash
python -m pip install -r requirements-dev.txt
python tools/validate.py examples/demo-bundle.json --check-references
python tools/validate.py examples/demo-records.jsonl --check-references
python tools/validate.py examples/artifact-taxonomy-bundle.json --check-references
python tools/field_types.py check
python tools/artifact_taxonomy.py check
python tools/reference_docs.py check
python -m unittest discover -s tests -v
```

## Rules

- Never submit live case data, evidence files, suspect names, identifiers, tokens, or warrants.
- Use fictional UUIDs, dates, hashes, and non-routable demonstrative paths.
- Avoid breaking existing field meaning without explicitly proposing a versioned change.
- Treat records representing history as append-only at the implementation layer.
- A schema addition is not sufficient unless it is validated with corresponding test data.

By submitting contributions, you agree they may be distributed under Apache-2.0.
Maintainers may defer proposals until compatibility, impact, and governance are discussed.
