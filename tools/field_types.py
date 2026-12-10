"""Generate/check the 4n6Schema typed field registry and Elasticsearch mappings.

The field definitions embedded in the record JSON Schema are the authoritative source.
No network or Elasticsearch instance is required.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / 'schema' / '4n6-record.schema.json'
OUT_JSON = ROOT / 'schema' / '4n6-field-types.json'
OUT_CSV = ROOT / 'docs' / 'field-types.csv'
OUT_ES_DIR = ROOT / 'integrations' / 'elasticsearch' / 'record-types'
TYPE_KEY = 'x-4n6-type'
SEM_KEY = 'x-4n6-semantic-type'
INDEX_KEY = 'x-4n6-index'
MULTI_KEY = 'x-4n6-keyword-subfield'
RECORD_TYPES = (
    'case', 'actor', 'authority', 'evidence', 'custody_event', 'acquisition',
    'data_object', 'hash_verification', 'processing_run', 'work_item',
    'workflow_event', 'artifact', 'finding', 'report', 'citation', 'note', 'audit_event',
    'collection_session', 'organization_unit', 'examination_activity', 'timeline_event', 'tombstone',
)
TYPE_REGISTRY = {
    'keyword': {'purpose': 'Unanalyzed exact-match identifier, label, code, hash, or string', 'elasticType': 'keyword'},
    'text': {'purpose': 'Analyzed full-text searchable narrative', 'elasticType': 'text'},
    'date': {'purpose': 'An instant represented in exchange JSON as an RFC 3339 UTC string', 'elasticType': 'date'},
    'long': {'purpose': 'Whole-number measurement or count; exchange JSON numeric limits apply', 'elasticType': 'long'},
    'double': {'purpose': 'Floating-point value; avoid for exact byte counts or money', 'elasticType': 'double'},
    'boolean': {'purpose': 'True/false flag', 'elasticType': 'boolean'},
    'object': {'purpose': 'Structured JSON object or opaque JSON payload (see index flag)', 'elasticType': 'object'},
    'nested': {'purpose': 'JSON array of objects with independently correlated members', 'elasticType': 'nested'},
    'ip': {'purpose': 'IPv4 or IPv6 network address', 'elasticType': 'ip'},
    'geo_point': {'purpose': 'WGS84 latitude/longitude point', 'elasticType': 'geo_point'},
}
COLUMNS = [
    'recordType', 'field', 'fieldPath', 'dataType', 'semanticType', 'jsonType',
    'cardinality', 'required', 'indexed', 'keywordSubfield', 'jsonFormat',
    'sqlServerType', 'sharePointType', 'description',
]


def load_schema():
    return json.loads(RECORD.read_text(encoding='utf-8'))


def resolve(schema, node):
    ref = node.get('$ref')
    if ref:
        prefix = '#/$defs/'
        if not ref.startswith(prefix):
            raise ValueError(f'Unsupported local reference: {ref}')
        return schema['$defs'][ref[len(prefix):]]
    return node


def json_type(node):
    if 'type' in node:
        return node['type']
    if '$ref' in node:
        return 'object'
    if 'const' in node:
        value = node['const']
        return 'string' if isinstance(value, str) else 'boolean' if isinstance(value, bool) else 'integer' if isinstance(value, int) else 'number'
    if node.get(INDEX_KEY) is False and node.get(TYPE_KEY) == 'object': return 'any'
    raise ValueError(f'Cannot determine JSON type: {node}')


def sql_type(data_type, semantic_type, is_array):
    if is_array or data_type in ('nested','object','geo_point'):
        return 'NVARCHAR(MAX) /* JSON */'
    if data_type == 'date': return 'DATETIMEOFFSET(7)'
    if data_type == 'long': return 'BIGINT'
    if data_type == 'double': return 'FLOAT(53)'
    if data_type == 'boolean': return 'BIT'
    if semantic_type == 'uuid': return 'UNIQUEIDENTIFIER'
    if semantic_type in ('file_path', 'uri', 'narrative', 'original_timestamp'):
        return 'NVARCHAR(MAX)'
    # Keyword strings may exceed indexed key limits. Use unlimited storage by default;
    # applications can add explicit bounded computed columns for search indexes.
    return 'NVARCHAR(MAX)'


def sharepoint_type(data_type, semantic_type, is_array):
    if is_array or data_type in ('nested','object','geo_point'): return 'Multiple lines of text (JSON)'
    if data_type == 'date': return 'Date and Time (UTC)'
    if data_type == 'boolean': return 'Yes/No'
    if data_type in ('long','double'):
        return 'Text for exact large integers' if data_type == 'long' else 'Number'
    if data_type == 'text' or semantic_type in ('file_path','uri','original_timestamp'):
        return 'Multiple lines of text (plain)'
    return 'Single line of text (<=255 chars); otherwise multiline'


def iter_fields(schema, record_type, node, prefix='', ancestor_required=True, stack=()):
    base = resolve(schema, node)
    if base.get('type') != 'object':
        raise ValueError('Expected object with properties')
    required_names = set(base.get('required',[]))
    for name, prop in base.get('properties',{}).items():
        path = f'{prefix}.{name}' if prefix else name
        if TYPE_KEY not in prop or SEM_KEY not in prop:
            raise ValueError(f'Missing 4n6 type annotation: {record_type}.{path}')
        data_type = prop[TYPE_KEY]
        if data_type not in TYPE_REGISTRY:
            raise ValueError(f'Unknown type {data_type} at {record_type}.{path}')
        jt=json_type(prop)
        is_array = jt=='array'
        required = ancestor_required and name in required_names
        semantic = prop[SEM_KEY]
        field = {
            'recordType': record_type,
            'field': path,
            'fieldPath': f'{record_type}.{path}',
            'dataType': data_type,
            'semanticType': semantic,
            'jsonType': jt,
            'cardinality': 'many' if is_array else 'one',
            'required': required,
            'indexed': prop.get(INDEX_KEY, True),
            'keywordSubfield': prop.get(MULTI_KEY, False),
            'jsonFormat': prop.get('format', '') if not is_array else prop.get('items',{}).get('format',''),
            'sqlServerType': sql_type(data_type, semantic, is_array),
            'sharePointType': sharepoint_type(data_type, semantic, is_array),
            'description': prop.get('description',''),
        }
        if jt=='array':
            item=prop.get('items',{})
            if data_type=='nested' and not ('$ref' in item or item.get('type')=='object'):
                raise ValueError(f'Nested field must have object items: {record_type}.{path}')
            if data_type!='nested' and ('$ref' in item or item.get('type')=='object'):
                raise ValueError(f'Array of objects must map to nested: {record_type}.{path}')
        if data_type=='date' and not (jt=='string' and prop.get('format')=='date-time'):
            raise ValueError(f'Date must be RFC3339 string: {record_type}.{path}')
        if data_type=='long' and jt not in ('integer','array'):
            raise ValueError(f'Long requires integer JSON: {record_type}.{path}')
        yield field
        child = prop.get('items',{}) if is_array else prop
        if ('$ref' in child or (child.get('type')=='object' and 'properties' in child)):
            sub=resolve(schema,child)
            if sub.get('properties'):
                ref=child.get('$ref')
                if ref and ref in stack:
                    raise ValueError(f'Recursive reference not supported: {record_type}.{path}')
                yield from iter_fields(schema,record_type,child,path+('[]' if is_array else ''), required,stack+((ref,) if ref else ()))


def make_catalog(schema):
    fields=[]
    for rt in RECORD_TYPES:
        fields.extend(iter_fields(schema,rt,schema['$defs'][rt]))
    return {
        'catalogVersion': '0.4.0',
        'dataContractVersion': '0.4.0',
        'sourceSchemaId': schema['$id'],
        'description': 'Generated from x-4n6-* annotations on the normative record schema. Mapping hints are not forensic evidence guarantees.',
        'types': TYPE_REGISTRY,
        'recordTypes': list(RECORD_TYPES),
        'fieldCount': len(fields),
        'fields': fields,
    }


def es_property(schema,node):
    typ=node[TYPE_KEY]
    if not node.get(INDEX_KEY, True):
        if typ!='object': raise ValueError('Only object can be opaque')
        return {'type':'object','enabled':False}
    if typ in ('object','nested'):
        target=node.get('items',{}) if node.get('type')=='array' else node
        obj=resolve(schema,target)
        children={key:es_property(schema,prop) for key,prop in obj.get('properties',{}).items()}
        return {'type':typ,'dynamic':False,'properties':children} if children else {'type':'object','enabled':False}
    mapping={'type':typ}
    if typ=='keyword': mapping['ignore_above']=2048
    if typ=='text' and node.get(MULTI_KEY,False):
        mapping['fields']={'keyword':{'type':'keyword','ignore_above':2048}}
    return mapping


def make_elastic_mapping(schema,record_type):
    # Separate indexes per record type avoid cross-type name collisions:
    # e.g. hash.scope (keyword) vs authority.scope (text).
    properties={key:es_property(schema,node) for key,node in schema['$defs'][record_type]['properties'].items()}
    return {
        '_meta': {
            'generator':'tools/field_types.py',
            'recordType': record_type,
            '4n6SchemaDataContract':'0.4.0',
            '4n6SchemaFieldCatalog':'0.4.0',
            'note':'Optional Elasticsearch mapping, NOT ECS conformance. Opaque objects are not indexed.'
        },
        'dynamic':False,
        'properties':dict(sorted(properties.items())),
    }


def render_outputs():
    schema=load_schema()
    catalog=make_catalog(schema)
    output={OUT_JSON:(json.dumps(catalog,indent=2,ensure_ascii=False)+'\n')}
    out=io.StringIO(newline='')
    writer=csv.DictWriter(out,fieldnames=COLUMNS,lineterminator='\n')
    writer.writeheader()
    for field in catalog['fields']:
        writer.writerow({key:field[key] for key in COLUMNS})
    output[OUT_CSV]=out.getvalue()
    for rt in RECORD_TYPES:
        output[OUT_ES_DIR / f'{rt}.mapping.json']=json.dumps(make_elastic_mapping(schema,rt),indent=2,ensure_ascii=False)+'\n'
    return output


def run_check():
    outputs=render_outputs()
    drift=[]
    for path, content in outputs.items():
        if not path.exists() or path.read_text(encoding='utf-8')!=content:
            drift.append(path.relative_to(ROOT).as_posix())
    return drift


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',nargs='?',default='generate',choices=['generate','check','explain','list-types'])
    parser.add_argument('path',nargs='?',help='Fully qualified field path, e.g. evidence.collectedAt (for explain)')
    args=parser.parse_args()
    if args.action=='list-types':
        for key, val in TYPE_REGISTRY.items(): print(f'{key:<12} {val["purpose"]}')
        return 0
    if args.action=='explain':
        if not args.path: parser.error('explain requires recordType.fieldName')
        fields=make_catalog(load_schema())['fields']
        matches=[f for f in fields if f['fieldPath']==args.path]
        if not matches: parser.error(f'Unknown field path {args.path}')
        print(json.dumps(matches[0],indent=2))
        return 0
    outputs=render_outputs()
    if args.action=='check':
        drift=run_check()
        if drift:
            for name in drift: print(f'OUT OF DATE: {name}')
            print('Run python tools/field_types.py generate')
            return 1
        print(f'Catalog and mappings match schemas ({len(make_catalog(load_schema())["fields"])} field paths).')
        return 0
    for path,body in outputs.items():
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(body,encoding='utf-8')
        print(f'Wrote {path.relative_to(ROOT)}')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
