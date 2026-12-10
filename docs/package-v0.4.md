# Optional 4n6 exchange package v1.0 (data contract 0.4.0)

This optional package profile defines a ZIP container, conventionally named `*.4n6`. Native application extensions may remain unchanged. It does not require an application to use ZIP for its own storage. The normative manifest is `schema/4n6-package.schema.json`.

```text
case.4n6 (ZIP)
├── manifest.json
├── bundle.json
├── attachments/synthetic.txt
└── manifest.sig   # optional detached signature
```

The package contains one `manifest.json` and one `bundle.json`; the latter is a v0.4 exchange bundle (which may contain older supported records). Every other file must be a declared attachment in the manifest, except the optional detached signature. Logical attachment directories such as `attachments/exhibits/`, `attachments/photographs/`, `attachments/documents/`, or `reports/` are conventions rather than requirements. Directory entries are not emitted. All filenames are relative UTF-8 POSIX paths, with no traversal, aliases, Windows-reserved names, alternate streams, absolute paths, symlinks, encryption, duplicate or unlisted entries. Paths must be safe before any extraction; consumers must also enforce destination containment, quotas, access controls, and local filesystem policy.

## Manifest

Required fields: `schemaVersion` (`0.4.0`), `packageVersion` (`1.0`), stable `packageId` UUID, UTC `createdAt`, `producer` (`name` and `version`), and `entries`. Each entry has `path`, `role` (`records` or `attachment`), uncompressed `sizeBytes`, and hex `sha256` of the exact file bytes. Exactly one `records` entry names `bundle.json`. An attachment requires a local `dataObjectId`; optional `relatedRecordIds` link additional same-case active records. Each local data object is represented by at most one attachment entry; objects may remain external byte references and need not be included. `relatedRecordIds` are not a replacement for native record associations.

When a local data object provides `sizeBytes` or a whole-object SHA-256 value, the included bytes must match. Other algorithms, segment hashes, remote bytes, and cryptographic custody attestations are not verified by this checker. A producer should retain the authoritative original file rather than reserialize bytes and reuse an old digest. The manifest inventories the bytes in the package, not every byte that ever existed in the case.

## Detached signature (optional)

`signature` describes `path` (`manifest.sig`), `algorithm` (`ed25519`, `rsa-pss-sha256`, `ecdsa-p256-sha256`), and `keyId`. The signature covers the exact UTF-8 `manifest.json` bytes, including this descriptor. The signature file itself is not in the manifest hash list, avoiding circular hashing. The signing format is raw signature bytes: Ed25519 (64 bytes), RSA-PSS with SHA-256, MGF1-SHA256 and 32-byte salt, or ECDSA P-256 SHA-256 DER-encoded signature. Producers and receivers must establish trusted public keys and key revocation policy separately. **The reference validator does not authenticate signatures.** It refuses to declare a signed package valid by default; use an independent trusted signature verifier, then explicitly allow integrity-only validation with `--allow-unverified-signature`. That switch is not an authentication result. Hash checking alone does not prove who created or altered a package.

## Validation

```bash
python tools/validate_package.py examples/artifactmatrix-v0.4-example.4n6
# adjust the uncompressed size ceiling for authorized large packages (bytes):
python tools/validate_package.py case.4n6 --max-bytes 21474836480
```

The checker never extracts files. It verifies inventory equality, path safety, regular unencrypted entries, metadata bounds, size and SHA-256, structural schema, case-scoped reference integrity (local or declared partial), taxonomy and v0.4 semantic checks, and attachment-to-record consistency. Default limits: 10 GiB uncompressed total, 100,000 entries, 64 MiB per JSON metadata file. Large deployments should apply an approved resource policy and streaming record transport; this reference checker loads metadata in memory. A valid package does not establish forensic accuracy, completeness of custody, signature trust, or authority to disclose its contents.
