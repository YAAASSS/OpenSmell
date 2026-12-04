"""Passive selected UCI270 sensor records, exact retained lines, no rendering.

The sensor-result convention is the existing research experiment's opaque0.1
scheme. This importer does not register/promote it into Core or infer identities.
"""
import base64
import csv
import hashlib
import io
import json
import math
import re
from decimal import Decimal, InvalidOperation

from .._json import decode_bytes
from .core_interchange import interchange_registry
from .generic_graph import GenericResourceGraph, generic_graph_from_dict, generic_graph_to_dict
from .identifiers import deterministic_resource_id_from_source
from .resources import Condition, Observation, ObservationTarget, Reference, Result, ResultScheme, Stimulus

IMPORT_KEY = 'org.opensmell.experimental.gas-sensor-import'
SCHEME_ID = 'org.opensmell.experimental.sensor-array.features'
FEATURES = ('delta_r','normalized_delta_r','ema_rise_0.001','ema_rise_0.01','ema_rise_0.1',
            'ema_decay_0.001','ema_decay_0.01','ema_decay_0.1')
ANALYTES = {1:'ethanol',2:'ethylene',3:'ammonia',4:'acetaldehyde',5:'acetone',6:'toluene'}
MAX_INPUT_BYTES = 8 * 1048576
MAX_GRAPH_BYTES = 1048576  # existing independent graph-reader limit
MAX_SOURCE_BYTES = 65536
MAX_LINE_BYTES = 16384
MAX_ROWS = 16
NUMBER = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z')
LIMITS = ['Only selected exact source lines and declaration are embedded; the complete input is fingerprinted, not recoverable.',
          'Caller batch/source/row/class/concentration are declarations, not authenticated identities or calibrated results.',
          'Occurrence and composite sensor-array IDs are generated OpenSmell abstractions, not UCI identifiers.',
          '128 supplied features are grouped by the published source layout; no features are recomputed, normalized, imputed or classified.',
          'Sensor-array features0.1 remains opaque experimental result data, not a normative scheme, odor prediction or actuator plan.']


def _hash(raw):return hashlib.sha256(raw).hexdigest()


def _integer(value, low, high, name):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'{name} must be an integer in {low}..{high}')


def _rows(rows):
    if (not isinstance(rows,(list,tuple)) or not 1 <= len(rows) <= MAX_ROWS
            or any(type(r) is not int or r < 1 for r in rows) or len(set(rows))!=len(rows)):
        raise ValueError('Select1..16 unique positive physical source line numbers in caller order')


def _number(token):
    if not NUMBER.fullmatch(token):raise ValueError('Expected an explicit decimal source number')
    try:
        decimal=Decimal(token);value=float(decimal)
    except (InvalidOperation,ValueError,OverflowError) as error:
        raise ValueError('Unsupported source number') from error
    # Do not silently turn a tiny nonzero into0 or round an unsafe integer/token.
    if not math.isfinite(value) or Decimal(str(value))!=decimal:
        raise ValueError('Source number exceeds finite decimal round-trip precision; no rounding permitted')
    return value


def _parse_line(raw):
    if not isinstance(raw,bytes) or not raw or len(raw)>MAX_LINE_BYTES:
        raise ValueError('Source line bytes required within16KiB')
    if b'\n' in raw.rstrip(b'\n') or raw.count(b'\n')>1:
        raise ValueError('Expected one exact physical source line')
    tokens=raw.decode('ascii').split()
    if len(tokens)!=129:raise ValueError('Expected class;concentration and128 ordered feature tokens')
    header=tokens[0].split(';')
    if len(header)!=2 or header[0] not in {str(i) for i in ANALYTES}:
        raise ValueError('Expected explicit UCI270 class1..6;concentration header')
    concentration=_number(header[1])
    if concentration<0:raise ValueError('Concentration must be nonnegative; negative features remain valid')
    values=[]
    for index,token in enumerate(tokens[1:],1):
        pair=token.split(':')
        if len(pair)!=2 or pair[0]!=str(index):raise ValueError('Expected ordered feature indices1..128 without gaps or duplicates')
        values.append(_number(pair[1]))
    return int(header[0]),concentration,values


def _source(raw):
    if not isinstance(raw,bytes) or len(raw)>MAX_SOURCE_BYTES:raise ValueError('Source declaration bytes required within64KiB')
    source=decode_bytes(raw)
    if not isinstance(source,dict):raise ValueError('Expected a source declaration object')
    for key in ('name','url','license','preparation'):
        if not isinstance(source.get(key),str) or not source[key].strip():raise ValueError('Source declaration requires '+key)
    if source.get('kind') not in ('synthetic','dataset'):raise ValueError('Source kind must be synthetic or dataset')
    return source


