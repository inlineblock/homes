"""Independent measured checks for an explicitly pinned Compact A native candidate.

Run in fresh Blender with --model PATH --sha256 HASH after Blender's --.
This writes an isolated work receipt, never a canonical model or validation file.
Conservative operating-volume intersections require review; they do not certify
manufacturer installation, acoustic isolation, engineering or building codes.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
FOOT = .3048


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', type=Path, required=True)
    parser.add_argument('--sha256', required=True)
    parser.add_argument('--output', type=Path, default=ROOT/'homes/eichler-twin-gables/outputs/work/compact-qa/geometry.json')
    return parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])


def mesh_record(instance, depsgraph):
    evaluated = instance.object.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        mesh.calc_loop_triangles()
        vertices = [instance.matrix_world @ vertex.co / FOOT for vertex in mesh.vertices]
        triangles = [tuple(triangle.vertices) for triangle in mesh.loop_triangles]
    finally:
        evaluated.to_mesh_clear()
    if not vertices:
        return None
    host = instance.parent.original if instance.is_instance and instance.parent else instance.object.original
    return dict(host=host.name, name=instance.object.original.name,
                asset=host.get('shared_asset_id', ''), vertices=vertices,
                triangles=triangles, bounds=([min(v[i] for v in vertices) for i in range(3)],
                                          [max(v[i] for v in vertices) for i in range(3)]))


def combined_bounds(records):
    return ([min(record['bounds'][0][axis] for record in records) for axis in range(3)],
            [max(record['bounds'][1][axis] for record in records) for axis in range(3)])


def make_tree(records):
    vertices, triangles = [], []
    for record in records:
        offset = len(vertices)
        vertices.extend(record['vertices'])
        triangles.extend(tuple(index+offset for index in face) for face in record['triangles'])
    return BVHTree.FromPolygons(vertices, triangles, all_triangles=True) if vertices else None


def box_tree(bounds):
    lower, upper = bounds
    vertices = [(x,y,z) for z in [lower[2],upper[2]] for y in [lower[1],upper[1]] for x in [lower[0],upper[0]]]
    faces = [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    return BVHTree.FromPolygons(vertices, faces)


def volumes_overlap(bounds, other):
    return all(min(bounds[1][axis],other[1][axis])-max(bounds[0][axis],other[0][axis]) > .015 for axis in range(3))


def main():
    args = arguments()
    digest = hashlib.sha256(args.model.read_bytes()).hexdigest()
    if digest != args.sha256:
        raise RuntimeError('Candidate hash differs from the requested native model')
    bpy.ops.wm.open_mainfile(filepath=str(args.model.resolve()))
    depsgraph = bpy.context.evaluated_depsgraph_get()
    records = []
    for instance in depsgraph.object_instances:
        if instance.object.type == 'MESH':
            record = mesh_record(instance,depsgraph)
            if record:
                records.append(record)
    hosts = {}
    for record in records:
        hosts.setdefault(record['host'],[]).append(record)
    checks = []

    def check(name, measured, passed, basis):
        checks.append(dict(name=name,measured=measured,passed=bool(passed),basis=basis))

    def select(fragment):
        return [record for record in records if fragment.lower() in record['host'].lower()]

    def bounds(fragment):
        selected = select(fragment)
        if not selected:
            raise RuntimeError('Missing actual evaluated mesh: '+fragment)
        return combined_bounds(selected)

    plates = [record for record in records if bpy.data.objects[record['host']].get('area_plate')]
    area = sum((record['bounds'][1][0]-record['bounds'][0][0])*(record['bounds'][1][1]-record['bounds'][0][1]) for record in plates)
    check('Measured enclosed planning floor area',round(area,3),abs(area-2920)<.05,'Four actual evaluated floor meshes; wall allowances included; court, terraces, parking and overhang excluded.')

    for side in ['West','East']:
        walls = [record for record in select(side+' gallery partition') if 'lintel' not in record['host'] and record['bounds'][0][2]<.05]
        frames = [record for record in select(side+' gallery') if 'mullion' in record['host']]
        if walls and frames:
            wall, frame = combined_bounds(walls), combined_bounds(frames)
            clear = frame[0][0]-wall[1][0] if side=='West' else wall[0][0]-frame[1][0]
            check(side+' finished gallery',round(clear*12,3),clear>=5-.015,'Evaluated fixed partition and full projected courtyard frame geometry, including parked track casing.')
        bed = bounds(side+' primary king bed')
        bedroom_wall = bounds(side+' bedroom services')
        room_depth = bedroom_wall[0][1]-.75
        check(side+' bedroom retained bed-arrangement depth',round(room_depth,3),abs(room_depth-13)<.02,'Actual service partition finish face to agreed .75ft front finished face; bed itself measured separately.')
        check(side+' bed headboard backing',dict(bed_bounds_ft=bed,gap_ft=round(bed[0][0]-.75 if side=='West' else 63.25-bed[1][0],3)),abs(bed[0][0]-.75 if side=='West' else 63.25-bed[1][0])<.2,'Actual linked bed mesh extreme at solid exterior headboard wall; aesthetic alignment requires image review.')
        hang=bounds(side+' WIC hanging'); mixed=bounds(side+' WIC mixed storage')
        aisle=mixed[0][0]-hang[1][0] if side=='West' else hang[0][0]-mixed[1][0]
        check(side+' dressing closed-front aisle',round(aisle*12,3),aisle>=4-.015,'Actual evaluated side storage including pulls; nominal 8x9 room still requires finished wall/door confirmation.')
        drawers=[record for record in select(side+' WIC') if 'drawer' in record['name'].lower() and 'front' in record['name'].lower()]
        check(side+' dressing operable drawer evidence',len(drawers),bool(drawers),'Actual linked drawer-front mesh presence; dynamic travel is reported separately, not inferred from host boxes.')

    for side in ['West','East']:
        side_wall=bounds(side+' WC side')
        divider=bounds(side+' dressing bath')
        front=bounds(side+' WC front')
        rear=bounds('West bath office' if side=='West' else 'East bath pantry')
        width=divider[0][0]-side_wall[1][0] if side=='West' else side_wall[0][0]-divider[1][0]
        depth=rear[0][1]-front[1][1]
        fixture=bounds(side+' enclosed bidet toilet')
        standing=fixture[0][1]-front[1][1]
        check(side+' compact WC actual finish faces',dict(width_inches=round(width*12,2),depth_inches=round(depth*12,2),standing_ahead_inches=round(standing*12,2)),width>=3.5-.015 and depth>=5.5-.015 and standing>=2-.015,'Actual evaluated compartment walls and bidet fixture bounds; standing allowance is a concept reservation, product and code unresolved.')

    cooking=bounds('Continuous cooking worktop'); island=bounds('Island preparation and seating stone')
    check('Kitchen stone-to-stone working aisle inches',round((cooking[0][0]-island[1][0])*12,3),cooking[0][0]-island[1][0]>=4,'Evaluated beveled worktop extremes.')
    pantry=bounds('Butler island fitted prep top'); wet=bounds('Pantry continuous corner prep connection' if select('Pantry continuous corner prep connection') else 'Pantry prep continuous fitted worktop'); shelves=bounds('Pantry east food shelf')
    west_aisle=pantry[0][0]-wet[1][0];east_aisle=shelves[0][0]-pantry[1][0]
    check('Pantry actual west work aisle inches',round(west_aisle*12,3),west_aisle>=3.5-.015,'Evaluated worktop extremes including overhangs.')
    check('Pantry actual east shelf aisle inches',round(east_aisle*12,3),east_aisle>=37/12-.015,'Evaluated shelf mesh and island stone extreme; 12in shelf expected.')
    check('Pantry shelf actual depth inches',round((shelves[1][0]-shelves[0][0])*12,3),shelves[1][0]-shelves[0][0]<=1+.015,'Measured evaluated shelf depth, never scaled nominal module claim.')
    laundry=bounds('Laundry stain continuous fitted worktop')
    opposing=select('Laundry small folding surface')+select('Laundry enclosed household supplies')
    if opposing:
        other=combined_bounds(opposing)
        gap=laundry[0][0]-other[1][0]
    else:
        gap=laundry[0][0]-44.75
    check('Laundry wet-wall operator route inches',round(gap*12,3),gap>=3-.015,'Actual sink worktop versus opposing installed fixed geometry, or west finished wall if removed.')
    machines=[record for record in records if record['asset'].startswith('appliances/premium-stacked-laundry') and 'front sheet with real drum opening' in record['name'].lower()]
    check('Actual laundry machine mesh evidence',[dict(host=record['host'],mesh=record['name']) for record in machines],len(set((record['host'],record['name']) for record in machines))>=4,'Both evaluated linked stacks must expose washer and dryer meshes; not count host labels.')

    # Upper-level rays cross each real room boundary below the pitched lining.
    architecture=[record for record in records if not record['asset'] and bpy.data.objects[record['host']].get('enclosure_to_roof')]
    enclosure=make_tree(architecture)
    rays=[]
    for x in [2,6,12.5,18,46,51.5,58,62]:
        for y in [14,26.5,35.5]:
            ceiling=17.725-abs(x-(12.5 if x<25 else 51.5))*(5.6/12.5)
            z=min(ceiling-.15,12.5)
            hit=enclosure.ray_cast(Vector((x,y-.6,z)),Vector((0,1,0)),1.2) if enclosure else (None,None,None,None)
            rays.append(dict(x_ft=x,y_ft=y,z_ft=round(z,3),blocked=hit[0] is not None))
    # Only actual separation spans belong to this check; gaps beyond room ends are not walls.
    expected=[ray for ray in rays if (ray['y_ft']==14 and (ray['x_ft']<=19.25 or ray['x_ft']>=44.75)) or (ray['y_ft']==35.5 and ray['x_ft']<=19.25) or (ray['y_ft']==26.5 and (ray['x_ft']<=11 or ray['x_ft']>=53))]
    for x in [12.5,51.5]:
        hit=enclosure.ray_cast(Vector((x,13.4,15)),Vector((0,1,0)),1.2) if enclosure else (None,None,None,None)
        expected.append(dict(x_ft=x,y_ft=14,z_ft=15,blocked=hit[0] is not None))
    check('Upper room separation sampled geometry',expected,all(ray['blocked'] for ray in expected),'BVH rays through actual roof-height partition meshes below lining; finite geometric isolation check, no acoustic performance claim.')

    clear_heights=[]
    for name,x,y,target in [('West ensuite',5,21,10),('East ensuite',59,21,10),('West dressing',15,19,10),('East dressing',49,19,10),('Office',16,30,10),('Entry',32,4,12),('Dining',32,30,12),('West primary vault',12.5,5,13),('East primary vault',51.5,5,13),('Living vault',12.5,43,13),('Kitchen vault',51.5,47,13)]:
        hit,location,_,_,obj,_=bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((x*FOOT,y*FOOT,5.5*FOOT)),Vector((0,0,1)),distance=20*FOOT)
        height=location.z/FOOT if hit else None
        clear_heights.append(dict(room=name,height_ft=round(height,3) if height else None,first_fixed_mesh=obj.name if hit else None,minimum_ft=target))
    check('Sampled actual room finished overhead geometry',clear_heights,all(item['height_ft'] is not None and item['height_ft']>=item['minimum_ft']-.02 for item in clear_heights),'Native upward rays include covers and actual lighting; finite sample locations, no whole-room headroom or structural claim.')

    floor=bounds('West wing framed subfloor'); ground=bounds('West wing crawlspace sealed ground concept')
    joists=select('floor joist')
    underside=min([floor[0][2]]+[record['bounds'][0][2] for record in joists])
    crawl_clear=underside-ground[1][2]
    check('Crawlspace lowest modeled floor structure clear feet',round(crawl_clear,3),crawl_clear>=3.1-.02,'Actual evaluated joist/subfloor bottom minus sealed ground top; services may reduce clearance later.')
    controls=[obj for obj in bpy.context.scene.objects if 'control_height_ft' in obj]
    check('Normal shade control reachable reservations',dict(count=len(controls),height_ft=[round(obj.location.z/FOOT,3) for obj in controls]),len(controls)>=6 and all(2.5<=obj.location.z/FOOT<=4 for obj in controls),'Measured modeled wall/bedside control reservations; selected equipment and wiring remain unresolved.')
    shade_hosts=[obj for obj in bpy.context.scene.objects if obj.get('shading_group')=='gable']
    check('Gable shade native operating variants',dict(instances=len(shade_hosts),closed_variants=[obj.get('closed_state') for obj in shade_hosts]),len(shade_hosts)==8 and all(obj.get('closed_state') for obj in shade_hosts),'Saved native open-state geometry linked; closed-state fit and light/privacy require separate variant geometry and images.')
    # Fridge actual mesh envelope and aligned upper cabinet evidence.
    fridge=bounds('Flush integrated 48 inch refrigerator freezer');upper=bounds('Full depth refrigerator upper cabinet')
    check('Flush fridge upper front alignment inches',round(abs(fridge[1][1]-upper[1][1])*12,3),abs(fridge[1][1]-upper[1][1])<=.06,'Actual evaluated closed panels including handle projection, conservative .72in tolerance.')

    court_arrivals=[]
    for side,plane in [('West',25),('East',39)]:
        panes=select(side+' gallery court slider')
        intervals=sorted((record['bounds'][0][1],record['bounds'][1][1]) for record in panes if 'glazing' in record['host'])
        merged=[]
        for lower,upper in intervals:
            if merged and lower<=merged[-1][1]+.01:
                merged[-1][1]=max(merged[-1][1],upper)
            else:
                merged.append([lower,upper])
        track=bounds(side+' gallery court slider continuous upper track')
        gaps=[(track[0][1],merged[0][0])]+[(merged[index][1],merged[index+1][0]) for index in range(len(merged)-1)]+[(merged[-1][1],track[1][1])]
        lower,upper=max(gaps,key=lambda gap:gap[1]-gap[0])
        lower+=.14;upper-=.14
        arrival_clear_upper=min(upper,lower+3)
        arrival_bounds=([plane if side=='West' else plane-3,lower,.15],[plane+3 if side=='West' else plane,arrival_clear_upper,6])
        arrival_tree=box_tree(arrival_bounds)
        obstructions=[]
        for host_name,host_records in hosts.items():
            if not ('Courtyard' in host_name or 'Raised planter' in host_name):
                continue
            if not volumes_overlap(arrival_bounds,combined_bounds(host_records)):
                continue
            inside=any(all(arrival_bounds[0][axis]+.01<vertex[axis]<arrival_bounds[1][axis]-.01 for axis in range(3)) for record in host_records for vertex in record['vertices'])
            if inside or arrival_tree.overlap(make_tree(host_records)):
                obstructions.append(host_name)
        court_arrivals.append(dict(side=side,actual_unfilled_pane_interval_ft=[round(lower,3),round(upper,3)],occupied_pane_intervals_ft=merged,arrival_selected_interval_ft=[round(lower,3),round(arrival_clear_upper,3)],arrival_width_ft=round(arrival_clear_upper-lower,3),arrival_depth_ft=3,mesh_obstructions=obstructions))
    check('Courtyard actual side slider clear arrival',court_arrivals,all(not item['mesh_obstructions'] and item['arrival_width_ft']>=3 for item in court_arrivals),'Open interval derived from actual evaluated glazing-pane intervals, allowing frame noses;3x3ft arrival volume within its lower edge tested against actual courtyard furniture, planting and planter edges. Not a full accessible-route or selected slider approval.')

    court_tree=select('Courtyard lemon tree')
    tree_geometry=make_tree(court_tree)
    tree_collisions=[]
    for host_name,host_records in hosts.items():
        if not ('gallery court slider' in host_name or 'Courtyard sectional' in host_name):
            continue
        if tree_geometry.overlap(make_tree(host_records)):
            tree_collisions.append(host_name)
    check('Courtyard actual tree versus glazing and seating',dict(tree_bounds_ft=combined_bounds(court_tree),triangle_intersections=tree_collisions),not tree_collisions,'Actual evaluated linked citrus triangle BVH versus installed glazed tracks/frames/panes and sectional meshes; mature growth, root containment and climate still unresolved.')

    # Exercise actual editable drawer fronts using their pinned concept travel.
    drawer_results=[]
    for host_name, host_records in hosts.items():
        host=bpy.data.objects.get(host_name)
        if not host or not host.get('shared_asset_id','').startswith('cabinetry/'):
            continue
        fronts=[record for record in host_records if 'drawer' in record['name'].lower() and 'front' in record['name'].lower()]
        if not fronts:
            continue
        fronts += [record for record in host_records if any(part in record['name'].lower() for part in ['pull','handle'])]
        metadata=json.loads((ROOT/'library'/host['shared_asset_id']/host['shared_asset_version']/'asset.json').read_text())
        envelope=metadata.get('installation',{}).get('operating_envelope',{})
        travel=envelope.get('intended_front_travel_m',envelope.get('intended_drawer_travel_m'))
        if travel is None:
            continue
        displacement=host.matrix_world.to_3x3()@Vector((0,-travel/FOOT,0))
        declared_operator=envelope.get('operator_depth_beyond_open_front_m',envelope.get('reserve_front_operator_depth_m',.6))
        operator=host.get('concept_operator_depth_m',declared_operator)/FOOT
        shifted=[]
        for front in fronts:
            vertices=[vertex+displacement for vertex in front['vertices']]
            shifted.append(dict(front,vertices=vertices,bounds=([min(v[i] for v in vertices) for i in range(3)],[max(v[i] for v in vertices) for i in range(3)])))
        open_bounds=combined_bounds(shifted)
        front_tree=make_tree(shifted)
        collisions=[]
        obstacles=[]
        for other_name, other_records in hosts.items():
            if other_name==host_name:
                continue
            if not volumes_overlap(open_bounds,combined_bounds(other_records)):
                continue
            if front_tree.overlap(make_tree(other_records)):
                collisions.append(other_name)
        # Axis-aligned operator reservation follows the actual drawer-facing axis.
        facing=displacement.normalized();axis=0 if abs(facing.x)>.5 else 1
        operator_bounds=[list(open_bounds[0]),list(open_bounds[1])]
        if facing[axis]>0:
            operator_bounds[0][axis]=open_bounds[1][axis];operator_bounds[1][axis]+=operator
        else:
            operator_bounds[1][axis]=open_bounds[0][axis];operator_bounds[0][axis]-=operator
        operator_bounds[0][2]=.15;operator_bounds[1][2]=6
        operator_tree=box_tree(operator_bounds)
        for other_name,other_records in hosts.items():
            if other_name==host_name or not volumes_overlap(operator_bounds,combined_bounds(other_records)):
                continue
            contained_vertex=any(all(operator_bounds[0][axis]+.01<vertex[axis]<operator_bounds[1][axis]-.01 for axis in range(3)) for record in other_records for vertex in record['vertices'])
            if contained_vertex or operator_tree.overlap(make_tree(other_records)):
                obstacles.append(other_name)
        drawer_results.append(dict(host=host_name,travel_inches=round(travel/FOOT*12,2),operator_inches=round(operator*12,2),operator_basis=host.get('operator_allowance_basis','Pinned generic asset reservation'),front_collisions=collisions,operator_intersections=obstacles))
    check('Drawer open-front and concept operator geometry',drawer_results,all(not item['front_collisions'] and not item['operator_intersections'] for item in drawer_results),'Actual evaluated movable drawer fronts translated by pinned asset travel, BVH intersections with installed meshes; conservative operator box, individually operated.')

    pockets=[]
    for leaf in bpy.context.scene.objects:
        if leaf.get('door_operation')!='pocket':
            continue
        leaf_records=hosts.get(leaf.name,[])
        walls=select(leaf['host_wall_name'])
        collisions=make_tree(leaf_records).overlap(make_tree(walls)) if leaf_records and walls else []
        a,b=leaf['opening_a_ft'],leaf['opening_b_ft']
        passage=math.dist(a,b)-leaf['parked_exposed_ft']
        pockets.append(dict(leaf=leaf.name,clear_inches=round(passage*12,2),parked_leaf_wall_triangle_intersections=len(collisions)))
    check('Pocket leaves in real cut cavities',pockets,all(not item['parked_leaf_wall_triangle_intersections'] and item['clear_inches']>=30 for item in pockets),'Actual parked leaf mesh against actual boolean-cut host partition BVH; declared opening endpoints minus measured modeled retrieval nose. Plumbing/electrical services remain unmodeled.')

    # Re-link variants in this disposable process only; never save transient states.
    fridge_host=next(obj for obj in bpy.context.scene.objects if obj.get('shared_asset_id')=='appliances/smoked-oak-integrated-fridge-pair-48in-25in')
    def variant_records(host,state):
        metadata=json.loads((ROOT/'library'/host['shared_asset_id']/host['shared_asset_version']/'asset.json').read_text())
        collection_name=metadata['blender']['states'][state]
        folder=ROOT/'library'/host['shared_asset_id']/host['shared_asset_version']
        with bpy.data.libraries.load(str(folder/metadata['files']['blender']),link=True) as (_,target):
            target.collections=[collection_name]
        previous=host.instance_collection
        host.instance_collection=target.collections[0]
        bpy.context.view_layer.update()
        graph=bpy.context.evaluated_depsgraph_get()
        measured=[]
        for instance in graph.object_instances:
            if instance.object.type!='MESH' or not instance.is_instance or not instance.parent or instance.parent.original!=host:
                continue
            record=mesh_record(instance,graph)
            if record:
                measured.append(record)
        host.instance_collection=previous
        bpy.context.view_layer.update()
        return measured
    fridge_open=variant_records(fridge_host,'open')
    moving=[record for record in fridge_open if any(fragment in record['name'].lower() for fragment in ['leaf','handle','door','pull'])]
    collisions=[]
    fridge_tree=make_tree(moving)
    for other_name, other_records in hosts.items():
        if other_name==fridge_host.name or not volumes_overlap(combined_bounds(moving),combined_bounds(other_records)):
            continue
        if fridge_tree.overlap(make_tree(other_records)):
            collisions.append(other_name)
    open_fridge_bounds=combined_bounds(fridge_open)
    operator_gap=island[0][1]-open_fridge_bounds[1][1]
    check('Fridge actual 110 degree state and operator gap',dict(open_bounds_ft=open_fridge_bounds,leaf_handle_collisions=collisions,operator_inches=round(operator_gap*12,2)),not collisions and operator_gap>=.6/FOOT,'Actual linked open-state leaf/handle triangles checked by BVH; available forward standing depth to actual island stone, .6m concept allowance; intermediate sweep remains untested.')
    closed_shades=[]
    for host in shade_hosts:
        closed=variant_records(host,host['closed_state'])
        cloth=[record for record in closed if 'fabric' in record['name'].lower()]
        if not cloth:
            cloth=closed
        cloth_bounds=combined_bounds(cloth)
        # Every actual fabric vertex must stay inside the two-gable glazing profile.
        outside=[]
        for record in cloth:
            for vertex in record['vertices']:
                center=12.5 if vertex.x<25 else 51.5
                roof_limit=18.5-abs(vertex.x-center)*5.6/12.5-.7
                if vertex.z>roof_limit+.03 or vertex.z<10.2-.03:
                    outside.append(tuple(round(value,3) for value in vertex))
        closed_shades.append(dict(host=host.name,closed_mesh_bounds_ft=cloth_bounds,profile_outliers=len(outside)))
    check('Gable shade actual closed variant profile',closed_shades,all(not item['profile_outliers'] for item in closed_shades),'Fresh linked closed variant evaluated vertices compared to native pitched gable geometry; finite geometric fit, no claimed optical blackout or product approval.')

    if hashlib.sha256(args.model.read_bytes()).hexdigest()!=digest:
        raise RuntimeError('Candidate changed while geometry QA was running; receipt rejected')
    dependencies=[]
    for library in bpy.data.libraries:
        path=Path(bpy.path.abspath(library.filepath)).resolve()
        dependencies.append(dict(path=str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    receipt=dict(dependencies=dependencies,model=str(args.model.resolve()),model_sha256=digest,blender_version=bpy.app.version_string,evaluated_meshes=len(records),checks=checks,failures=[item['name'] for item in checks if not item['passed']],limitations=[
        'Actual mesh evaluation and finite rays establish concept geometry only.',
        'No engineering, acoustic, manufacturer, waterproofing, code or site approval.',
        'Intermediate appliance sweeps, pocket-cavity service conflicts, full occupied routes and optical shade privacy require additional geometry checks and visual review.',
        'No renders inspected by this script; visual QA is a separate gate.'])
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(receipt,indent=2)+'\n')
    print('COMPACT_GEOMETRY_QA',json.dumps(dict(checks=len(checks),failures=receipt['failures'],receipt=str(args.output))),flush=True)
    if receipt['failures']:
        raise RuntimeError('Measured concept checks failed: '+', '.join(receipt['failures']))


if __name__=='__main__':
    main()
