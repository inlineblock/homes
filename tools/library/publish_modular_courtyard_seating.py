"""Original rigid outdoor sectional modules derived from Coastal outdoor sofa.

Blender -b --factory-startup --python tools/library/publish_modular_courtyard_seating.py
Blender -b --factory-startup --python tools/library/publish_modular_courtyard_seating.py -- --verify
"""
from pathlib import Path
import hashlib
import json
import math
import sys
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from common import geometry as g
from common.timber_materials import grain_uv
SLUGS=['oak-outdoor-sectional-armless-36in','oak-outdoor-sectional-corner-36in']
GENERATOR='tools/library/publish_modular_courtyard_seating.py'
SIZE=.9144

def material(slug):
    path=ROOT/'library/materials'/slug/'v001'/(slug+'.blend')
    with bpy.data.libraries.load(str(path),link=True) as (source,target):target.materials=[source.materials[0]]
    return target.materials[0]

def box(name,location,dimensions,finish,bevel=.005):
    obj=g.box(name,[v/g.F for v in location],[v/g.F for v in dimensions],finish,bevel/g.F)
    return obj

def bounds(collection):
    points=[obj.matrix_world@Vector(v) for obj in collection.all_objects if obj.type=='MESH' for v in obj.bound_box]
    return {'min':[min(p[i] for p in points) for i in range(3)],'max':[max(p[i] for p in points) for i in range(3)]}

def build(slug):
    collection=g.collection(slug+' | v001')
    oak=material('coastal-white-oak');fabric=material('woven-oatmeal')
    corner='corner' in slug
    for x in (-.39,.39):
        for y in (-.39,.39):box('Rounded oak foot',(x,y,.14),(.055,.055,.28),oak,.01)
    for y in (-.422,.422):box('Oak apron',(0,y,.29),(SIZE,.055,.12),oak,.015)
    for x in (-.422,.422):box('Oak apron side',(x,0,.29),(.055,SIZE-.11,.12),oak,.015)
    for index in range(9):box('Actual seat support slat',(0,-.36+index*.09,.35),(.82,.07,.025),oak,.005)
    for index in range(9):box('Back individual oak slat',(-.39+index*.0975,-.425,.58),(.045,.05,.56),oak,.009)
    box('Rounded back top rail',(0,-.425,.82),(SIZE,.06,.065),oak,.018)
    if corner:
        for index in range(9):box('Corner side back slat',(-.425,-.39+index*.0975,.58),(.05,.045,.56),oak,.009)
        box('Corner side top rail',(-.425,0,.82),(.06,SIZE,.065),oak,.018)
    cushion_width=.74 if corner else .86
    seat_x=.055 if corner else 0
    box('Tailored neutral seat cushion',(seat_x,.055,.435),(cushion_width,.74,.17),fabric,.045)
    box('Tailored neutral back cushion',(seat_x,-.285,.65),(cushion_width,.16,.36),fabric,.05)
    if corner:box('Corner side neutral back cushion',(-.285,.08,.65),(.16,.70,.36),fabric,.05)
    for obj in collection.all_objects:
        if obj.type=='MESH' and oak in list(obj.data.materials):grain_uv(obj)
    bpy.context.view_layer.update()
    return collection

def publish():
    for slug in SLUGS:
        folder=ROOT/'library/furniture'/slug/'v001'
        if (folder/'asset.json').exists():continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        collection=build(slug)
        measured=bounds(collection)
        folder.mkdir(parents=True,exist_ok=True)
        for library in bpy.data.libraries:library.filepath=bpy.path.relpath(library.filepath,start=str(folder))
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(folder/(slug+'.blend')))
        metadata={'schema_version':1,'id':'furniture/'+slug,'version':'v001','name':slug.replace('-',' '),'units':'meters',
                  'dimensions_m':[measured['max'][i]-measured['min'][i] for i in range(3)],'bounds_m':measured,
                  'blender':{'collection':collection.name},'placement':{'origin':'Floor-center XY Z0','front_direction':'+Y; corner also opens +X with backs -Y/-X','up':'Z','allowed_scaling':'Rigid translation/rotation only, scale1'},
                  'derived_from':{'id':'furniture/coastal-outdoor-sofa','version':'v001','changes':'New true armless and two-back corner modules at36in square; original slatted frame/cushion style retained, white-oak palette adopted; no shared geometry scaled'},
                  'dependencies':[{'id':'materials/'+slug,'version':'v001'} for slug in ['coastal-white-oak','woven-oatmeal']],
                  'license':'CC-BY-4.0','rights':'Original Homes project geometry; attribution Homes project contributors; no third-party CAD',
                  'source':{'kind':'original','generator':GENERATOR,'command':'Blender -b --factory-startup --python '+GENERATOR},
                  'software':{'blender':bpy.app.version_string},'files':{'blender':slug+'.blend','preview':'preview.png','validation':'validation.json'},
                  'installation':{'mounting':'Level courtyard paving; module-to-module fixing selected by host','operating_envelope':{'state':'Fixed seating with removable cushions','front_access_m':.9,'basis':'Original concept reservation','host_open_state_checked':False},'service_requirements':['Cushions remove upward; actual outdoor timber/textile suitability, drainage, weathering and anchoring remain unresolved.']}}
        if 'corner' in slug:
            metadata['files']['assembly_preview']='preview-L-assembly.png'
            metadata['assembly_example']={'armless_count':4,'corner_count':1,'outer_dimensions_m':[2.7432,2.7432],'native_geometry':'Five true linked module instances in publisher verification; host supplies final configuration'}
        (folder/'asset.json').write_text(json.dumps(metadata,indent=2)+'\n')
        (folder/'README.md').write_text('# '+metadata['name']+'\n\nOriginal modular sectional,3ft square atscale1. [Manifest](asset.json).\n\n![Native module](preview.png)\n')

