"""Passive caller-owned Scent-to-plan policy; no inferred source intensity/time."""
import hashlib
import json
from dataclasses import asdict

from .._json import decode_bytes
from .mpegv import inspect_mpegv_scent, _snapshot, _recover, LIMIT as SOURCE_LIMIT
from .rendering import DeviceCommand, RenderingPlan
from .device_protocol import parse_capabilities_response

FORMAT='org.opensmell.experimental.scent-plan'
POLICY='org.opensmell.experimental.scent-plan-policy'
LIMIT=2*1048576
POLICY_LIMIT=65536


def _build(source, policy):
    if not isinstance(source,bytes) or len(source)>SOURCE_LIMIT:raise ValueError('Scent graph bytes <=1MiB required')
    if not isinstance(policy,bytes) or len(policy)>POLICY_LIMIT:raise ValueError('policy bytes <=64KiB required')
    effects=inspect_mpegv_scent(source)['effects']
    p=decode_bytes(policy)
    if not isinstance(p,dict) or p.get('format')!=POLICY or p.get('version')!='0.1':raise ValueError('Scent plan policy0.1 required')
    if p.get('source_sha256')!=hashlib.sha256(source).hexdigest():raise ValueError('source fingerprint differs from explicit policy')
    selected=[e for e in effects if e['source_effect_id']==p.get('effect_id')]
    if len(selected)!=1:raise ValueError('explicit imported effect selection required')
    e=selected[0]
    if p.get('scent_uri')!=e['attributes']['scent']:raise ValueError('source scent URI differs from policy')
    if e['attributes']['activate'] not in ('true','1'):raise ValueError('inactive source effect cannot produce a plan')
    # This profile deliberately ignores source intensity/range and supplies ALL
    # command values and duration directly. No semantic annotation is invented.
    if p.get('value_policy')!='literal-commands-ignore-source-intensity':raise ValueError('explicit literal value policy required')
    commands=p.get('commands')
    if not isinstance(commands,list) or not 1<=len(commands)<=16:raise ValueError('choose1..16 explicit commands')
    if any(not isinstance(c,dict) or set(c)!={'channel','intensity'} for c in commands):raise ValueError('literal channel/intensity commands required')
    plan=RenderingPlan([DeviceCommand(**c) for c in commands],p.get('duration'))
    parse_capabilities_response(p.get('capabilities')).require_plan(plan)
    return {'format':FORMAT,'version':'0.1','source':_snapshot(source),'policy':_snapshot(policy),
            'plan':asdict(plan),'selection':{'effect_id':p['effect_id'],'scent_uri':p['scent_uri']},
            'interpretation':'Caller application policy only; not odor reproduction or execution evidence'}


def prepare_scent_plan(source,policy):
    """Return a self-contained offline artifact, without transport or execution."""
    raw=(json.dumps(_build(source,policy),ensure_ascii=True,allow_nan=False,indent=2)+'\n').encode()
    if len(raw)>LIMIT:raise ValueError('prepared Scent plan exceeds2MiB')
    return raw


def _validate(raw):
    if not isinstance(raw,bytes) or len(raw)>LIMIT:raise ValueError('prepared plan bytes <=2MiB required')
    doc=decode_bytes(raw)
    if not isinstance(doc,dict):raise ValueError('prepared Scent plan required')
    source=_recover(doc.get('source'),SOURCE_LIMIT);policy=_recover(doc.get('policy'),POLICY_LIMIT)
    expected=_build(source,policy)
    if any(doc.get(k)!=v for k,v in expected.items()):raise ValueError('stale prepared plan/source/policy')
    return expected,source,policy


def inspect_scent_plan(raw):
    doc,_,_=_validate(raw)
    return {'format':FORMAT,'version':'0.1','plan':doc['plan'],'selection':doc['selection'],
            'experimental':True,'execution':'not_attempted','physical_validation':False}


def extract_scent_plan_source(raw,source='graph'):
    _,graph,policy=_validate(raw)
    if source not in ('graph','policy'):raise ValueError('choose graph or policy')
    return graph if source=='graph' else policy
