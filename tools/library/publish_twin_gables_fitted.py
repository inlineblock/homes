"""Publish original fitted corner, bath and exact gable-shading concepts.

Blender -b --factory-startup --python tools/library/publish_twin_gables_fitted.py
Blender -b --factory-startup --python tools/library/publish_twin_gables_fitted.py -- --verify
Dimensions are meters. Original generic geometry, never manufacturer CAD.
"""
from pathlib import Path
import json
import hashlib
import math
import sys
import bpy
from mathutils import Vector
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from common import geometry as g
from common.bath_fixtures import build_bath_fixture, _surface
GENERATOR = 'tools/library/publish_twin_gables_fitted.py'
SPECS = {
    'notched-pantry-corner-36in': ('cabinetry', 'pantry'),
    'open-oak-closet-corner-24in': ('cabinetry', 'closet'),
    'compact-bidet-concept': ('fixtures', 'bidet'),
    'back-to-wall-tub-72in': ('fixtures', 'tub'),
    'twin-gable-half-shade-144p6in': ('openings', 'shade'),
    'roller-79p2in-110p4in': ('openings', 'roller'),
    'deck-tub-filler-320': ('fixtures', 'filler'),
}

def box(name, location, size, material, bevel=.002):
    return g.box(name, [v/g.F for v in location], [v/g.F for v in size], material, bevel/g.F)

