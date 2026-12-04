"""Explicit local pinned-workbook -> extracted caller CSV comparison proof.

No download, source redistribution, physical transport or optional science library.
The SDK wheel/npm packages are installed locally; Python build dependencies are
inherited, not a clean dependency-closure claim. Caller supplies the exact source.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import venv
import zipfile

from .npm_command import npm_command


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    p.add_argument('--workbook',type=Path,required=True,help='Exact local Keller/Vosshall publisher supplement; never fetched')
    p.add_argument('--output',type=Path,required=True,help='NEW local evidence directory; contains supplied historical data')
    a=p.parse_args()
    archive=a.archive.resolve(strict=True);workbook=a.workbook.resolve(strict=True)
    output=a.output.absolute();output.mkdir(parents=True,exist_ok=False)
    result={'result':'incomplete','physical_validation':False,'commands':[],
            'scope':'Caller-supplied historical source; software execution produces no new measurement.'}
    def save(): (output/'result.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    save()
    try:
        kit=output/'kit';kit.mkdir()
        with zipfile.ZipFile(archive) as z:
            names=z.namelist()
            if len(set(names))!=len(names) or any(not (kit/n).resolve().is_relative_to(kit) for n in names):
                raise ValueError('Unsafe/duplicate archive paths')
            z.extractall(kit)
        env={k:v for k,v in os.environ.items() if k not in {'PYTHONPATH','PYTHONHOME','NODE_PATH','NODE_OPTIONS'}}
        env['PYTHONDONTWRITEBYTECODE']='1'
        environment=output/'venv';venv.EnvBuilder(with_pip=True,system_site_packages=True).create(environment)
        python=environment/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
        def run(command,expected=0):
            r=subprocess.run([str(x) for x in command],cwd=kit,env=env,capture_output=True,text=True,timeout=180)
            result['commands'].append({'command':[str(x) for x in command],'expected':expected,
                                       'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr});save()
            if r.returncode!=expected:raise RuntimeError('Unexpected command result; inspect retained evidence')
            return r.stdout
        wheel,=(kit/'packages').glob('*.whl')
        run([python,'-m','pip','install','--no-index','--no-deps','--ignore-installed',wheel])
        location=run([python,'-I','-c','import opensmell; print(opensmell.__file__)']).strip()
        if not Path(location).is_relative_to(environment):raise ValueError('SDK not loaded from installed wheel')
        npm=npm_command()
        if not npm:raise ValueError('npm required for this explicit interlanguage software proof')
        run([*npm,'install','--offline','--ignore-scripts','--no-save','--no-audit','--no-fund','--package-lock=false',*sorted((kit/'packages').glob('*.tgz'))])
        prepared=output/'prepared source'
        run([python,'-I','-m','opensmell','prepare-keller-reference',workbook,'--observations','2500','2504','--output-directory',prepared])
        declaration=json.loads((prepared/'source.json').read_bytes())
        csv_raw=(prepared/'observations.csv').read_bytes();source_raw=(prepared/'source.json').read_bytes()
        if declaration['original']['sha256']!='efcb1b07558431c869c5578abcd3fa1e4405a38cc68a8b1c1621594c673d9f62':
            raise ValueError('Expected existing pinned source contract')
        workspace=output/'caller workspace'
        choices=['--csv',prepared/'observations.csv','--source',prepared/'source.json',
                 '--profile',kit/'profiles/comparison.json','--csv-selection','1','1','urn:caller:publisher:A',
                 '--csv-selection','2','1','urn:caller:publisher:B']
        run([python,'try_kit.py','--comparison',*choices,'--duration','.1','--simulate','--output-directory',workspace])
        record=json.loads((workspace/'workspace.json').read_bytes())
        if record['analysis']!={n:{'status':'partial','measurement_counts':[8,5,0]} for n in ('python','node')}:
            raise ValueError('Historical publisher observation analysis differs from explicit selection')
        for name,raw in [('original.csv',csv_raw),('source.json',source_raw)]:
            if (workspace/'inputs'/name).read_bytes()!=raw:raise ValueError('Caller input bytes changed')
        for i,value in enumerate((.26,.39,.26),1):
            if json.loads((workspace/'dossier'/f'plan-{i:03d}.json').read_bytes())['plan']['commands']!=[{'channel':0,'intensity':value}]:
                raise ValueError('Explicit publisher plan differs')
        for name in ('python','node'):
            receipt=json.loads((workspace/'reports'/f'{name}.json').read_bytes())
            steps=receipt['sequence']['steps'] if name=='python' else receipt['steps']
            if [s['state'] for s in steps]!=['completed']*3:raise ValueError('Software comparison did not complete')
        if (workspace/'analysis/python/measurements.csv').read_bytes()!=(workspace/'analysis/node/measurements.csv').read_bytes():
            raise ValueError('Python/Node passive numeric views differ')
        shutil.rmtree(prepared)
        moved=output/'caller moved';shutil.move(workspace,moved)
        run([python,'-I','-m','opensmell','extract-keller-source',moved/'inputs/observations.osmell','--output',output/'recovered.csv'])
        if (output/'recovered.csv').read_bytes()!=csv_raw:raise ValueError('Whole CSV recovery changed bytes')
        run([python,'-I','-m','opensmell','analyze-experiment',moved/'dossier','--report',moved/'reports/node.json',
             '--observations',moved/'inputs/observations.osmell','--bindings',moved/'inputs/associations.csv',
             '--output-directory',output/'reanalyzed'],expected=3)
        if (output/'reanalyzed/measurements.csv').read_bytes()!=(moved/'analysis/node/measurements.csv').read_bytes():
            raise ValueError('Moved historical analysis changed')
        result.update(result='passed',archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
                      workbook_sha256=declaration['original']['sha256'],source_indices=[2500,2504],
                      prepared_csv_sha256=hashlib.sha256(csv_raw).hexdigest(),CH0=[.26,.39,.26],
                      measurement_counts=[8,5,0],same_numeric_csv=True,exact_csv_declaration=True,
                      moved_removed_originals_recovered_reanalyzed=True,installed_sdk=location,
                      dependency_scope='Build Python dependencies inherited; no clean closure or independent adoption claim')
        save();print(json.dumps({k:v for k,v in result.items() if k!='commands'}))
    except Exception as error:
        result['error']=str(error);save();raise


if __name__=='__main__':main()
