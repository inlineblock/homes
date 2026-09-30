"""Actual 18-inch carcass dressing variants with measured open-state geometry.

Blender -b --factory-startup --python tools/library/publish_shallow_dressing.py
Blender -b --factory-startup --python tools/library/publish_shallow_dressing.py -- --verify
"""
from pathlib import Path
import hashlib
import json
import sys
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/library')]
from common import geometry as g
from common.timber_materials import grain_uv
from publish_dressing_modules import palette, shell, rod
from publish_modular_courtyard_seating import studio
SPECS={'oak-dressing-drawers-shelves-24in-18in-deep':'drawers','oak-ventilated-hamper-24in-18in-deep':'hamper'}
WIDTH=.6096
DEPTH=.4572
HEIGHT=2.4384
TRAVEL=.3556
GENERATOR='tools/library/publish_shallow_dressing.py'

def box(name,location,size,material,bevel=.0015):
    return g.box(name,[v/g.F for v in location],[v/g.F for v in size],material,bevel/g.F)

def bounds(collection):
    points=[obj.matrix_world@Vector(v) for obj in collection.all_objects if obj.type=='MESH' for v in obj.bound_box]
    return {'min':[min(p[i] for p in points) for i in range(3)],'max':[max(p[i] for p in points) for i in range(3)]}

def build(slug,kind,state):
    collection=g.collection(slug+' | '+state+' | v001')
    materials=palette();shell(materials,d=DEPTH,h=HEIGHT)
    moving=[]
    def moving_box(name,location,size,finish,bevel=.0015):
        obj=box(name,location,size,finish,bevel);moving.append(obj);obj['moving_front']=True;return obj
    def handle(height):
        obj=rod('Bronze pull',(-.095,-.266,height),(.095,-.266,height),.006,materials['metal']);moving.append(obj)
        for x in (-.08,.08):moving.append(rod('Pull standoff',(x,-.242,height),(x,-.266,height),.005,materials['metal']))
    if kind=='drawers':
        for center in (.23,.47,.71):
            moving_box('Drawer front',(0,-.235,center),(.57,.024,.226),materials['oak'])
            moving_box('Actual shortened drawer floor',(0,-.013,center-.075),(.51,.36,.016),materials['oak'])
            for x in (-.247,.247):moving_box('Actual shortened drawer side',(x,-.013,center-.013),(.016,.36,.14),materials['oak'])
            for y in (-.185,.159):moving_box('Drawer box end',(0,y,center-.013),(.48,.016,.14),materials['oak'])
            handle(center+.04)
    else:
        for x in (-.281,.281):moving_box('Hamper front stile',(x,-.235,.48),(.018,.025,.744),materials['oak'])
        for z in (.12,.84):moving_box('Hamper front rail',(0,-.235,z),(.544,.025,.023),materials['oak'])
        for index in range(17):moving_box('Actual ventilation slat',(0,-.235,.155+index*.040),(.544,.022,.023),materials['oak'])
        moving_box('Shortened hamper platform',(0,-.015,.14),(.51,.35,.022),materials['oak'])
        for x in (-.245,.245):moving_box('Open liner side',(x,-.015,.445),(.01,.32,.57),materials['linen'],.003)
        for y in (-.170,.140):moving_box('Open liner end',(0,y,.445),(.48,.01,.57),materials['linen'],.003)
        moving_box('Open liner bottom',(0,-.015,.163),(.48,.31,.012),materials['linen'])
        handle(.782)
    for z in (.92,1.32,1.72,2.12):box('Reachable folded storage shelf',(0,.006,z),(.5736,.4072,.0198),materials['oak'])
    for x in (-.267,.267):box('Fixed concept runner',(x,-.013,.19),(.012,.37,.02),materials['metal'])
    if state=='open':
        for obj in moving:obj.location.y-=TRAVEL
    for obj in collection.all_objects:
        if obj.type=='MESH' and materials['oak'] in list(obj.data.materials):grain_uv(obj)
    bpy.context.view_layer.update()
    return collection

