# Publishing v0.3.0 (GitHub)

1. Review diff against a checked-out v0.2.0 source. **Do not overwrite the existing v0.2.0 git tag.**
2. Run the validation suite:

```sh
python -m pip install -r requirements-dev.txt
python tools/validate.py examples/demo-bundle.json examples/artifact-taxonomy-bundle.json examples/shadowmatrix-v0.3-bundle.json --check-references
python tools/field_types.py check
python tools/artifact_taxonomy.py check
python tools/reference_docs.py check
python -m unittest discover -s tests -v
```

3. Inspect `docs/shadowmatrix-v0.3.md`, release notes, and `docs/shadowmatrix-migration-v0.3.csv`.
4. Commit the release on `main`, then tag the **validated commit** with `v0.3.0` and mark it prerelease.

```sh
git add .
git commit -m "Release 4n6Schema v0.3.0: Shadow Matrix interoperability"
git tag -a v0.3.0 -m "4n6Schema v0.3.0"
git push origin main
git push origin v0.3.0
```

Published v0.2.0 consumers **must** be upgraded or mapped to the older schema before ingesting v0.3.0 records. No GitHub upload has been performed by this package.
