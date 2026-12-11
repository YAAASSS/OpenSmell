"""Repository-owned installed Python/Node normal-entry proof; no physical action.

Usage: python -m tools.verify_installed_mixture_association WHEEL NPM_TGZ --output NEW
Build the supplied artifacts from this checkout first. Uses existing repository
fixtures as supplied inputs, not new measurements or independent adoption.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def run(wheel, npm_package, output):
    wheel, npm_package, output = Path(wheel).resolve(), Path(npm_package).resolve(), Path(output).resolve()
    if output.exists():
        raise ValueError('output directory already exists')
    output.mkdir()
    def command(args, expected=0):
        r = subprocess.run([str(x) for x in args], cwd=output, capture_output=True, text=True)
        if r.returncode != expected:
            raise RuntimeError(f'{args[0]} returned {r.returncode}: {r.stdout}\n{r.stderr}')
        return r
    command([sys.executable, '-m', 'venv', '--system-site-packages', output/'venv'])
    bindir = output/'venv'/('Scripts' if sys.platform == 'win32' else 'bin')
    python = bindir/('python.exe' if sys.platform == 'win32' else 'python')
    cli = bindir/('opensmell.exe' if sys.platform == 'win32' else 'opensmell')
    command([python, '-m', 'pip', 'install', '--no-deps', wheel])
    location = command([python, '-c', 'import opensmell;print(opensmell.__file__)']).stdout.strip()
    if str(output/'venv') not in location:
        raise ValueError('SDK did not resolve from installed wheel')
    command(['npm', 'install', '--ignore-scripts', '--no-audit', '--no-fund', npm_package])
    a = (ROOT/'examples/geraniol.osmell').read_bytes()
    b = json.loads(a); b['odor']['id'] = 'urn:uuid:22222222-2222-4222-8222-222222222222'
    b['unknown'] = {'integer': 9007199254740993123}
    b = json.dumps(b).encode()
    graph = json.loads((ROOT/'examples/multisource_diphenyl_ether.osmell').read_bytes())
    graph['unknown'] = {'integer': 9007199254740993123}
    oid = next(r['id'] for r in graph['resources'] if r['type'] == 'observation')
    graph = json.dumps(graph).encode()
    (output/'a').write_bytes(a); (output/'b').write_bytes(b); (output/'graph').write_bytes(graph)
    command([cli, 'compose-mixture', '--component', 'a', '1.00', '--component', 'b', '3',
             '--odor-id', 'urn:uuid:11111111-1111-4111-8111-111111111111', '--output', 'mixture'])
    mixture = (output/'mixture').read_bytes()
    command([cli, 'associate-mixture', '--mixture', 'mixture', '--graph', 'graph', '--observation-id', oid, '--output', 'association'])
    original = (output/'association').read_bytes()
    for name in ['a', 'b', 'graph', 'mixture']:
        (output/name).unlink()
    (output/'association').rename(output/'moved.osmell')
    command(['node', output/'node_modules/@opensmell/graph-reader/cli.cjs', 'moved.osmell', '--copy', 'returned.osmell'], 3)
    assert (output/'returned.osmell').read_bytes() == original
    command([cli, 'inspect-mixture-association', 'returned.osmell'])
    for source, expected in [('mixture', mixture), ('graph', graph)]:
        command([cli, 'extract-association-source', 'returned.osmell', '--source', source, '--output', source])
        assert (output/source).read_bytes() == expected
    command([cli, 'extract-mixture-component', 'mixture', '--index', '1', '--output', 'recovered-b'])
    assert (output/'recovered-b').read_bytes() == b
    command([cli, 'extract-association-source', 'returned.osmell', '--source', 'graph', '--output', 'graph'], 2)
    bad = json.loads(original); bad['resources'][-1]['mixture']['resource_id'] = 'missing'
    (output/'changed.osmell').write_text(json.dumps(bad))
    command([cli, 'extract-association-source', 'changed.osmell', '--source', 'graph', '--output', 'refused'], 1)
    assert not (output/'refused').exists()
    result = {'passed': True, 'installed_sdk': location, 'node_package_installed': True,
              'exact_node_transfer': True, 'moved_exact_source_recovery': True,
              'component_unknown_integer_exact': True, 'stale_collision_refused': True,
              'physical_validation': False, 'wheel_sha256': hashlib.sha256(wheel.read_bytes()).hexdigest(),
              'dependency_scope': 'Inherited build/runtime dependencies; not a new closed offline target or outside adoption'}
    (output/'result.json').write_text(json.dumps(result, indent=2)+'\n')
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('wheel'); p.add_argument('npm_package'); p.add_argument('--output', required=True)
    args = p.parse_args()
    print(json.dumps(run(args.wheel, args.npm_package, args.output)))


if __name__ == '__main__':
    main()