def _compose(records, *, batch, source_raw, input_identity):
    _integer(batch,1,10,'Batch')
    source=_source(source_raw);_rows([r['row'] for r in records])
    if not isinstance(input_identity,dict) or set(input_identity)!={'sha256','byte_count','line_count'}:
        raise ValueError('Expected complete parent input fingerprint')
    if not isinstance(input_identity['sha256'],str) or not re.fullmatch('[0-9a-f]{64}',input_identity['sha256']):
        raise ValueError('Expected parent input SHA256')
    _integer(input_identity['byte_count'],1,MAX_INPUT_BYTES,'Parent byte count')
    _integer(input_identity['line_count'],1,input_identity['byte_count'],'Parent physical line count')
    def rid(kind, extra):
        return deterministic_resource_id_from_source(dataset='uci_gas_sensor_drift',resource_type=kind,
            source_identity={'input_sha256':input_identity['sha256'],'source_sha256':_hash(source_raw),'batch':str(batch),**extra})
    target=ObservationTarget(id=rid('target',{'scope':'sensor_array_16'}),
                            extra={'kind':'electronic_sensor_array','sensor_count':16,
                                   'identity_scope':'Generated composite target, not a source-native UCI sensor identifier'})
    resources=[target];snapshots=[];ranges=[]
    for record in records:
        row=record['row'];raw=record['raw'];offset=record['byte_offset']
        _integer(row,1,input_identity['line_count'],'Selected physical row')
        _integer(offset,0,input_identity['byte_count']-1,'Source byte offset')
        if offset+len(raw)>input_identity['byte_count']:raise ValueError('Selected line outside parent fingerprint')
        if ((row<input_identity['line_count'] and not raw.endswith(b'\n'))
                or (row==input_identity['line_count'] and offset+len(raw)!=input_identity['byte_count'])):
            raise ValueError('Selected line boundary disagrees with parent fingerprint')
        if any(not (offset+len(raw)<=start or offset>=end) for start,end in ranges):raise ValueError('Overlapping source line ranges')
        ranges.append((offset,offset+len(raw)))
        code,concentration,values=_parse_line(raw)
        stimulus=Stimulus(id=rid('stimulus',{'row':str(row)}),
            conditions=[Condition(property='concentration',value=concentration,unit='ppmv')],
            extra={'source_class':code,'source_analyte_label':ANALYTES[code],
                   'identity_scope':'Source class label only; no source-native chemical resource reference or inferred equivalence'})
        sensors=[{'sensor':i+1,'features':dict(zip(FEATURES,values[i*8:(i+1)*8]))} for i in range(16)]
        observation=Observation(id=rid('observation',{'row':str(row)}),stimulus=Reference(resource_id=stimulus.id),
            target=Reference(resource_id=target.id),results=[Result(scheme=ResultScheme(id=SCHEME_ID,version='0.1'),data={'sensors':sensors})],
            context={'batch':batch,'source_row':row,'source_line_sha256':_hash(raw),
                     'source':source,'scope':'Supplied historical sensor features, no new measurement or command'})
        resources.extend((stimulus,observation))
        snapshots.append({'row':row,'byte_offset':offset,'byte_count':len(raw),'sha256':_hash(raw),
                          'encoding':'base64','data':base64.b64encode(raw).decode('ascii')})
    graph=GenericResourceGraph(resources=resources,extra={IMPORT_KEY:{'version':'0.1','operation':'explicit-batch-row-selection',
        'batch':batch,'input':input_identity,'source_snapshot':{'encoding':'base64','data':base64.b64encode(source_raw).decode('ascii'),
        'byte_count':len(source_raw),'sha256':_hash(source_raw)},'records':snapshots,'limits':LIMITS}})
    document=generic_graph_to_dict(graph,registry=interchange_registry())
    encoded=(json.dumps(document,indent=2,ensure_ascii=True,allow_nan=False)+'\n').encode()
    if len(encoded)>MAX_GRAPH_BYTES:raise ValueError('Selected sensor graph exceeds existing1MiB reader limit; select fewer lines')
    return encoded


def import_gas_sensor_batch(raw, *, rows, batch, source_raw):
    """Import caller-selected physical lines from ONE supplied batch, no IO.

    Complete input bytes (up to8MiB) are fingerprinted. Only1..16 explicit exact
    lines are recoverable from the graph; unselected input is not embedded.
    A selected invalid line refuses the entire import; no implicit skip/fallback.
    """
    if not isinstance(raw,bytes) or not 0<len(raw)<=MAX_INPUT_BYTES:raise ValueError('Nonempty batch bytes required within8MiB')
    _rows(rows);_integer(batch,1,10,'Batch');_source(source_raw)
    wanted=set(rows);retained={};count=0
    stream=io.BytesIO(raw)
    while True:
        offset=stream.tell();line=stream.readline(MAX_LINE_BYTES+1)
        if not line:break
        count+=1
        if len(line)>MAX_LINE_BYTES:raise ValueError('Batch physical line exceeds16KiB')
        if count in wanted:retained[count]={'row':count,'raw':line,'byte_offset':offset}
    if wanted-retained.keys():raise ValueError('Selected physical source lines do not exist')
    return _compose([retained[r] for r in rows],batch=batch,source_raw=source_raw,
                    input_identity={'sha256':_hash(raw),'byte_count':len(raw),'line_count':count})


