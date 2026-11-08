# Elasticsearch search-projection mappings

Files in `record-types/` are generated mapping **objects**, one for each of the 17 record types. They are not independent normative evidence formats.

**Why separate indexes?** A field such as `scope` can have different legitimate meanings and indexing requirements in different record types. Combining all records into an unnamespaced Elasticsearch index would cause mapping conflicts or force loss of appropriate indexing semantics.

To create an index for `evidence`, wrap the contents of `record-types/evidence.mapping.json` under the `mappings` key of an Elasticsearch index-creation request. Keep validated original JSON in authoritative storage; search indexes are derived projections that may be rebuilt.

Update with `python tools/field_types.py generate`, then run `python tools/field_types.py check`.

**Limitations:** No live Elasticsearch smoke test is included. Mapping compatibility with your exact Elasticsearch/OpenSearch version must be verified by the deploying system. These files make no claim of compliance with Elastic Common Schema (ECS).
