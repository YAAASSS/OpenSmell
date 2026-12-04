"""Extract/install a local kit and verify caller sensor data, without hardware.

Python build dependencies inherited. No download/corpus embedded in this tool.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import venv
import zipfile
from .npm_command import npm_command
from .sensor_import_proof import verify


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    p.add_argument('--output',type=Path,required=True,help='NEW local evidence directory; may contain caller selected source records')
    p.add_argument('--batch-file',type=Path)
    p.add_argument('--source',type=Path)
    p.add_argument('--batch',type=int,default=1)
    p.add_argument('--rows',type=int,nargs='+',default=[2,1])
    a=p.parse_args()
    if (a.batch_file is None)!=(a.source is None):p.error('Caller --batch-file and --source required together')
    archive=a.archive.resolve(strict=True);output=a.output.resolve();output.mkdir(parents=True,exist_ok=False)
    kit=output/'kit';kit.mkdir()
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        if len(set(names))!=len(names) or any(not (kit/n).resolve().is_relative_to(kit) for n in names):raise ValueError('Unsafe/duplicate ZIP paths')
        z.extractall(kit)
    env={k:v for k,v in os.environ.items() if k not in {'PYTHONPATH','PYTHONHOME','NODE_PATH','NODE_OPTIONS'}}
    env['PYTHONDONTWRITEBYTECODE']='1'
    environment=output/'venv';venv.EnvBuilder(with_pip=True,system_site_packages=True).create(environment)
    python=environment/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    def run(command,expected=0):
        r=subprocess.run([str(x) for x in command],cwd=kit,env=env,capture_output=True,text=True,timeout=180)
        if r.returncode!=expected:raise RuntimeError(f'{command}: {r.returncode}\n{r.stdout}\n{r.stderr}')
        return r.stdout
    wheel,=(kit/'packages').glob('*.whl')
    run([python,'-m','pip','install','--no-index','--no-deps','--ignore-installed',wheel])
    location=run([python,'-I','-c','import opensmell; print(opensmell.__file__)']).strip()
    if not Path(location).is_relative_to(environment):raise ValueError('SDK not loaded from installed wheel')
    npm=npm_command()
    if not npm:raise ValueError('npm required for this selected interlanguage proof')
    run([*npm,'install','--offline','--ignore-scripts','--no-save','--no-audit','--no-fund','--package-lock=false',*sorted((kit/'packages').glob('*.tgz'))])
    result=verify(kit,python,output/'sensor',run,data=a.batch_file.resolve(strict=True) if a.batch_file else None,
                  source=a.source.resolve(strict=True) if a.source else None,batch=a.batch,rows=a.rows)
    result['installed_sdk']=location;result['dependency_scope']='Build dependencies inherited; no clean closure or independent adoption claim'
    (output/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