def _snapshot(value, bound):
    if (not isinstance(value,dict) or value.get('encoding')!='base64' or not isinstance(value.get('data'),str)
            or len(value['data'])>4*((bound+2)//3)):
        raise ValueError('Expected bounded base64 source snapshot')
    try:raw=base64.b64decode(value['data'],validate=True)
    except (ValueError,UnicodeError) as error:raise ValueError('Invalid source snapshot encoding') from error
    if (not 0<len(raw)<=bound or type(value.get('byte_count')) is not int or value['byte_count']!=len(raw)
            or value.get('sha256')!=_hash(raw)):
        raise ValueError('Source snapshot hash/length mismatch')
    return raw


def _validated_import(raw):
    """Recompute all selected records before a specialized consumer projects them."""
    if not isinstance(raw,bytes) or len(raw)>MAX_GRAPH_BYTES:raise ValueError('Sensor graph bytes required within1MiB')
    document=decode_bytes(raw)
    if not isinstance(document,dict) or 'opensmell' in document:raise ValueError('Expected unambiguous sensor Generic ResourceGraph')
    generic_graph_from_dict(document,registry=interchange_registry())
    context=document.get(IMPORT_KEY)
    if (not isinstance(context,dict) or context.get('version')!='0.1' or not isinstance(context.get('records'),list)
            or not 1<=len(context['records'])<=MAX_ROWS):raise ValueError('Missing/bounded sensor import context required')
    source=_snapshot(context.get('source_snapshot'),MAX_SOURCE_BYTES)
    records=[]
    for r in context['records']:
        if not isinstance(r,dict):raise ValueError('Expected retained source record objects')
        records.append({'row':r.get('row'),'byte_offset':r.get('byte_offset'),'raw':_snapshot(r,MAX_LINE_BYTES)})
    expected=decode_bytes(_compose(records,batch=context.get('batch'),source_raw=source,input_identity=context.get('input')))
    canonical=lambda d:json.dumps(d,sort_keys=True,ensure_ascii=True,allow_nan=False)
    if canonical(document)!=canonical(expected):raise ValueError('Sensor projection disagrees with retained records/source; reimport')
    return document, context, records


def extract_gas_sensor_record(raw, *, row):
    """Recover one exact selected line after revalidating the entire projection.

    Unembedded parent fingerprints/row/offset declarations are not authentication.
    """
    _, _, records = _validated_import(raw)
    _integer(row,1,MAX_INPUT_BYTES,'Requested row')
    for record in records:
        if record['row']==row:return record['raw']
    raise ValueError('Requested physical source row is not retained')


FEATURE_CSV_FIELDS = ('graph_sha256','input_sha256','source_declaration_sha256','batch','source_row',
    'observation_id','stimulus_id','target_id','source_line_sha256','source_class_token',
    'concentration_ppmv_token','concentration_unit','feature_index','sensor','feature',
    'value_token','feature_unit','feature_unit_presence')


def gas_sensor_feature_csv(raw):
    """Export validated selected features for external analysis, with exact tokens.

    This is an application CSV view, not a sensor scheme promotion. Keep the
    graph for complete source/declaration/unknowns. No aggregation, coercion,
    unit inference, pooling, calibration, commands or measured outcome claims.
    """
    document,context,records=_validated_import(raw)
    graph_hash=_hash(raw)
    observations={r['context']['source_row']:r for r in document['resources'] if r['type']=='observation'}
    table=io.StringIO(newline='');writer=csv.DictWriter(table,fieldnames=FEATURE_CSV_FIELDS,lineterminator='\n')
    writer.writeheader()
    for record in records:
        observation=observations[record['row']]
        tokens=record['raw'].decode('ascii').split();code,concentration=tokens[0].split(';')
        common={'graph_sha256':graph_hash,'input_sha256':context['input']['sha256'],
                'source_declaration_sha256':context['source_snapshot']['sha256'],
                'batch':context['batch'],'source_row':record['row'],'observation_id':observation['id'],
                'stimulus_id':observation['stimulus']['resource_id'],'target_id':observation['target']['resource_id'],
                'source_line_sha256':_hash(record['raw']),'source_class_token':code,
                'concentration_ppmv_token':concentration,'concentration_unit':'ppmv',
                'feature_unit':'','feature_unit_presence':'unspecified'}
        for index,token in enumerate(tokens[1:],1):
            writer.writerow({**common,'feature_index':index,'sensor':(index-1)//8+1,
                             'feature':FEATURES[(index-1)%8],'value_token':token.split(':')[1]})
    return table.getvalue().encode('utf-8')