def instance(collection,name,location,rotation=0):
    obj=bpy.data.objects.new(name,None);obj.instance_type='COLLECTION';obj.instance_collection=collection
    bpy.context.scene.collection.objects.link(obj);obj.location=location;obj.rotation_euler.z=rotation
    return obj

def studio(folder,extent,center,filename):
    g.collection('Neutral preview studio')
    finish=g.material('Neutral warm studio',(.32,.34,.32),.9)
    box('Preview floor',(center.x,center.y,-.025),(extent*7,extent*7,.04),finish)
    box('Preview backdrop',(center.x,center.y+extent*2,center.z),(extent*7,.04,extent*7),finish)
    target=center/g.F;scene=bpy.context.scene
    scene.camera=g.camera('Native sectional review',(center+Vector((extent*1.65,-extent*2.6,extent*1.6)))/g.F,target,52)
    g.area('Key',(center+Vector((-extent,-extent*2,extent*2)))/g.F,target,500,extent*2/g.F,(1,1,1))
    g.area('Fill',(center+Vector((extent*2,extent,extent*2)))/g.F,target,350,extent*2/g.F,(1,1,1))
    scene.world=bpy.data.worlds.new('Neutral world');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.35
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=20;scene.cycles.use_denoising=True
    scene.render.threads_mode='FIXED';scene.render.threads=4
    scene.render.resolution_x=800;scene.render.resolution_y=800;scene.render.resolution_percentage=100
    scene.render.filepath=str(folder/filename);bpy.ops.render.render(write_still=True)

def verify():
    for slug in SLUGS:
        folder=ROOT/'library/furniture'/slug/'v001';meta=json.loads((folder/'asset.json').read_text())
        bpy.ops.wm.read_factory_settings(use_empty=True)
        with bpy.data.libraries.load(str(folder/meta['files']['blender']),link=True) as (source,target):target.collections=[meta['blender']['collection']]
        collection=target.collections[0];instance(collection,'Fresh linked module',(0,0,0));bpy.context.view_layer.update()
        actual=bounds(collection)
        assert max(abs(actual[k][i]-meta['bounds_m'][k][i]) for k in ('min','max') for i in range(3))<.0001
        assert all(Path(bpy.path.abspath(library.filepath)).exists() for library in bpy.data.libraries)
        studio(folder,SIZE,Vector((0,0,.42)),'preview.png')
        (folder/'validation.json').write_text(json.dumps({'fresh_linked_instance':True,'bounds_verified':True,'dependencies_resolved':True,'CPU_preview':True,'host_integration_checked':False,'native_sha256':hashlib.sha256((folder/meta['files']['blender']).read_bytes()).hexdigest()},indent=2)+'\n')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    collections={}
    for slug in SLUGS:
        folder=ROOT/'library/furniture'/slug/'v001';meta=json.loads((folder/'asset.json').read_text())
        with bpy.data.libraries.load(str(folder/meta['files']['blender']),link=True) as (source,target):target.collections=[meta['blender']['collection']]
        collections[slug]=target.collections[0]
    armless=collections[SLUGS[0]];corner=collections[SLUGS[1]]
    instance(corner,'North-east corner',(SIZE,SIZE,0),math.pi)
    for offset in (0,-SIZE):
        instance(armless,'North leg',(offset,SIZE,0),math.pi)
        instance(armless,'East leg',(SIZE,offset,0),math.pi/2)
    studio(ROOT/'library/furniture'/SLUGS[1]/'v001',SIZE*3,Vector((0,0,.42)),'preview-L-assembly.png')

if __name__=='__main__':verify() if '--verify' in sys.argv else publish()
