# Publishing v0.4.0 to the existing GitHub repository

This archive is a complete source tree, not a Git history. Extract into a temporary folder and review the diff against your existing checkout of `4n6-monster/4n6-Schema`; retain its `.git` directory and repository settings. Copy the extracted **contents**, including `.github` and `.gitignore`, to the checkout (not a nested folder). Do not overwrite existing tags. No GitHub push or NuGet publication has been performed.

```bash
git status
python -m pip install -r requirements-dev.txt
python tools/validate.py examples/demo-bundle.json examples/artifact-taxonomy-bundle.json examples/shadowmatrix-v0.3-bundle.json examples/artifactmatrix-v0.4-bundle.json examples/artifactmatrix-v0.4-partial.json --check-references
python tools/validate_package.py examples/artifactmatrix-v0.4-example.4n6
python tools/field_types.py check
python tools/artifact_taxonomy.py check
python tools/reference_docs.py check
python tools/generate_dotnet.py check
python tools/check_extension_registry.py
python -m unittest discover -s tests -v
```

Create a release branch, open a pull request, review the Python and .NET CI jobs (including .NET round-trip validation), and merge only after successful checks. Tag the validated commit on the default branch:

```bash
git checkout main
git pull --ff-only origin main
git tag -a v0.4.0 -m "4n6Schema v0.4.0: examination and exchange"
git push origin v0.4.0
```

Create a GitHub Release for that tag, mark it **pre-release**, and use [release notes](RELEASE_NOTES_v0.4.0.md). Publish the complete source archive if desired. The optional `4n6Schema.Core` NuGet preview (`0.4.0-preview.1`) is separately packable from the .NET job; review the resulting package and its CI results before independently publishing to a NuGet feed. Do not claim production readiness or conformance until deployment review is complete.
