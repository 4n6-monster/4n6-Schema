# CASE/UCO interoperability plan

[CASE](https://caseontology.org/) (Cyber-investigation Analysis Standard Expression), built
on the Unified Cyber Ontology (UCO), provides an established ontology and JSON-LD
representation for investigative and forensic information exchange.

4n6Schema is **not an implementation of the CASE/UCO ontology**. Its primary purpose is
simple operational interchange between evidence tracking, examination, and reporting
applications. Do not treat similarly named terms as identical without mapping semantics.

## Proposed adapter coverage

| 4n6Schema concept | Tentative CASE/UCO mapping approach | Status |
| --- | --- | --- |
| `case` | Investigation scope / CASE investigation facets | Research required |
| `evidence`, `data_object` | Evidence and observable-object concepts | Research required |
| `acquisition`, `processing_run` | Forensic actions and provenance relationships | Research required |
| `hash_verification` | Hash facets plus separately documented verification action | Research required |
| `artifact` | UCO observable with source-specific facet(s) | Research required |
| `finding`, `citation`, `report` | Investigation results/claims and relationships | Research required |
| `custody_event`, `workflow_event` | Action/role/provenance representation | Research required |

**No mappings in this table are validated or conformance claims.** An implementer should
use current CASE/UCO ontology definitions, context files, validator rules, and examples
as the source of truth, not this preliminary mapping table.

## Suggested milestones

1. Pick an explicit CASE/UCO version and pin it in the adapter.
2. Create fictional bidirectional fixture pairs (`4n6Schema JSON` ↔ `CASE JSON-LD`).
3. Document semantic information that cannot round-trip losslessly.
4. Validate mapped JSON-LD with official CASE tooling.
5. Publish the adapter as a separately versioned component.

Resources:
- https://caseontology.org/
- https://caseontology.org/resources/faq.html
- https://github.com/casework/CASE

## v0.2.0 normalized artifact fields (proposals only)

The v0.2.0 `file`, `email`, `message`, `browser`, `location`, `call`, `contact`,
`media`, `system`, and `network` facets provide common local field meanings but
**do not** implement CASE/UCO JSON-LD exports. A future adapter must map the
source data object, source locator, parser/processing action and artifact values
together, validate against a pinned official CASE/UCO release, and document
which fields do not round-trip without loss. Do not assume that field names with
similar English meanings have identical ontology semantics.