def polygon_prism(name, polygon, bottom, top, material):
    vertices = [(x,y,z) for z in (bottom,top) for x,y in polygon]
    count = len(polygon)
    faces = [tuple(reversed(range(count))), tuple(range(count, count*2))]
    faces += [(i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name,mesh)
    g.ACTIVE.objects.link(obj)
    return obj

def linked_material(slug):
    path = ROOT / 'library/materials' / slug / 'v001' / (slug+'.blend')
    with bpy.data.libraries.load(str(path),link=True) as (source,target):
        target.materials = [source.materials[0]]
    return target.materials[0]

def corner(kind):
    size = .9144 if kind == 'pantry' else .6096
    depth = .6096 if kind == 'pantry' else .3048
    height = .8763 if kind == 'pantry' else 2.4384
    material = linked_material('smoked-oak' if kind == 'pantry' else 'coastal-white-oak')
    # Rear corner is (0,0); legs project +X and -Y. Notch is real mesh void.
    outline = [(0,0),(size,0),(size,-depth),(depth,-depth),(depth,-size),(0,-size)]
    for z in ([.08,.42,.82] if kind == 'pantry' else [.08,.55,1.05,1.55,2.40]):
        polygon_prism('Continuous accessible L shelf',outline,z,z+.025,material)
    box('Back X leg',(size/2,-.009,height/2),(size,.018,height),material)
    box('Back Y leg',(.009,-size/2,height/2),(.018,size,height),material)
    box('Right end panel',(size-.009,-depth/2,height/2),(.018,depth,height),material)
    box('Left end panel',(depth/2,-size+.009,height/2),(depth,.018,height),material)
    if kind == 'pantry':
        # Two front aperture jambs; intentionally open-front concept allows access.
        box('Notch front X jamb',(depth-.009,-size+.04,height/2),(.018,.08,height),material)
        box('Notch front Y jamb',(size-.04,-depth+.009,height/2),(.08,.018,height),material)
    return {'nominal_size_m':[size,size,height], 'front':'L-shaped fronts toward -Y and +X',
            'opening':'Actual open notch with continuous shelves; no closed diagonal slab',
            'dependencies':[{'id':'materials/'+('smoked-oak' if kind=='pantry' else 'coastal-white-oak'),'version':'v001'}]}

def bidet():
    ceramic = g.material('Original bidet ceramic',(.78,.79,.78),.22)
    seat = g.material('Original bidet seat',(.82,.83,.80),.25)
    # Smooth compact skirt, real hollow bowl; profile meters converted for helper.
    profiles=[(.12,.23,0,-.32),(.17,.28,.04,-.32),(.18,.29,.28,-.32),(.205,.35,.40,-.35),(.202,.347,.425,-.35),(.15,.27,.425,-.35),(.13,.23,.33,-.35),(.06,.10,.25,-.31),(.005,.005,.25,-.31)]
    _surface('Compact skirt and hollow bowl',[[v/g.F for v in p] for p in profiles],ceramic)
    ring=[(.20,.34,.43),(.20,.34,.46),(.15,.27,.46),(.15,.27,.43),(.20,.34,.43)]
    _surface('Annular heated-seat concept',[[v/g.F for v in p] for p in ring],seat,center_y=-.35/g.F,caps=False)
    _surface('Raised compact bidet lid',[[v/g.F for v in p] for p in [(.19,.015,.47, -.04),(.19,.025,1.04,-.04),(.005,.005,1.06,-.04)]],seat)
    metal=g.material('Bidet wash nozzle satin metal',(.4,.43,.44),.25,.75)
    g.rod('Visible retracted wash nozzle',(0,-.11/g.F,.39/g.F),(0,-.20/g.F,.38/g.F),.008/g.F,metal)
    box('Integrated rear wash housing',(0,-.09,.46),(.34,.18,.16),seat,.035)
    box('Reachable side control',( .202,-.18,.43),(.014,.09,.03),seat,.006)
    return {'nominal_size_m':[.424,.70,.54],'front':'-Y','dependencies':[],
            'limitations':'Original integrated bidet visualization; no TOTO branding or commercial specification. Plumbing, power, wash mechanism and selected-product rough-in unresolved.'}

def tub():
    build_bath_fixture('bathtub')
    ceramic = bpy.data.materials.get('Original bath satin white porcelain')
    # Rear deck fills curved-shell-to-wall gap; shell remains hollow below deck.
    outline=[(-.9144,.4572),(.9144,.4572)]
    for i in range(65):
        angle = math.pi*i/64
        outline.append((.909*math.cos(angle),.450*math.sin(angle)))
    deck=polygon_prism('Solid sealed rear deck to wall',outline,.57,.6096,ceramic)
    cutter=g.cyl('Temporary deck penetration',(-.55/g.F,.412/g.F,.60/g.F),.022/g.F,.12/g.F,ceramic,48)
    bore=deck.modifiers.new('Actual filler penetration','BOOLEAN');bore.operation='DIFFERENCE';bore.object=cutter
    bpy.context.view_layer.objects.active=deck
    bpy.ops.object.modifier_apply(modifier=bore.name)
    bpy.data.objects.remove(cutter,do_unlink=True)
    return {'nominal_size_m':[1.8288,.9144,.6096],'front':'-Y', 'dependencies':[],
            'derived_from':{'id':'fixtures/freestanding-tub-72in','version':'v001','changes':'Original shell retained with solid rear infill deck for back-to-wall contact.'},
            'rear_contact_y_m':.4572,'filler_bore_center_m':[-.55,.412,.6096],'filler_bore_radius_m':.022,'drain_status':'Original visible drain cap; through-pipe/plumbing not modeled'}

def shade(state):
    width = 12.05*g.F
    rise = 7*g.F
    fabric = linked_material('woven-oatmeal')
    case = g.material('Gable shade ivory case',(.62,.59,.53),.45)
    right = state.startswith('right')
    closed = state.endswith('closed')
    outer = 1.7*g.F
    for x,top in [(0,rise if right else outer),(width,outer if right else rise)]:
        box('Side tension guide',(x,0,top/2),(.018,.028,top),case)
    # Fixed horizontal sill cassette; concept fabric retracts to sill.
    box('Motor cassette',(width/2,0,.04),(width,.10,.08),case,.008)
    if closed:
        profile = [(0,0),(width,0),(width,outer if right else rise),(0,rise if right else outer)]
        # Explicit thin solid fabric mesh in X/Z; no opacity state trick.
        vertices=[(x,y,z) for y in (-.022,-.019) for x,z in profile]
        mesh=bpy.data.meshes.new('Actual trapezoid opaque shade')
        mesh.from_pydata(vertices,[],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        mesh.materials.append(fabric)
        obj=bpy.data.objects.new('Actual trapezoid opaque shade',mesh)
        g.ACTIVE.objects.link(obj)
    else:
        box('Retracted fabric pack',(width/2,-.02,.10),(width-.02,.015,.08),fabric)
    return {'nominal_size_m':[width,.10,rise], 'front':'-Y','dependencies':[{'id':'materials/woven-oatmeal','version':'v001'}],
            'polygon_xz_m':[[0,0],[width,0],[width,outer if right else rise],[0,rise if right else outer]],
            'limitations':'Motorized tensioned trapezoid concept with sill retraction; selected commercial mechanism, motor sizing, power and controls unresolved. Opaque mesh does not establish tested blackout performance.'}

def roller(state):
    width = 6.6*g.F
    drop = 9.2*g.F
    fabric = linked_material('woven-oatmeal')
    case = g.material('Wide roller ivory case',(.62,.59,.53),.45)
    box('Motorized upper cassette',(0,0,0),(width,.10,.08),case,.008)
    active_drop = drop if state == 'closed' else .12
    box('Actual opaque roller fabric',(0,-.02,-active_drop/2),(width-.012,.003,active_drop),fabric,.0003)
    box('Weighted lower rail',(0,-.02,-active_drop),(width-.012,.024,.018),case,.003)
    for side in (-1,1):
        box('Side privacy guide',(side*(width/2-.009),0,-drop/2),(.018,.024,drop),case)
    return {'nominal_size_m':[width,.10,drop],'front':'-Y','dependencies':[{'id':'materials/woven-oatmeal','version':'v001'}],
            'opening_width_m':width,'full_drop_m':drop,'limitations':'Original motorized roller concept, head-center origin, hangs -Z. Product mechanism, side coverage and tested blackout performance unresolved.'}

def filler():
    metal=g.material('Original tub filler satin bronze',(.28,.20,.10),.30,.78)
    g.cyl('Deck mounting flange',(0,0,.008/g.F),.042/g.F,.016/g.F,metal)
    g.rod('Tub filler riser',(0,0,.008/g.F),(0,0,.24/g.F),.018/g.F,metal)
    g.rod('Tub filler spout',(0,0,.24/g.F),(0,-.32/g.F,.24/g.F),.018/g.F,metal)
    g.rod('Downturned water outlet',(0,-.32/g.F,.24/g.F),(0,-.32/g.F,.21/g.F),.018/g.F,metal)
    box('Mixer control',(.045,0,.13),(.045,.018,.025),metal,.004)
    return {'nominal_size_m':[.085,.36,.258],'front':'-Y','dependencies':[],
            'mounting_datum':'Origin is deck penetration center, Z0 on finished deck, not floor',
            'limitations':'Original unbranded deck tub mixer; host locates on filled rear deck, supplies plumbing/access and verifies selected commercial reach/flow.'}

def bounds(collection):
    points=[obj.matrix_world @ Vector(vertex) for obj in collection.all_objects if obj.type=='MESH' for vertex in obj.bound_box]
    return {'min':[min(p[i] for p in points) for i in range(3)],'max':[max(p[i] for p in points) for i in range(3)]}

def publish():
    for slug,(category,kind) in SPECS.items():
        folder=ROOT/'library'/category/slug/'v001'
        if (folder/'asset.json').exists() and '--revise-candidates' not in sys.argv:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        states=['left-open','left-closed','right-open','right-closed'] if kind=='shade' else ['open','closed'] if kind=='roller' else ['default']
        collections={}
        state_bounds={}
        for state in states:
            name=slug+' | '+state+' | v001'
            collection=g.collection(name)
            metadata=shade(state) if kind=='shade' else roller(state) if kind=='roller' else corner(kind) if kind in ('pantry','closet') else bidet() if kind=='bidet' else filler() if kind=='filler' else tub()
            bpy.context.view_layer.update()
            collections[state]=name
            state_bounds[state]=bounds(collection)
        folder.mkdir(parents=True,exist_ok=True)
        for library in bpy.data.libraries:
            library.filepath=bpy.path.relpath(library.filepath,start=str(folder))
        native=folder/(slug+'.blend')
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(native))
        default=states[0]
        measured=state_bounds[default]
        manifest={'schema_version':1,'id':category+'/'+slug,'version':'v001','name':slug.replace('-',' '),'units':'meters',
                  'dimensions_m':[measured['max'][i]-measured['min'][i] for i in range(3)],'bounds_m':measured,'state_bounds_m':state_bounds,
                  'blender':{'collection':collections[default],'states':collections},
                  'placement':{'origin':'Rear corner floor (0,0,0)' if kind in ('pantry','closet') else 'Rear center floor' if kind=='bidet' else 'Sill outer corner' if kind=='shade' else 'Header center; hangs -Z' if kind=='roller' else 'Deck penetration center' if kind=='filler' else 'Floor center XY','front':metadata.pop('front'),'up':'Z','allowed_scaling':'Rigid placement only; scale1'},
                  'source':{'kind':'original','generator':GENERATOR,'command':'Blender -b --factory-startup --python '+GENERATOR},
                  'license':'CC-BY-4.0','rights':'Original geometry; attribution Homes project contributors; no third-party CAD',
                  'files':{'blender':native.name,'preview':'preview.png','validation':'validation.json'},'software':{'blender':bpy.app.version_string},
                  'installation':{'host_open_state_checked':False,'mounting':'Host resolves support, fixing, power/plumbing and exact selected-product service requirements','operating_envelope':{'basis':'Actual original concept mesh','states':states},'service_reservations_m':{'front_clear':.76,'side_clear_each':.15,'rear_supply_access':.05} if kind=='bidet' else {'host_to_resolve':True}},**metadata}
        if kind in ('shade','roller'):
            manifest['files']['closed_preview']='preview-closed.png'
        if kind=='bidet':
            manifest['installation']['operating_envelope'].update({'modeled_lid_angle_degrees':90,'lid_vertical_reservation_m':1.1,'nominal_size_m_describes_closed_body':True,'state_note':'Raised lid with open annular seat; closed lid alternative not supplied'})
        (folder/'asset.json').write_text(json.dumps(manifest,indent=2)+'\n')
        (folder/'README.md').write_text('# '+manifest['name']+'\n\nOriginal concept geometry, CC BY4.0. [Manifest](asset.json), [native source]('+native.name+'). Scale1. Host installation remains to be checked.\n\n![Native preview](preview.png)\n')
        print('PUBLISHED',slug,flush=True)

def verify():
    for slug,(category,kind) in SPECS.items():
        folder=ROOT/'library'/category/slug/'v001'
        manifest=json.loads((folder/'asset.json').read_text())
        bpy.ops.wm.open_mainfile(filepath=str(folder/(slug+'.blend')))
        bpy.context.view_layer.update()
        assert all(Path(bpy.path.abspath(lib.filepath)).exists() for lib in bpy.data.libraries)
        for state,name in manifest['blender']['states'].items():
            actual=bounds(bpy.data.collections[name])
            assert max(abs(actual[k][i]-manifest['state_bounds_m'][state][k][i]) for k in ('min','max') for i in range(3)) < .0001
        basin_checked = False
        if kind in ('bidet','tub'):
            ray_y=-.35 if kind=='bidet' else 0
            result=bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((0,ray_y,1.2)),Vector((0,0,-1)))
            assert result[0] and result[1].z < (.35 if kind=='bidet' else .20), 'Basin opening blocked at rim'
            basin_checked=True
        opening_checked = False
        if kind in ('pantry','closet'):
            aperture_x = .75 if kind == 'pantry' else .45
            aperture_z = .25 if kind == 'pantry' else .80
            hit = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((aperture_x,-1.2,aperture_z)), Vector((0,1,0)), distance=1.15)
            assert not hit[0], 'Open front is obstructed before rear shelf back'
            opening_checked = True
        for state,name in manifest['blender']['states'].items():
            bpy.data.collections[name].hide_render=state != list(manifest['blender']['states'])[0]
        visible=bpy.data.collections[manifest['blender']['collection']]
        measured=bounds(visible)
        center=Vector([(measured['min'][i]+measured['max'][i])/2 for i in range(3)])
        extent=max(measured['max'][i]-measured['min'][i] for i in range(3))
        g.collection('Preview studio')
        backdrop=g.material('Neutral review studio',(.36,.38,.36),.9)
        box('Neutral floor',(center.x,center.y,measured['min'][2]-.025),(extent*8,extent*8,.04),backdrop)
        box('Neutral backdrop',(center.x,center.y+extent,center.z),(extent*8,.04,extent*8),backdrop)
        scene=bpy.context.scene
        target=center/g.F
        scene.camera=g.camera('Preview',(center+Vector((extent*1.5,-extent*2.6,extent*1.1)))/g.F,target,50)
        g.area('Key',(center+Vector((-extent,-extent*2,extent*2)))/g.F,target,450,extent*2/g.F,(1,1,1))
        g.area('Fill',(center+Vector((extent*2,extent,extent*1.4)))/g.F,target,300,extent*2/g.F,(1,1,1))
        scene.world=bpy.data.worlds.new('Neutral world');scene.world.use_nodes=True
        scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.35
        scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=12
        scene.cycles.use_denoising=True;scene.render.threads_mode='FIXED';scene.render.threads=4
        scene.render.resolution_x=800;scene.render.resolution_y=800;scene.render.resolution_percentage=100
        scene.render.image_settings.file_format='PNG';scene.render.filepath=str(folder/'preview.png')
        bpy.ops.render.render(write_still=True)
        if kind in ('shade','roller'):
            for state,name in manifest['blender']['states'].items():
                bpy.data.collections[name].hide_render=state != ('left-closed' if kind=='shade' else 'closed')
            scene.render.filepath=str(folder/'preview-closed.png')
            bpy.ops.render.render(write_still=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        with bpy.data.libraries.load(str(folder/(slug+'.blend')),link=True) as (source,target):
            target.collections=[manifest['blender']['collection']]
        linked=target.collections[0]
        instance=bpy.data.objects.new('Fresh linked host instance',None)
        instance.instance_type='COLLECTION';instance.instance_collection=linked
        bpy.context.scene.collection.objects.link(instance)
        bpy.context.view_layer.update()
        linked_bounds=bounds(linked)
        assert max(abs(linked_bounds[k][i]-manifest['bounds_m'][k][i]) for k in ('min','max') for i in range(3)) < .0001
        (folder/'validation.json').write_text(json.dumps({'basin_opening_ray_checked':basin_checked,'through_drain_not_modeled':kind in ('bidet','tub'),'fresh_linked_instance_checked':True,'ray_opening_checked':opening_checked,'fresh_reopen':True,'bounds_checked':True,'dependencies_resolved':True,'native_CPU_preview':True,'host_integration_checked':False,'native_sha256':hashlib.sha256((folder/(slug+'.blend')).read_bytes()).hexdigest()},indent=2)+'\n')
        print('VERIFIED',slug,flush=True)

if __name__=='__main__':
    verify() if '--verify' in sys.argv else publish()
