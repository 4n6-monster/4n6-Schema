# 4n6Schema v0.1.0 — Initial public draft

**One Schema. Every Evidence Workflow.**

This is the initial candidate publication of an independent, Apache-2.0-licensed
forensic interoperability schema. Its purpose is to connect evidence collection,
case management, forensic examination, findings, and report writing across tools.

Included in this initial release:
- 17 JSON Schema record types (Draft 2020-12).
- A self-contained bundle contract, single-record contract, JSONL and CSV examples.
- 22 linked fictional demo records covering acquisition through reporting.
- Validation tool with optional in-bundle ID/type/case checks.
- CSV staging exporter, SQL Server ingestion starter, SharePoint mapping proposals.
- 16 offline regression tests and GitHub Actions CI.
- Documentation for .NET, PowerShell, governance, security, and planned CASE/UCO adapters.

**Known constraints:** Not an official standard, not CASE/UCO conformant, not a production
case database, not an authorization or provenance cryptographic system. Never upload real
case material in a public issue or example.

Suggested GitHub release tag: `v0.1.0` (mark as **pre-release**).
