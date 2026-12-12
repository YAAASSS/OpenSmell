"""Passive, source-retaining MPEG-V2010 flat untimed Scent projection.

This explicit subset is NOT a full XSD/conformance validator, timeline, chemical
resolver, mapper or command. External XML entities and network resolution refuse.
"""
import base64
import hashlib
import io
import json
import math
import re
from uuid import NAMESPACE_URL, uuid5
from xml.parsers import expat
from xml.etree import ElementTree as ET

from .._json import decode_bytes
from .generic_graph import generic_graph_from_dict

SEDL = 'urn:mpeg:mpeg-v:2010:01-SEDL-NS'
SEV = 'urn:mpeg:mpeg-v:2010:01-SEV-NS'
XSI = 'http://www.w3.org/2001/XMLSchema-instance'
KEY = 'org.opensmell.experimental.mpegv-scent-import'
TYPE = 'org.opensmell.experimental.scent-effect-description'
XML_LIMIT = 256 * 1024
SOURCE_LIMIT = 64 * 1024
LIMIT = 1048576
ID = re.compile(r'[A-Za-z_][A-Za-z0-9_.-]{0,127}\Z')
NUMBER = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z')


def _snapshot(raw):
    return {'encoding':'base64','data':base64.b64encode(raw).decode('ascii'),
            'sha256':hashlib.sha256(raw).hexdigest(),'byte_count':len(raw)}


def _recover(value, limit):
    if not isinstance(value,dict) or value.get('encoding')!='base64' or not isinstance(value.get('data'),str):
        raise ValueError('canonical base64 source required')
    raw=base64.b64decode(value['data'],validate=True)
    if type(value.get('byte_count')) is not int or len(raw)>limit or value!=_snapshot(raw):
        raise ValueError('stale or unsupported source snapshot')
    return raw


def _xml(raw):
    if not isinstance(raw,bytes) or len(raw)>XML_LIMIT:
        raise ValueError('XML must be bytes <=256KiB')
    text=raw.decode('utf-8-sig')
    decl=re.match(r'\s*<\?xml\s+([^?]*)\?>',text)
    if decl:
        encoding=re.search(r'encoding\s*=\s*[\"\x27]([^\"\x27]+)',decl.group(1))
        if encoding and encoding.group(1).lower()!='utf-8':
            raise ValueError('only UTF-8 XML is supported')
    # Reject DTD/entities before ElementTree can expand anything. Bound structure
    # during this first parse; never resolve a schemaLocation or external URI.
    parser=expat.ParserCreate(namespace_separator='}');depth=0;count=0
    def forbidden(*args): raise ValueError('DTD/entities/external resolution unsupported')
    def start(*args):
        nonlocal depth,count
        depth+=1;count+=1
        if depth>32 or count>4096 or len(args[1])>64:raise ValueError('XML structure exceeds profile bounds')
    def end(*args):
        nonlocal depth
        depth-=1
    parser.StartElementHandler=start;parser.EndElementHandler=end
    parser.StartDoctypeDeclHandler=forbidden;parser.EntityDeclHandler=forbidden
    parser.ExternalEntityRefHandler=forbidden
    try:parser.Parse(text,True)
    except expat.ExpatError as error:raise ValueError('malformed XML') from error
    iterator=ET.iterparse(io.StringIO(text),events=('start-ns','start','end'))
    stack=[];pending=[];scopes={}
    for event,item in iterator:
        if event=='start-ns':pending.append(item)
        elif event=='start':
            scope=dict(stack[-1]) if stack else {};scope.update(pending);pending=[]
            if len(scope)>64:raise ValueError("XML namespace scope exceeds64 bindings")
            stack.append(scope);scopes[id(item)]=scope
        else:stack.pop()
    return iterator.root,scopes


def _number(token):
    if not isinstance(token,str) or len(token)>64 or not NUMBER.fullmatch(token) or not math.isfinite(float(token)):
        raise ValueError('finite bounded decimal token required')
    return float(token)