def publish():
    for slug,kind in SPECS.items():
        folder=ROOT/'library/cabinetry'/slug/'v001'
        if (folder/'asset.json').exists():continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        states={};state_bounds={}
        for state in ('closed','open'):
            collection=build(slug,kind,state);states[state]=collection.name;state_bounds[state]=bounds(collection)
        folder.mkdir(parents=True,exist_ok=True)
        for library in bpy.data.libraries:library.filepath=bpy.path.relpath(library.filepath,start=str(folder))
        bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(folder/(slug+'.blend')))
        measured=state_bounds['closed']
        parent='oak-dressing-drawers-shelves-2ft' if kind=='drawers' else 'oak-ventilated-hamper-2ft'
        manifest={'schema_version':1,'id':'cabinetry/'+slug,'version':'v001','name':slug.replace('-',' '),'units':'meters',
                  'dimensions_m':[measured['max'][i]-measured['min'][i] for i in range(3)],'bounds_m':measured,'state_bounds_m':state_bounds,
                  'nominal_carcass_dimensions_m':[WIDTH,DEPTH,HEIGHT],'blender':{'collection':states['closed'],'states':states},
                  'placement':{'origin':'Floor center nominal carcass XY Z0','front_direction':'-Y','up':'Z','allowed_scaling':'Rigid placement/rotation only; scale1'},
                  'derived_from':{'id':'cabinetry/'+parent,'version':'v001','changes':'Actual newly authored18in side/back/shelf panels and shortened drawer boxes or liner.24in width and full8ft tower; original34in hamper becomes8ft shelf tower. Same original bronze handle shape; no matrix scaling.'},
                  'dependencies':[{'id':'materials/coastal-white-oak','version':'v001'}],
                  'installation':{'mounting':'Level floor, host anti-tipfixing and tolerances','operating_envelope':{'modeled_states':['closed','open'],'intended_front_travel_m':TRAVEL,'operator_depth_beyond_open_front_m':.600,'reserve_front_access_m':TRAVEL+.600,'basis':'Actual original moving boxes shifted14in; separate600mm concept standing allowance; no manufacturer/hardware claim','host_open_state_checked':False},'service_requirements':['Host validates wall restraint, runner selection/loading, removal and usable standing space. Open front operation is not a simultaneous passing route.']},
                  'license':'CC-BY-4.0','rights':'Original Homes project geometry; attribution Homes project contributors',
                  'source':{'kind':'original','generator':GENERATOR,'command':'Blender -b --factory-startup --python '+GENERATOR},'software':{'blender':bpy.app.version_string},
                  'files':{'blender':slug+'.blend','preview':'preview.png','open_preview':'preview-open.png','validation':'validation.json'}}
        (folder/'asset.json').write_text(json.dumps(manifest,indent=2)+'\n')
        (folder/'README.md').write_text('# '+manifest['name']+'\n\n18in carcassdepth plus separatepullprojection. Actualclosed/open geometry, scale1. [Manifest](asset.json).\n\n![Closed](preview.png)\n![Open](preview-open.png)\n')

def verify():
    for slug in SPECS:
        folder=ROOT/'library/cabinetry'/slug/'v001';meta=json.loads((folder/'asset.json').read_text())
        for state in ('closed','open'):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            with bpy.data.libraries.load(str(folder/meta['files']['blender']),link=True) as (source,target):target.collections=[meta['blender']['states'][state]]
            collection=target.collections[0]
            instance=bpy.data.objects.new('Fresh linked dressing instance',None);instance.instance_type='COLLECTION';instance.instance_collection=collection;bpy.context.scene.collection.objects.link(instance)
            bpy.context.view_layer.update();actual=bounds(collection)
            assert max(abs(actual[k][i]-meta['state_bounds_m'][state][k][i]) for k in ('min','max') for i in range(3))<.0001
            assert all(Path(bpy.path.abspath(library.filepath)).exists() for library in bpy.data.libraries)
            assert abs(meta['state_bounds_m']['closed']['min'][1]-meta['state_bounds_m']['open']['min'][1]-TRAVEL)<.0001
            studio(folder,HEIGHT,Vector((0,0,HEIGHT/2)),'preview.png' if state=='closed' else 'preview-open.png')
        (folder/'validation.json').write_text(json.dumps({'fresh_linked_states':True,'state_bounds_verified':True,'actual_travel_verified_m':TRAVEL,'dependencies_resolved':True,'CPU_previews':True,'host_integration_checked':False,'native_sha256':hashlib.sha256((folder/meta['files']['blender']).read_bytes()).hexdigest()},indent=2)+'\n')

if __name__=='__main__':verify() if '--verify' in sys.argv else publish()
