"""Run current-home native, exact adoption and shared repository gates read-only."""
from pathlib import Path
import hashlib,json,runpy,sys
import bpy

ROOT=Path(__file__).resolve().parents[2]
HOME=ROOT/'homes/eichler-twin-gables'
sys.path[:0]=[str(ROOT/'tools/twin_gables'),str(ROOT/'tools/common')]
runpy.run_path(str(ROOT/'tools/twin_gables/verify.py'),run_name='__main__')
runpy.run_path(str(ROOT/'tools/twin_gables/verify_adoption.py'),run_name='__main__')
from verify_repository import verify_home
report=verify_home(HOME/'project.json')
report['model_sha256']=hashlib.sha256((HOME/'model/eichler-twin-gables.blend').read_bytes()).hexdigest()
(HOME/'model/repository-validation.json').write_text(json.dumps(report,indent=2)+'\n')
print('SCOPED_REPOSITORY_CHECK',report['failures'],flush=True)
if report['failures']:raise RuntimeError(report['failures'])
