"""Installed normal-entry proof for explicit untimed authored Scent input."""
import json
from pathlib import Path


def verify(kit, python, output, run):
    output=Path(output);output.mkdir()
    xml=(kit/'data/authored-scent.xml').read_bytes();source=(kit/'data/authored-scent-source.json').read_bytes()
    a=output/'caller.xml';b=output/'caller.json';a.write_bytes(xml);b.write_bytes(source)
    graph=output/'effects.osmell'
    command=[python,'-I','-m','opensmell','import-mpegv-scent',a,'--source',b,
             '--effect','authored_b','--effect','authored_a','--output',graph]
    run(command);original=graph.read_bytes();run(command,expected=2)
    a.unlink();b.unlink();graph.rename(output/'moved.osmell');graph=output/'moved.osmell'
    returned=output/'returned.osmell'
    run(['node',kit/'node_modules/@opensmell/graph-reader/cli.cjs',graph,'--copy',returned],expected=3)
    assert returned.read_bytes()==original
    run([python,'-I','-m','opensmell','inspect-mpegv-scent',returned])
    for key,expected in [('xml',xml),('declaration',source)]:
        recovered=output/(key+'.recovered')
        run([python,'-I','-m','opensmell','extract-mpegv-source',returned,'--source',key,'--output',recovered])
        assert recovered.read_bytes()==expected
    doc=json.loads(original);doc['resources'][-1]['attributes']['activate']='false'
    changed=output/'changed.osmell';changed.write_text(json.dumps(doc))
    refused=output/'refused'
    run([python,'-I','-m','opensmell','extract-mpegv-source',changed,'--output',refused],expected=1)
    assert not refused.exists()
    return {'passed':True,'exact_source_recovery':True,'node_opaque_equal':True,
            'moved_removed_input_paths':True,'stale_collision_refused':True,'physical_validation':False}
