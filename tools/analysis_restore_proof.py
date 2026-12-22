"""Installed passive recovery, shared by existing Python/Node/kit proof gates."""
import base64
from copy import deepcopy
import hashlib
import json
from pathlib import Path


def capture(analysis, dossier):
    """Capture independent original file/CSV bytes before callers remove them."""
    return {'raw': (analysis/'analysis.json').read_bytes(),
            'dossier': {p.name:p.read_bytes() for p in dossier.iterdir()},
            'csv': {n:(analysis/n).read_bytes() for n in ('trials.csv','measurements.csv')}}


def verify(python, output, cases, run):
    output=Path(output);output.mkdir()
    results={}
    for label,case in cases.items():
        source=output/(label+'-only-analysis.json');source.write_bytes(case['raw'])
        target=output/(label+'-restored')
        command=[python,'-I','-m','opensmell','restore-analysis',source,'--output-directory',target]
        run(command)
        doc=json.loads(case['raw'])
        assert (target/'analysis-source.json').read_bytes()==case['raw']
        assert {p.name:p.read_bytes() for p in (target/'dossier').iterdir()}==case['dossier']
        for name,key in [('execution-report.json','execution_report'),('observations.osmell','observations'),('bindings.csv','bindings')]:
            assert (target/name).read_bytes()==base64.b64decode(doc['inputs'][key]['data'])
        for name,raw in case['csv'].items():assert (target/'analysis'/name).read_bytes()==raw
        code=0 if doc['status']=='joined' else 3
        again=output/(label+'-reanalysis')
        run([python,'-I','-m','opensmell','analyze-experiment',target/'dossier','--report',target/'execution-report.json',
             '--observations',target/'observations.osmell','--bindings',target/'bindings.csv','--output-directory',again],expected=code)
        for name,raw in case['csv'].items():assert (again/name).read_bytes()==raw
        run(command,expected=2)
        assert (target/'analysis-source.json').read_bytes()==case['raw']
        # Installed API with explicit process/socket traps: source metadata cannot
        # choose a transport. A second passive recovery produces identical files.
        run([python,'-I','-c',r'''
import socket,subprocess,sys
from pathlib import Path
from opensmell.experimental.analysis_restore import restore_analysis
def forbidden(*a,**k):raise AssertionError('Passive restore opened a process/socket')
subprocess.Popen=forbidden;socket.socket=forbidden
r=restore_analysis(Path(sys.argv[1]).read_bytes(),sys.argv[2])
assert r['status']=='restored' and r['execution']=='not_attempted' and not r['physical_validation']
''',source,output/(label+'-api')])
        # Normal installed sharing entry, then move the HTML alone and recover
        # the exact source without any original input paths or SDK in the viewer.
        page=output/(label+'.html')
        render=[python,'-I','-m','opensmell','render-analysis',source,'--output',page]
        run(render);before=page.read_bytes();run(render,expected=2);assert page.read_bytes()==before
        source.unlink();moved=output/(label+'-moved.html');page.rename(moved)
        from html.parser import HTMLParser
        class Reader(HTMLParser):
            original=None
            def handle_starttag(self,tag,attrs):
                assert tag not in ('script','iframe','img')
                for key,value in attrs:
                    assert not key.startswith('on')
                    if key=='href':
                        assert value.startswith('data:application/json;base64,')
                        self.original=base64.b64decode(value.split(',',1)[1])
        reader=Reader();reader.feed(moved.read_text());assert reader.original==case['raw']
        source.write_bytes(reader.original)
        results[label]={'analysis_status':doc['status'],'dossier_version':json.loads(case['dossier']['experiment.json'])['version'],
                        'receipt_states':[t['receipt_state'] for t in doc['tables']['trials']]}
    # Altering derived tables, or omitting original plans even with a refreshed
    # receipt snapshot, refuses before any public output. Never synthesize plans.
    raw=next(iter(cases.values()))['raw']
    for mode in ('derived-table','missing-plan'):
        bad=deepcopy(json.loads(raw))
        if mode=='derived-table':bad['tables']['trials'][0]['receipt_state']='completed-but-forged'
        else:
            value=bad['inputs']['execution_report'];receipt=json.loads(base64.b64decode(value['data']))
            if 'sequence' in receipt:del receipt['sequence']['steps'][0]['context']['input']
            else:del receipt['steps'][0]['input']
            b=json.dumps(receipt).encode();value.update(data=base64.b64encode(b).decode(),byte_count=len(b),sha256=hashlib.sha256(b).hexdigest())
        source=output/(mode+'.json');source.write_text(json.dumps(bad))
        target=output/(mode+'-must-not-exist')
        run([python,'-I','-m','opensmell','restore-analysis',source,'--output-directory',target],expected=1)
        assert not target.exists()
    result={'result':'passed','cases':results,'exact_original_files_and_csv':True,
            'passive_cli_api_reanalysis':True,'missing_originals_and_stale_refused':True,
            'standalone_html_exact_original_after_move':True,'collision_preserved':True,'physical_validation':False}
    (output/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
