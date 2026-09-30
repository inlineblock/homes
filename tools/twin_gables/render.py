"""Render named draft cameras and explicit operating states without native saves."""
import argparse,sys,json,hashlib
from pathlib import Path
import bpy
from mathutils import Vector
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path(__file__).resolve().parents[1])]
from camera_schedule import VIEWS
from compact_design import SLUG
from assets import asset

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('views',nargs='*')
parser.add_argument('--samples',type=int,default=128)
parser.add_argument('--width',type=int,default=1800)
parser.add_argument('--cpu',action='store_true')
parser.add_argument('--output-dir',type=Path,default=Path(__file__).resolve().parents[2]/'homes'/SLUG/'outputs/work/compact-renders')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
scene=bpy.context.scene
try:
    preferences=bpy.context.preferences.addons['cycles'].preferences
    preferences.compute_device_type='METAL';preferences.get_devices()
    for device in preferences.devices:device.use=device.type=='METAL'
    scene.cycles.device='GPU'
except Exception:scene.cycles.device='CPU'
if args.cpu:
    scene.cycles.device='CPU';scene.render.threads_mode='FIXED';scene.render.threads=8
scene.render.resolution_x=args.width;scene.render.resolution_y=round(args.width*2/3)
scene.render.resolution_percentage=100;scene.cycles.samples=args.samples
args.output_dir.mkdir(parents=True,exist_ok=True)
receipt_path=args.output_dir/'render-receipt.json'
receipt=json.loads(receipt_path.read_text()) if receipt_path.exists() else {'views':{}}
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
for view_name in args.views or VIEWS:
    if view_name not in VIEWS:raise ValueError('Unknown view '+view_name)
    if view_name not in bpy.data.objects:
        from common import geometry as geometry
        from common.geometry import camera
        geometry.collection('10 Draft missing review cameras')
        camera(view_name,*VIEWS[view_name])
    states={};hidden={}
    if view_name=='21-gable-shades-closed':
        for obj in scene.objects:
            if not obj.get('shading_group'):continue
            states[obj.name]=obj.instance_collection
            category,slug=obj['shared_asset_id'].split('/',1)
            obj.instance_collection=asset(category,slug,obj['shared_asset_version'],obj['closed_state'])
    if view_name=='23-crawl-access':
        for obj in scene.objects:
            if obj.name.startswith(('Crawlspace exterior insulated access hatch','Crawl service pit closed ground-level cover')):
                hidden[obj.name]=obj.hide_render;obj.hide_render=True
    if view_name=='22-roof-section':
        for obj in scene.objects:
            groups=[group.name for group in obj.users_collection]
            if any(group.startswith('09 Roof') for group in groups) or obj.name.startswith('Front'):
                hidden[obj.name]=obj.hide_render;obj.hide_render=True
    scene.camera=bpy.data.objects[view_name]
    scene.render.filepath=str(args.output_dir/(view_name+'.png'))
    bpy.ops.render.render(write_still=True)
    receipt['views'][view_name]={'native_sha256':digest(bpy.data.filepath),'render_script_sha256':digest(__file__),'image_sha256':digest(scene.render.filepath),'camera_matrix_world_m':[list(row) for row in scene.camera.matrix_world],'camera_lens_mm':scene.camera.data.lens,'samples':scene.cycles.samples,'resolution':[scene.render.resolution_x,scene.render.resolution_y],'operating_state':'shades-closed' if states else 'crawl-access-open' if view_name=='23-crawl-access' else 'cutaway' if view_name=='22-roof-section' else 'canonical','native_saved':False}
    receipt_path.write_text(json.dumps(receipt,indent=2)+'\n')
    for name,collection in states.items():bpy.data.objects[name].instance_collection=collection
    for name,state in hidden.items():bpy.data.objects[name].hide_render=state
    print('TWIN_RENDER_READY',view_name,flush=True)
