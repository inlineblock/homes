"""Compatibility entry point for the current evaluated compact-home verifier."""
import hashlib,runpy,sys
from pathlib import Path
import bpy

native=Path(bpy.data.filepath).resolve()
if not native.is_file():raise RuntimeError('Open the saved native home before functional verification')
receipt=native.parent/'functional-validation.json'
sys.argv=[__file__,'--','--model',str(native),'--sha256',hashlib.sha256(native.read_bytes()).hexdigest(),'--output',str(receipt)]
runpy.run_path(str(Path(__file__).with_name('verify_compact_geometry.py')),run_name='__main__')
