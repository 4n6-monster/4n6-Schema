> **Current release:** See [Publishing v0.3.0](publishing-v0.3.md). The commands below document the original v0.2.0 release and are retained for historical context.

# Publish this export to GitHub

The package is a complete **repository folder**. It does not create a remote GitHub
repository and does not include a `.git` history. You retain control of publication.

## Option A — GitHub web upload

1. Create an empty GitHub repository named **`4n6-schema`** under your account or organization.
2. Set visibility to **Public** if you want an open community specification.
3. Do not auto-create a README/license/gitignore; this package already includes them.
4. Extract the ZIP and upload **the contents inside** the `4n6-schema` folder to the repository root.
5. Confirm `.github/workflows/validate.yml` is included (web uploads may omit hidden folders).
6. Review the GitHub Actions workflow status, README, and uploaded example files.
7. Tag the validated commit `v0.2.0` and create a GitHub Release marked **pre-release**.

## Option B — Terminal / Visual Studio Code / Git Bash

After extracting the ZIP:

```bash
cd 4n6-schema
python -m pip install -r requirements-dev.txt
python tools/validate.py examples/artifact-taxonomy-bundle.json --check-references
python tools/field_types.py check
python tools/artifact_taxonomy.py check
python tools/reference_docs.py check
python -m unittest discover -s tests -v

git init -b main
git add .
git commit -m "Initial 4n6Schema v0.2.0 artifact taxonomy"
git remote add origin https://github.com/YOUR-OWNER/4n6-schema.git
git push -u origin main

git tag -a v0.2.0 -m "4n6Schema v0.2.0 artifact taxonomy"
git push origin v0.2.0
```

Replace `YOUR-OWNER` with your actual GitHub user/organization and create the empty
repository first. Authentication uses normal GitHub credentials / a configured credential
manager; never paste personal access tokens into scripts or commit them to the repo.

## After initial publication

- Enable **branch protection** requiring the schema validation workflow to pass.
- Enable GitHub's private vulnerability reporting if supported.
- Add repository topics: `digital-forensics`, `dfir`, `evidence-management`, `json-schema`,
  `forensic-artifacts`, `interoperability`, `chain-of-custody`.
- Add a short repository description:
  **Open JSON Schema for digital forensic evidence, case workflows, artifacts, and reporting.**
- Publish contribution expectations and invite interoperability test cases using only
  fabricated data.
- Before first production use, carry out a legal/privacy/security review.

## Prior release history (v0.1.0 → v0.1.1)

After publishing the initial `v0.1.0` draft, commit the typed registry and derived artifacts, then tag `v0.1.1`. The accepted JSON `schemaVersion` remains `0.1.0` because this is an annotation-only release. Run `python tools/field_types.py check` and all regression tests before pushing the tag.


## v0.2.0 release from an existing checkout

Update your working tree with this repository export, inspect changes, run:

```bash
python -m pip install -r requirements-dev.txt
python tools/field_types.py check
python tools/artifact_taxonomy.py check
python tools/reference_docs.py check
python tools/validate.py examples/artifact-taxonomy-bundle.json --check-references
python -m unittest discover -s tests -v
git add .
git commit -m "Add normalized forensic artifact taxonomy v0.2.0"
git tag -a v0.2.0 -m "4n6Schema v0.2.0 artifact taxonomy"
git push origin main
git push origin v0.2.0
```

Mark the release **pre-release** on GitHub. Do not force-push over an existing
`v0.2.0` tag. When replacing a repository's files, review local modifications
instead of overwriting uncommitted work.
