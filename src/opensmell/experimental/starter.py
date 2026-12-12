"""Passively copy packaged software starter resources into a new workspace."""
import hashlib
from importlib.resources import files
import json
from pathlib import Path


TEMPLATES = ('README.md','sample.osmell','profile.json')
QUANTITATIVE_TEMPLATES = ('README.md','observations.csv','source.json','profiles.json','trials.csv','associations.csv')


def init_workspace(directory):
    """Create exclusively; never launch, plan, execute, merge or overwrite files."""
    package = files('opensmell').joinpath('starter')
    payloads = {name:package.joinpath(name).read_bytes() for name in TEMPLATES}
    result = {'format':'org.opensmell.experimental.starter-workspace','version':'0.1',
              'status':'created','experimental':True,'execution':'not_attempted','physical_validation':False,
              'data_basis':'declared synthetic software starter; no empirical measurement',
              'files':{name:{'sha256':hashlib.sha256(raw).hexdigest(),'byte_count':len(raw)} for name,raw in payloads.items()},
              'limits':['Hashes identify original template bytes, not signatures or current edited-file validity.',
                        'No automatic planning, child launch, hardware connection or physical output.',
                        'Explicit software command/identity required separately; no registry release or adoption claim.']}
    return _write_workspace(directory, payloads, result)


def init_quantitative_workspace(directory):
    """Copy declared synthetic CSV/policies/choices; do not import, plan or send.

    Fixed trial IDs bind the exact packaged inputs and documented selection order.
    Edited inputs require explicit selection/repreparation with their own IDs.
    """
    package = files('opensmell').joinpath('quantitative_starter')
    payloads = {name:package.joinpath(name).read_bytes() for name in QUANTITATIVE_TEMPLATES}
    result = {'format':'org.opensmell.experimental.quantitative-starter-workspace','version':'0.1',
              'status':'created','experimental':True,'execution':'not_attempted','physical_validation':False,
              'data_basis':'declared synthetic prepared quantitative CSV; no empirical measurement',
              'files':{name:{'sha256':hashlib.sha256(raw).hexdigest(),'byte_count':len(raw)} for name,raw in payloads.items()},
              'limits':['Hashes identify original template bytes, not signatures or current edited-file validity.',
                        'No automatic import, planning, child launch, hardware connection or physical output.',
                        'Trial choices bind exact packaged CSV/source and documented selection order; edits require explicit repreparation.',
                        'Missing ratings are not zero; one invalid row is retained for downstream refusal.',
                        'Explicit software command/identity required separately; no registry release or adoption claim.']}
    return _write_workspace(directory, payloads, result)


def _write_workspace(directory, payloads, result):
    output = Path(directory)
    output.mkdir(parents=True,exist_ok=False)
    marker = output/'workspace.json'
    marker.write_text('{"status":"incomplete","execution":"not_attempted"}\n')
    for name, raw in payloads.items():
        with (output/name).open('xb') as target:target.write(raw)
    pending = output/'workspace.pending'
    with pending.open('x',encoding='utf-8') as target:json.dump(result,target,indent=2);target.write('\n')
    pending.replace(marker)
    return result


MIXTURE_TEMPLATES = ('README.md', 'component-a.osmell', 'component-b.osmell',
                     'observations.osmell', 'choices.json')


def init_mixture_workspace(directory):
    """Copy authored fixtures only; no preparation, planning or child process."""
    package = files('opensmell').joinpath('mixture_starter')
    payloads = {name: package.joinpath(name).read_bytes() for name in MIXTURE_TEMPLATES}
    return _write_workspace(directory, payloads, _mixture_report(payloads, 'created'))


def _mixture_report(payloads, status):
    return {'format': 'org.opensmell.experimental.mixture-starter-workspace', 'version': '0.1',
            'status': status, 'experimental': True, 'execution': 'not_attempted',
            'physical_validation': False, 'data_basis': ('Authored synthetic starter; no empirical measurement'
                if status == 'created' else 'Caller-supplied sources and choices; provenance retained, not authenticated'),
            'files': {name: {'sha256': hashlib.sha256(raw).hexdigest(), 'byte_count': len(raw)}
                      for name, raw in payloads.items()},
            'limits': ['Creation hashes identify copied bytes, not signatures or edited-file validity.',
                       'Separate declared association leaves original stimulus/target/results unchanged.',
                       'No child process, Node, acquisition, planning, hardware or physical outcome.',
                       'Edited inputs require explicit preparation into a NEW output directory.']}


def prepare_mixture_workspace(directory, output_directory):
    """Validate all explicit two-component choices before exclusive output.

    Original input bytes are retained. The creation manifest is not trusted as
    validity/authority for edited files; normal mixture/association APIs recheck.
    """
    from .._json import decode_bytes
    from .mixture import compose_mass_parts, COMPONENT_LIMIT
    from .mixture_observation import associate_mixture, GRAPH_LIMIT
    source = Path(directory)
    payloads = {}
    for name, limit in [('component-a.osmell', COMPONENT_LIMIT), ('component-b.osmell', COMPONENT_LIMIT),
                        ('observations.osmell', GRAPH_LIMIT), ('choices.json', 16384)]:
        with (source/name).open('rb') as f:
            raw = f.read(limit + 1)
        if len(raw) > limit:
            raise ValueError(name + ' exceeds its input bound')
        payloads[name] = raw
    choices = decode_bytes(payloads['choices.json'])
    if (not isinstance(choices, dict) or set(choices) != {'version', 'odor_id', 'observation_id', 'parts'}
            or choices['version'] != '0.1' or not isinstance(choices['parts'], list)
            or len(choices['parts']) != 2):
        raise ValueError('Expected explicit mixture choices0.1 and exactly two ordered mass-parts strings')
    mixture = compose_mass_parts([(payloads['component-a.osmell'], choices['parts'][0]),
                                 (payloads['component-b.osmell'], choices['parts'][1])], odor_id=choices['odor_id'])
    associated = associate_mixture(mixture, payloads['observations.osmell'], observation_id=choices['observation_id'])
    payloads.update({'mixture.osmell': mixture, 'association.osmell': associated,
                     'README.md': files('opensmell').joinpath('mixture_starter/README.md').read_bytes()})
    return _write_workspace(output_directory, payloads, _mixture_report(payloads, 'prepared'))
