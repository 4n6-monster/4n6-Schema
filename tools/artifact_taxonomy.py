#!/usr/bin/env python3
"""Check the v0.2 artifact taxonomy, display categories, and export its typed fields.

The artifact payload is structurally validated using JSON Schema. This module adds
cross-field semantic checks that JSON Schema cannot express simply.
"""
from __future__ import annotations
import argparse
import csv
import io
import json
from pathlib import Path
if __package__:
    from tools.field_types import ROOT, load_schema, make_catalog
else:
    from field_types import ROOT, load_schema, make_catalog

TAXONOMY_FILE = ROOT / "schema" / "4n6-artifact-taxonomy.json"
CATALOG_FILE = ROOT / "docs" / "artifact-field-catalog.csv"


def read_taxonomy():
    return json.loads(TAXONOMY_FILE.read_text(encoding="utf-8"))


def validate_registry() -> list[str]:
    errors = []
    reg=read_taxonomy()
    schema=load_schema()
    art=schema["$defs"]["artifact"]
    categories=reg["categories"]
    names=[c["id"] for c in categories]
    subtypes=[s["id"] for c in categories for s in c["subtypes"]]
    if len(names)!=len(set(names)) or len(subtypes)!=len(set(subtypes)):
        errors.append("Duplicate category or subtype")
    if art["properties"]["artifactCategory"].get("enum")!=names:
        errors.append("Taxonomy category registry differs from normative schema")
    if art["properties"]["artifactSubtype"].get("enum")!=subtypes:
        errors.append("Taxonomy subtype registry differs from normative schema")
    for cat in categories:
        category=cat["id"]
        if cat["facet"] != "artifact." + category or category not in art["properties"]:
            errors.append(f"Missing canonical artifact facet: {category}")
        if not all(v["id"].startswith(category+".") for v in cat["subtypes"]):
            errors.append(f"Misclassified subtype in {category}")
    if reg["sourceSchemaId"] != schema["$id"]:
        errors.append("Taxonomy sourceSchemaId differs from normative schema")
    return errors


def validate_taxonomy_records(records: list[dict]) -> list[str]:
    errors=[]
    mapping={c['id']:{s['id'] for s in c['subtypes']} for c in read_taxonomy()['categories']}
    for record in records:
        if record.get('recordType')!='artifact':continue
        rid=record.get('id','unknown')
        category=record.get('artifactCategory')
        subtype=record.get('artifactSubtype')
        if record.get('schemaVersion') in ('0.2.0','0.3.0','0.4.0') and (not category or not subtype):
            errors.append(f'{rid}: v0.2+ artifact must have artifactCategory and artifactSubtype')
        if category:
            if category not in mapping or subtype not in mapping[category]:
                errors.append(f'{rid}: artifact subtype {subtype!r} does not belong to {category!r}')
            if category not in record:
                errors.append(f'{rid}: missing canonical {category} facet')
        loc=record.get('location') or {}
        pt=loc.get('geo')
        if pt is not None:
            for scalar,geo in [('latitude','lat'),('longitude','lon')]:
                if scalar in loc and abs(loc[scalar]-pt[geo]) > 0.0000001:
                    errors.append(f'{rid}: location.{scalar} does not match location.geo.{geo}')
    return errors


def render_csv() -> str:
    catalog=make_catalog(load_schema())
    fields=[f for f in catalog['fields'] if f['recordType']=='artifact']
    out=io.StringIO(newline='')
    columns=['fieldPath','dataType','semanticType','jsonType','cardinality','required','indexed','sqlServerType','sharePointType','description']
    writer=csv.DictWriter(out,fieldnames=columns,lineterminator='\n')
    writer.writeheader()
    for f in fields:writer.writerow({k:f[k] for k in columns})
    return out.getvalue()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', nargs='?', default='check', choices=['check','generate','list','explain'])
    parser.add_argument('key',nargs='?',help='Category or subtype ID')
    args=parser.parse_args()
    reg=read_taxonomy()
    if args.action=='list':
        for c in reg['categories']:
            print(f"{c['id']}: " + ', '.join(s['id'] for s in c['subtypes']))
        return 0
    if args.action=='explain':
        if not args.key:parser.error('explain requires a category or subtype')
        for c in reg['categories']:
            if c['id']==args.key:
                print(json.dumps(c,indent=2));return 0
            for s in c['subtypes']:
                if s['id']==args.key:
                    print(json.dumps({'category':c['id'],**s},indent=2));return 0
        parser.error(f'Unknown taxonomy term: {args.key}')
    errors=validate_registry()
    if args.action=='check' and (not CATALOG_FILE.exists() or CATALOG_FILE.read_text()!=render_csv()):
        errors.append('Generated artifact-field-catalog.csv is missing or stale')
    if errors:
        for e in errors:print('FAIL',e)
        return 1
    if args.action=='generate':
        CATALOG_FILE.write_text(render_csv())
        print('Wrote',CATALOG_FILE.relative_to(ROOT))
    else:
        print('OK:',len(reg['categories']),'categories,',sum(len(x['subtypes']) for x in reg['categories']),'subtypes; generated catalog matches')
    return 0

if __name__=='__main__':raise SystemExit(main())
