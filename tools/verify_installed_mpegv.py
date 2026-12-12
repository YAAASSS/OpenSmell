"""Optional primary-XSD/installed SDK+Node proof. No downloads or device action.

Supply local pinned schema files described by examples/mpegv/schema-sources.json,
a built SDK wheel and locally packed Node reader. Optional lxml6.1.1 stays outside
SDK dependencies/closed offline targets. No external XSD is redistributed here.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]


def validate_example(directory,raw):
    from lxml import etree
    directory=Path(directory).resolve()
    inventory=json.loads((ROOT/'examples/mpegv/schema-sources.json').read_bytes())['files']
    allowed={}
    for entry in inventory:
        name=entry['file'];data=(directory/name).read_bytes()
        if len(data)!=entry['byte_count'] or hashlib.sha256(data).hexdigest()!=entry['sha256']:
            raise ValueError('schema bytes differ from pinned primary source: '+name)
        allowed[name]=directory/name
    class Resolver(etree.Resolver):
        def resolve(self,url,pubid,context):
            name=url.rsplit('/',1)[-1]
            if name not in allowed:raise ValueError('unmapped schema import: '+url)
            return self.resolve_filename(str(allowed[name]),context)
    parser=etree.XMLParser(no_network=True,resolve_entities=False)
    parser.resolvers.add(Resolver())
    schema=etree.XMLSchema(etree.parse(str(allowed['MPEG-V-SEV.xsd']),parser))
    schema.assertValid(etree.fromstring(raw,etree.XMLParser(no_network=True,resolve_entities=False)))
    return {'lxml_version':'.'.join(map(str,etree.LXML_VERSION[:3])),
            'schema_inventory_sha256':hashlib.sha256((ROOT/'examples/mpegv/schema-sources.json').read_bytes()).hexdigest()}


def run(wheel,npm_package,directory,output):
    wheel,npm_package,output=Path(wheel).resolve(),Path(npm_package).resolve(),Path(output).resolve()
    raw=(ROOT/'examples/mpegv/authored.xml').read_bytes()
    proof=validate_example(directory,raw)
    timed=raw.replace(b'id="authored_a"',b'id="authored_a" duration="5"')
    validate_example(directory,timed)  # schema-valid, deliberately outside SDK profile
    if output.exists():raise ValueError('output already exists')
    output.mkdir()
    def command(args,expected=0):
        r=subprocess.run([str(x) for x in args],cwd=output,capture_output=True,text=True)
        if r.returncode!=expected:raise RuntimeError(f'{args[0]} returned {r.returncode}: {r.stdout}\n{r.stderr}')
        return r
    command([sys.executable,'-m','venv','--system-site-packages',output/'venv'])
    bindir=output/'venv'/('Scripts' if sys.platform=='win32' else 'bin')
    python=bindir/('python.exe' if sys.platform=='win32' else 'python')
    cli=bindir/('opensmell.exe' if sys.platform=='win32' else 'opensmell')
    command([python,'-m','pip','install','--no-deps',wheel])
    location=command([python,'-c','import opensmell;print(opensmell.__file__)']).stdout.strip()
    if str(output/'venv') not in location:raise ValueError('SDK not loaded from installed wheel')
    command(['npm','install','--ignore-scripts','--no-audit','--no-fund',npm_package])
    source=(ROOT/'examples/mpegv/source.json').read_bytes()
    (output/'input.xml').write_bytes(raw);(output/'input.json').write_bytes(source)
    args=[cli,'import-mpegv-scent','input.xml','--source','input.json','--effect','authored_b','--effect','authored_a','--output','effects.osmell']
    command(args);original=(output/'effects.osmell').read_bytes();command(args,2)
    (output/'input.xml').unlink();(output/'input.json').unlink();(output/'effects.osmell').rename(output/'moved.osmell')
    command(['node',output/'node_modules/@opensmell/graph-reader/cli.cjs','moved.osmell','--copy','returned.osmell'],3)
    assert (output/'returned.osmell').read_bytes()==original
    command([cli,'inspect-mpegv-scent','returned.osmell'])
    for name,value in [('xml',raw),('declaration',source)]:
        command([cli,'extract-mpegv-source','returned.osmell','--source',name,'--output',name+'.recovered'])
        assert (output/(name+'.recovered')).read_bytes()==value
    validate_example(directory,(output/'xml.recovered').read_bytes())
    (output/'timed.xml').write_bytes(timed);(output/'input.json').write_bytes(source)
    command([cli,'import-mpegv-scent','timed.xml','--source','input.json','--effect','authored_a','--output','refused'],1)
    assert not (output/'refused').exists()
    doc=json.loads(original);doc['resources'][0]['attributes']['activate']='true';(output/'changed.osmell').write_text(json.dumps(doc))
    command([cli,'extract-mpegv-source','changed.osmell','--output','refused'],1);assert not (output/'refused').exists()
    result=dict(proof,passed=True,installed_sdk=location,primary_xsd_example_valid=True,
                recovered_xml_xsd_valid=True,timed_xsd_valid_but_profile_refused=True,
                node_opaque_equal=True,moved_exact_sources=True,stale_collision_refused=True,
                physical_validation=False,wheel_sha256=hashlib.sha256(wheel.read_bytes()).hexdigest(),
                scope='Historical2010 source subset only; not full conformance, closed dependency target or independent adoption')
    (output/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('wheel');p.add_argument('npm_package')
    p.add_argument('--schema-directory',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    print(json.dumps(run(a.wheel,a.npm_package,a.schema_directory,a.output)))


if __name__=='__main__':main()
