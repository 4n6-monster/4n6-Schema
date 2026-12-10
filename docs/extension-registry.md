# Extension registry

`schema/4n6-extension-registry.json` is an informational, opt-in namespace registry. An empty registry is intentional: no application owner has submitted and approved a concrete extension contract in this release. Unknown namespaced keys remain valid; registration is not an endorsement or validation of forensic claims.

To register an extension, submit a PR adding an entry to `namespaces` with `namespace` (reverse-DNS prefix controlled by the publisher), `owner`, `description`, `documentation` (public URL or repository-relative path), `version`, and optional `schemaUri` and `recordTypes`. Document exact field keys, types, version compatibility, sensitivity, and examples. Namespace claims should be reviewed for conflicts. Never register secrets or real evidence. Core consumers must preserve unknown extension values when round-tripping and may ignore their semantics. Extension fields must not override native fields. Application UI state, layout and migration machinery belong in extensions or separate application files, not the core standard.

Registry entries are checked against `schema/4n6-extension-registry.schema.json` with `python tools/check_extension_registry.py`. The checker detects overlapping namespace prefixes and invalid record type names. The registry itself does not verify ownership; maintainer review is required.
