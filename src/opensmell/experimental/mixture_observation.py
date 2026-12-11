"""Passive caller-declared association, preserving original Observation context.

This application graph never rewrites stimulus/target/results and never states
that the declared mixture was actually presented or measured. See Draft RFC-0019.
"""
import base64
import hashlib
import json
from uuid import NAMESPACE_URL, uuid5

from .._json import decode_bytes
from .core_interchange import interchange_registry
from .generic_graph import generic_graph_from_dict
from .mixture import inspect_mass_parts, LIMIT as MIXTURE_LIMIT
from .resources import Observation, Stimulus, ObservationTarget

KEY = 'org.opensmell.experimental.mixture-observation'
MIXTURE_TYPE = 'org.opensmell.experimental.authored-mixture'
ASSOCIATION_TYPE = 'org.opensmell.experimental.mixture-association'
GRAPH_LIMIT = 2 * 1048576
LIMIT = 8 * 1048576


def _bounded(raw, limit):
    if not isinstance(raw, bytes) or len(raw) > limit:
        raise ValueError('input must be bounded bytes')
    return decode_bytes(raw)


def _snapshot(raw):
    return {'encoding': 'base64', 'data': base64.b64encode(raw).decode('ascii'),
            'sha256': hashlib.sha256(raw).hexdigest(), 'byte_count': len(raw)}


def _recover(source, limit):
    if not isinstance(source, dict) or source.get('encoding') != 'base64' or not isinstance(source.get('data'), str):
        raise ValueError('canonical base64 snapshot required')
    raw = base64.b64decode(source['data'], validate=True)
    if type(source.get('byte_count')) is not int or len(raw) > limit or _snapshot(raw) != source:
        raise ValueError('stale or unsupported source snapshot')
    return raw


def _compose(mixture, graph_source, observation_id):
    view = inspect_mass_parts(mixture)
    doc = _bounded(graph_source, GRAPH_LIMIT)
    if not isinstance(doc, dict) or 'opensmell' in doc or KEY in doc:
        raise ValueError('unambiguous non-associated source graph required')
    graph = generic_graph_from_dict(doc, registry=interchange_registry())
    if not isinstance(observation_id, str):
        raise ValueError('explicit Observation ID required')
    obs = graph.get(observation_id)
    if not isinstance(obs, Observation):
        raise ValueError('selected supported Observation not found')
    if not isinstance(graph.get(obs.stimulus.resource_id), Stimulus):
        raise ValueError('selected Observation stimulus must resolve')
    if obs.target is not None and not isinstance(graph.get(obs.target.resource_id), ObservationTarget):
        raise ValueError('selected Observation target must resolve')
    seed = hashlib.sha256(mixture).hexdigest() + '/' + hashlib.sha256(graph_source).hexdigest()
    mix_id = 'urn:uuid:' + str(uuid5(NAMESPACE_URL, 'https://opensmell.org/experimental/authored-mixture/' + seed))
    link_id = 'urn:uuid:' + str(uuid5(NAMESPACE_URL, 'https://opensmell.org/experimental/mixture-association/' + seed + '/' + observation_id))
    if mix_id in graph.ids() or link_id in graph.ids() or mix_id == link_id:
        raise ValueError('generated resource ID collision')
    resources = doc['resources'] + [
        {'id': mix_id, 'type': MIXTURE_TYPE, 'type_version': '0.1',
         'core': _snapshot(mixture), 'odor_id': view['odor_id']},
        {'id': link_id, 'type': ASSOCIATION_TYPE, 'type_version': '0.1',
         'relation': 'caller-declared-association',
         'observation': {'resource_id': observation_id}, 'mixture': {'resource_id': mix_id}}]
    result = {'format': doc['format'], 'version': doc['version'], 'resources': resources,
              KEY: {'version': '0.1', 'observation_id': observation_id,
                    'graph_source': _snapshot(graph_source)}}
    generic_graph_from_dict(result, registry=interchange_registry())
    return result


def associate_mixture(mixture, graph_source, *, observation_id):
    """Return a movable association graph; no IO, measurement or implicit join."""
    doc = _compose(mixture, graph_source, observation_id)
    raw = (json.dumps(doc, ensure_ascii=True, indent=2, allow_nan=False) + '\n').encode()
    if len(raw) > LIMIT:
        raise ValueError('association exceeds8MiB')
    return raw


def _validate(raw):
    doc = _bounded(raw, LIMIT)
    if not isinstance(doc, dict) or not isinstance(doc.get(KEY), dict) or 'opensmell' in doc:
        raise ValueError('association graph required')
    context = doc[KEY]
    if set(context) != {'version', 'observation_id', 'graph_source'} or context['version'] != '0.1':
        raise ValueError('unsupported association convention')
    graph_source = _recover(context['graph_source'], GRAPH_LIMIT)
    resources = doc.get('resources')
    if not isinstance(resources, list) or len(resources) < 3 or not isinstance(resources[-2], dict):
        raise ValueError('association resources missing')
    mixture = _recover(resources[-2].get('core'), MIXTURE_LIMIT)
    expected = _compose(mixture, graph_source, context['observation_id'])
    for key in ('format', 'version', 'resources', KEY):
        if doc.get(key) != expected[key]:
            raise ValueError('association differs from retained sources and selection')
    generic_graph_from_dict(doc, registry=interchange_registry())
    return expected, mixture, graph_source


def inspect_mixture_association(raw):
    """Check every source and projection, summarize declared association only."""
    doc, mixture, graph_source = _validate(raw)
    return {'version': '0.1', 'experimental': True,
            'relation': 'caller-declared-association', 'observation_id': doc[KEY]['observation_id'],
            'mixture_resource_id': doc['resources'][-2]['id'],
            'association_resource_id': doc['resources'][-1]['id'],
            'mixture': inspect_mass_parts(mixture),
            'graph_sha256': hashlib.sha256(graph_source).hexdigest(),
            'physical_validation': False,
            'interpretation': 'Original stimulus/target/results unchanged; no presentation or measurement inferred.'}


def extract_association_source(raw, source):
    """Revalidate everything, recover exact mixture or original Observation graph."""
    _, mixture, graph_source = _validate(raw)
    if source not in ('mixture', 'graph'):
        raise ValueError('choose mixture or graph')
    return mixture if source == 'mixture' else graph_source