def _project(xml, declaration, effect_ids):
    if not isinstance(declaration,bytes) or len(declaration)>SOURCE_LIMIT:
        raise ValueError('source declaration must be bytes <=64KiB')
    source=decode_bytes(declaration)
    if not isinstance(source,dict) or any(not isinstance(source.get(k),str) or not source[k].strip() for k in ('source_name','license','reference')):
        raise ValueError('explicit source_name/license/reference declaration required')
    if (not isinstance(effect_ids,(list,tuple)) or not 1<=len(effect_ids)<=16
            or any(not isinstance(x,str) or not ID.fullmatch(x) for x in effect_ids) or len(set(effect_ids))!=len(effect_ids)):
        raise ValueError('choose1..16 distinct explicit ASCII effect IDs')
    root,scopes=_xml(xml)
    if root.tag!='{'+SEDL+'}SEM' or set(root.attrib)-{'{'+XSI+'}schemaLocation'}:
        raise ValueError('only untimed MPEG-V2010 SEM root is supported')
    found={}
    for element in root.iter():
        identity=element.get('id')
        if identity is not None:
            if identity in found:raise ValueError('ambiguous duplicate XML id')
            found[identity]=element
    resources=[];digest=hashlib.sha256(xml).hexdigest();decl_digest=hashlib.sha256(declaration).hexdigest()
    for identity in effect_ids:
        element=found.get(identity)
        if element is None or element not in list(root) or element.tag!='{'+SEDL+'}Effect':
            raise ValueError('selected effect must be a direct SEM Effect')
        if list(element) or element.text and element.text.strip():raise ValueError('selected effect children/text unsupported')
        allowed={'id','activate','scent','intensity-value','intensity-range','{'+XSI+'}type'}
        if set(element.attrib)-allowed:raise ValueError('selected timing/unit/extension attributes unsupported')
        qname=element.get('{'+XSI+'}type','').split(':')
        if len(qname)==2:namespace=scopes[id(element)].get(qname[0]);local=qname[1]
        elif len(qname)==1:namespace=scopes[id(element)].get('');local=qname[0]
        else:raise ValueError('invalid type QName')
        if namespace!=SEV or local!='ScentType':raise ValueError('selected type is not MPEG-V2010 ScentType')
        scent=element.get('scent')
        if not isinstance(scent,str) or len(scent)>2048 or not re.fullmatch(r'[A-Za-z][A-Za-z0-9+.-]*:[^\s]+',scent):
            raise ValueError('explicit absolute scent term URI required; aliases are not resolved')
        if element.get('activate') not in ('true','false','1','0'):raise ValueError('explicit activate boolean required')
        if 'intensity-value' in element.attrib:_number(element.get('intensity-value'))
        if 'intensity-range' in element.attrib:
            bounds=element.get('intensity-range').split()
            if len(bounds)!=2 or _number(bounds[0])>=_number(bounds[1]):raise ValueError('ordered finite intensity range required')
            if 'intensity-value' in element.attrib and not _number(bounds[0])<=_number(element.get('intensity-value'))<=_number(bounds[1]):
                raise ValueError('declared intensity outside declared range')
        rid='urn:uuid:'+str(uuid5(NAMESPACE_URL,'https://opensmell.org/experimental/mpegv2010/'+digest+'/'+decl_digest+'/'+identity))
        resources.append({'id':rid,'type':TYPE,'type_version':'0.1','source_effect_id':identity,
                          'attributes':dict(element.attrib),'timing':'absent','intensity_unit':'unspecified',
                          'interpretation':'Source intent only; no command, measured odor or chemical identity'})
    doc={'format':'org.opensmell.experimental.generic-resource-graph','version':'0.1','resources':resources,
         KEY:{'version':'0.1','profile':'mpegv2010-flat-untimed-scent','effect_ids':list(effect_ids),
              'xml':_snapshot(xml),'declaration':_snapshot(declaration)}}
    generic_graph_from_dict(doc)
    return doc


def import_mpegv_scent(xml,declaration,*,effect_ids):
    """Project explicit flat untimed Scent descriptions, preserve complete sources."""
    doc=_project(xml,declaration,effect_ids)
    raw=(json.dumps(doc,ensure_ascii=True,allow_nan=False,indent=2)+'\n').encode()
    if len(raw)>LIMIT:raise ValueError('projection exceeds1MiB')
    return raw


def _validate(raw):
    if not isinstance(raw,bytes) or len(raw)>LIMIT:raise ValueError('projection must be bytes <=1MiB')
    doc=decode_bytes(raw)
    if not isinstance(doc,dict) or 'opensmell' in doc or not isinstance(doc.get(KEY),dict):raise ValueError('MPEG-V projection required')
    context=doc[KEY];xml=_recover(context.get('xml'),XML_LIMIT);declaration=_recover(context.get('declaration'),SOURCE_LIMIT)
    expected=_project(xml,declaration,context.get('effect_ids'))
    if any(doc.get(k)!=expected[k] for k in ('format','version','resources',KEY)):raise ValueError('stale projection or source bindings')
    generic_graph_from_dict(doc)
    return expected,xml,declaration


def inspect_mpegv_scent(raw):
    doc,_,_=_validate(raw)
    return {'profile':doc[KEY]['profile'],'effects':doc['resources'],'experimental':True,
            'xsd_conformance':'not_checked','physical_validation':False}


def extract_mpegv_source(raw,source='xml'):
    _,xml,declaration=_validate(raw)
    if source not in ('xml','declaration'):raise ValueError('choose xml or declaration')
    return xml if source=='xml' else declaration
