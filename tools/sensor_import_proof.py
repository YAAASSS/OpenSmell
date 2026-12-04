"""Installed wheel/independent Node selected sensor transfer, shared by kit gates."""
import base64
import csv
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
    # New normal analysis entry: exact source tokens, not rounded JSON numbers.
    table=output/'features.csv';sdk_table=output/'api-features.csv'
    run([python,'-I','-m','opensmell','sensor-feature-table',moved/'transferred.osmell','--output',table])
    api_script='import pathlib,subprocess,sys\nfrom opensmell.experimental.gas_sensor import gas_sensor_feature_csv\nsubprocess.Popen=lambda *a,**k: (_ for _ in ()).throw(AssertionError("Passive CSV export started a process"))\nwith pathlib.Path(sys.argv[2]).open("xb") as f:f.write(gas_sensor_feature_csv(pathlib.Path(sys.argv[1]).read_bytes()))\n'
    run([python,'-I','-c',api_script,moved/'transferred.osmell',sdk_table])
    assert table.read_bytes()==sdk_table.read_bytes()
    feature_rows=list(csv.DictReader(io.StringIO(table.read_text())))
    assert len(feature_rows)==128*len(rows)
    for ordinal,row in enumerate(rows):
        selected_features=feature_rows[ordinal*128:(ordinal+1)*128]
        tokens=lines[row-1].decode('ascii').split()
        assert [r['value_token'] for r in selected_features]==[t.split(':')[1] for t in tokens[1:]]
        assert all(r['source_row']==str(row) and r['feature_unit']=='' and r['feature_unit_presence']=='unspecified' for r in selected_features)
        assert all(r['concentration_ppmv_token']==tokens[0].split(';')[1] and r['concentration_unit']=='ppmv' for r in selected_features)
    # These CSV fields are restricted UUID/hash/index/known-feature/numeric tokens:
    # no field can contain comma/quote/newline. This small consumer is not a
    # general-purpose CSV parser and performs no numeric conversion.
    node_csv=output/'check-feature-csv.cjs'
    node_csv.write_text("const fs=require('node:fs');\nconst text=fs.readFileSync(process.argv[2],'utf8');\nconst lines=text.trimEnd().split('\\n');const header=lines.shift().split(',');\nconst rows=lines.map(line=>{const cells=line.split(',');if(cells.length!==header.length)throw Error('Unexpected CSV shape');return Object.fromEntries(header.map((h,i)=>[h,cells[i]]));});\nif(rows.some(r=>r.feature_unit!==''||r.feature_unit_presence!=='unspecified'||r.concentration_unit!=='ppmv'))throw Error('Units changed');\nfs.writeFileSync(process.argv[3],JSON.stringify({count:rows.length,tokens:rows.map(r=>r.value_token),source_rows:rows.map(r=>r.source_row)}),{flag:'wx'});\n")
    run(['node',node_csv,table,output/'node-feature-view.json'])
    view=json.loads((output/'node-feature-view.json').read_bytes())
    assert view['count']==len(feature_rows) and view['tokens']==[r['value_token'] for r in feature_rows]
    assert view['source_rows']==[r['source_row'] for r in feature_rows]
    before_table=table.read_bytes()
    run([python,'-I','-m','opensmell','sensor-feature-table',moved/'transferred.osmell','--output',table],expected=2)
    assert table.read_bytes()==before_table
    observations[0]['results'][0]['data']['sensors'][0]['features']['delta_r']=.123456789
    stale=output/'stale.osmell';stale.write_text(json.dumps(document))
    run([python,'-I','-m','opensmell','extract-gas-sensor-record',stale,'--row',str(rows[0]),
         '--output',output/'must-not-recover.dat'],expected=1)
    assert not (output/'must-not-recover.dat').exists()
    run([python,'-I','-m','opensmell','sensor-feature-table',stale,'--output',output/'must-not-project.csv'],expected=1)
    assert not (output/'must-not-project.csv').exists()
    result={'result':'passed','physical_validation':False,'rows':list(rows),'batch':batch,
            'input_sha256':hashlib.sha256(raw).hexdigest(),'input_byte_count':len(raw),
            'source_sha256':hashlib.sha256(declaration).hexdigest(),'selected':selected,
            'graph_byte_count':len(graph.read_bytes()),'sdk_cli_same_bytes':True,
            'independent_node_opaque_transfer':True,'exact_source_declaration':True,
            'moved_removed_input_paths_recovered':True,'stale_missing_collision_refused':True,
            'feature_csv':{'rows':len(feature_rows),'exact_source_tokens':True,'sdk_cli_same_csv':True,
                           'independent_node_csv_view':True,'unit_unspecified_preserved':True,'stale_collision_refused':True},
            'scope':'Only selected exact lines recoverable; complete caller input fingerprinted, not embedded. No hardware/mapping or source authentication.'}
    (output/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
