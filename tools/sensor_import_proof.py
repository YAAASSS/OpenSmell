"""Installed wheel/independent Node selected sensor transfer, shared by kit gates."""
import base64
import hashlib
import io
import json
from pathlib import Path
import shutil


def verify(kit, python, output, run, *, data=None, source=None, batch=1, rows=(2,1)):
    output.mkdir()
    raw=Path(data or kit/'data/synthetic_gas_sensor.dat').read_bytes()
    declaration=Path(source or kit/'data/synthetic_gas_sensor_source.json').read_bytes()
    original=output/'caller batch.dat';original.write_bytes(raw)
    source_file=output/'caller source.json';source_file.write_bytes(declaration)
    graph=output/'sensors.osmell';copied=output/'node copied.osmell';api=output/'api.osmell'
    command=[python,'-I','-m','opensmell','import-gas-sensor',original,'--source',source_file,
             '--batch',str(batch),'--rows',*[str(r) for r in rows],'--output',graph]
    run(command)
    # A separate installed SDK consumer computes the SAME bytes, under a no-child
    # guard. Its only IO reads explicit caller files and writes the new graph.
    script='''import pathlib,subprocess,sys
from opensmell.experimental.gas_sensor import import_gas_sensor_batch
subprocess.Popen=lambda *a,**k: (_ for _ in ()).throw(AssertionError("Passive SDK started a process"))
r=import_gas_sensor_batch(pathlib.Path(sys.argv[1]).read_bytes(),source_raw=pathlib.Path(sys.argv[2]).read_bytes(),batch=int(sys.argv[3]),rows=[int(x) for x in sys.argv[5:]])
with pathlib.Path(sys.argv[4]).open("xb") as f:f.write(r)
'''
    run([python,'-I','-c',script,original,source_file,str(batch),api,*map(str,rows)])
    assert api.read_bytes()==graph.read_bytes()
    run([python,'-I','-m','opensmell','inspect',graph,'--json'])
    run(['node',kit/'node_modules/@opensmell/graph-reader/cli.cjs',graph,'--copy',copied],expected=3)
    assert graph.read_bytes()==copied.read_bytes()
    before=copied.read_bytes()
    run(['node',kit/'node_modules/@opensmell/graph-reader/cli.cjs',graph,'--copy',copied],expected=2)
    assert copied.read_bytes()==before
    run(command,expected=2);assert graph.read_bytes()==before
    missing=[*command];missing[missing.index('--rows')+1:missing.index('--output')]=['99999999']
    missing[-1]=output/'missing.osmell';run(missing,expected=1);assert not missing[-1].exists()
    lines=list(io.BytesIO(raw))
    document=json.loads(copied.read_bytes());context=document['org.opensmell.experimental.gas-sensor-import']
    assert context['input']=={'sha256':hashlib.sha256(raw).hexdigest(),'byte_count':len(raw),'line_count':len(lines)}
    assert [r['row'] for r in context['records']]==list(rows)
    assert base64.b64decode(context['source_snapshot']['data'])==declaration
    observations=[r for r in document['resources'] if r['type']=='observation']
    assert len(observations)==len(rows)
    for observation in observations:
        result=observation['results'][0]
        assert result['scheme']=={'id':'org.opensmell.experimental.sensor-array.features','version':'0.1'}
        assert len(result['data']['sensors'])==16
        assert sum(len(s['features']) for s in result['data']['sensors'])==128
    original.unlink();source_file.unlink()
    moved=output/'moved';moved.mkdir();shutil.move(copied,moved/'transferred.osmell')
    selected=[]
    for row in rows:
        path=moved/f'row-{row}.dat'
        run([python,'-I','-m','opensmell','extract-gas-sensor-record',moved/'transferred.osmell',
             '--row',str(row),'--output',path])
        assert path.read_bytes()==lines[row-1]
        run([python,'-I','-m','opensmell','extract-gas-sensor-record',moved/'transferred.osmell',
             '--row',str(row),'--output',path],expected=2)
        assert path.read_bytes()==lines[row-1]
        selected.append({'row':row,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'byte_count':len(path.read_bytes())})
    observations[0]['results'][0]['data']['sensors'][0]['features']['delta_r']=.123456789
    stale=output/'stale.osmell';stale.write_text(json.dumps(document))
    run([python,'-I','-m','opensmell','extract-gas-sensor-record',stale,'--row',str(rows[0]),
         '--output',output/'must-not-recover.dat'],expected=1)
    assert not (output/'must-not-recover.dat').exists()
    result={'result':'passed','physical_validation':False,'rows':list(rows),'batch':batch,
            'input_sha256':hashlib.sha256(raw).hexdigest(),'input_byte_count':len(raw),
            'source_sha256':hashlib.sha256(declaration).hexdigest(),'selected':selected,
            'graph_byte_count':len(graph.read_bytes()),'sdk_cli_same_bytes':True,
            'independent_node_opaque_transfer':True,'exact_source_declaration':True,
            'moved_removed_input_paths_recovered':True,'stale_missing_collision_refused':True,
            'scope':'Only selected exact lines recoverable; complete caller input fingerprinted, not embedded. No hardware/mapping or source authentication.'}
    (output/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
