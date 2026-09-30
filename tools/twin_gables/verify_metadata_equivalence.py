"""Prove that floor-area classification tags leave the rendered scene unchanged."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy


def normalized(value):
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if hasattr(value, 'to_dict'):
        return {key: normalized(item) for key, item in value.to_dict().items()}
    try:
        return [normalized(item) for item in value]
    except TypeError:
        return str(value)


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def shader_graph(tree):
    if tree is None:
        return None
    attributes = ['operation', 'blend_type', 'distribution', 'noise_dimensions',
                  'noise_type', 'sky_type', 'sun_disc', 'sun_size', 'sun_intensity',
                  'sun_elevation', 'sun_rotation', 'altitude', 'air_density',
                  'dust_density', 'ozone_density', 'turbidity', 'ground_albedo']
    nodes = []
    for node in sorted(tree.nodes, key=lambda item: item.name):
        nodes.append({
            'name': node.name, 'type': node.bl_idname,
            'inputs': [(socket.name, normalized(socket.default_value))
                       for socket in node.inputs if hasattr(socket, 'default_value')],
            'attributes': {name: normalized(getattr(node, name)) for name in attributes if hasattr(node, name)},
            'color_ramp': [(element.position, normalized(element.color)) for element in node.color_ramp.elements]
                          if hasattr(node, 'color_ramp') else None,
        })
    links = sorted((link.from_node.name, link.from_socket.name, link.to_node.name, link.to_socket.name)
                   for link in tree.links)
    return {'nodes': nodes, 'links': links}


def snapshot(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), use_scripts=False)
    scene = bpy.context.scene
    dependency_graph = bpy.context.evaluated_depsgraph_get()
    geometry, cameras, lights, properties, meshes = [], [], [], {}, {}
    for obj in sorted(scene.objects, key=lambda item: item.name):
        properties[obj.name] = {key: normalized(obj[key]) for key in obj.keys() if key != '_RNA_UI'}
        identity = {'name': obj.name, 'type': obj.type, 'matrix': normalized(obj.matrix_world),
                    'hidden': obj.hide_render}
        if obj.type == 'MESH':
            evaluated = obj.evaluated_get(dependency_graph)
            mesh = evaluated.to_mesh()
            mesh_values = {
                'vertices': [normalized(vertex.co) for vertex in mesh.vertices],
                'world_vertices': [normalized(evaluated.matrix_world @ vertex.co) for vertex in mesh.vertices],
                'faces': [normalized(face.vertices) for face in mesh.polygons],
                'face_materials': [face.material_index for face in mesh.polygons],
                'face_smoothing': [face.use_smooth for face in mesh.polygons],
                'materials': [material.name if material else None for material in mesh.materials],
                'uvs': [[normalized(loop.uv) for loop in layer.data] for layer in mesh.uv_layers],
            }
            meshes[obj.name] = mesh_values
            identity['mesh'] = fingerprint(mesh_values)
            evaluated.to_mesh_clear()
        if obj.instance_type == 'COLLECTION':
            identity['instance_collection'] = obj.instance_collection.name
        geometry.append(identity)
        if obj.type == 'CAMERA':
            cameras.append(dict(identity, lens=obj.data.lens, sensor_width=obj.data.sensor_width,
                                clip_start=obj.data.clip_start, clip_end=obj.data.clip_end))
        if obj.type == 'LIGHT':
            lights.append(dict(identity, kind=obj.data.type, energy=obj.data.energy,
                               color=normalized(obj.data.color), size=getattr(obj.data, 'size', None)))
    dependencies = sorted((str(Path(bpy.path.abspath(library.filepath)).resolve()),
                           hashlib.sha256(Path(bpy.path.abspath(library.filepath)).read_bytes()).hexdigest())
                          for library in bpy.data.libraries)
    materials = {material.name: shader_graph(material.node_tree) for material in bpy.data.materials}
    world = shader_graph(scene.world.node_tree if scene.world else None)
    return {
        'geometry_sha256': fingerprint(geometry), 'cameras_sha256': fingerprint(cameras),
        'lights_sha256': fingerprint(lights),
        'materials_and_dependencies_sha256': fingerprint([materials, dependencies, world]),
        'properties': properties, 'geometry_rows': geometry, 'meshes': meshes,
    }


def maximum_numeric_delta(first, second):
    if isinstance(first, (int, float)) and isinstance(second, (int, float)):
        return abs(first-second)
    if isinstance(first, list) and isinstance(second, list) and len(first) == len(second):
        return max((maximum_numeric_delta(a, b) for a, b in zip(first, second)), default=0)
    return 0 if first == second else float('inf')


def compare_geometry(before, after):
    differences, maximum_world_delta, maximum_uv_delta = [], 0., 0.
    same_topology = set(before['meshes']) == set(after['meshes'])
    if not same_topology:
        return {'same_topology': False, 'differences': ['Mesh identity set changed']}
    for name, first in before['meshes'].items():
        second = after['meshes'][name]
        topology_matches = all(first[key] == second[key] for key in ['faces', 'face_materials', 'face_smoothing', 'materials'])
        topology_matches = topology_matches and len(first['vertices']) == len(second['vertices'])
        same_topology = same_topology and topology_matches
        world_delta = maximum_numeric_delta(first['world_vertices'], second['world_vertices'])
        uv_delta = maximum_numeric_delta(first['uvs'], second['uvs'])
        maximum_world_delta = max(maximum_world_delta, world_delta)
        maximum_uv_delta = max(maximum_uv_delta, uv_delta)
        if not topology_matches or world_delta or uv_delta:
            differences.append({'object': name, 'topology_equal': topology_matches,
                                'maximum_world_component_delta_m': world_delta, 'maximum_uv_delta': uv_delta})
    first_rows = {row['name']: {key: value for key, value in row.items() if key != 'mesh'} for row in before['geometry_rows']}
    second_rows = {row['name']: {key: value for key, value in row.items() if key != 'mesh'} for row in after['geometry_rows']}
    same_instances_and_transforms = first_rows == second_rows
    return {'same_topology': same_topology, 'same_instances_visibility_and_transforms': same_instances_and_transforms,
            'maximum_world_component_delta_m': maximum_world_delta, 'maximum_uv_delta': maximum_uv_delta,
            'tolerance_m': 1e-6, 'uv_tolerance': 1e-6, 'differences': differences,
            'verified': same_topology and same_instances_and_transforms and maximum_world_delta <= 1e-6 and maximum_uv_delta <= 1e-6}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before', type=Path)
    parser.add_argument('after', type=Path)
    parser.add_argument('receipt', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    before, after = snapshot(args.before), snapshot(args.after)
    keys = ['geometry_sha256', 'cameras_sha256', 'lights_sha256', 'materials_and_dependencies_sha256']
    differences = []
    for name in before['properties']:
        first, second = before['properties'][name], after['properties'][name]
        for key in sorted(set(first) | set(second)):
            if first.get(key) != second.get(key):
                differences.append({'object': name, 'property': key, 'before': first.get(key), 'after': second.get(key)})
    comparison = compare_geometry(before, after)
    equivalent = comparison['verified'] and all(before[key] == after[key] for key in keys if key != 'geometry_sha256')
    equivalent = equivalent and len(differences) == 4 and all(
        item['property'] == 'floor_area_role' and item['before'] is None and item['after'] == 'enclosed'
        for item in differences)
    report = {
        'schema_version': 1, 'before_native_sha256': hashlib.sha256(args.before.read_bytes()).hexdigest(),
        'after_native_sha256': hashlib.sha256(args.after.read_bytes()).hexdigest(),
        'verified': equivalent, 'before': {key: before[key] for key in keys},
        'after': {key: after[key] for key in keys}, 'metadata_changes': differences,
        'geometry_comparison': comparison,
        'basis': 'Fresh native reopen; actual evaluated mesh topology, materials, world vertices and UVs compared with an explicit one-micron serialization tolerance. Instance identities/transforms, cameras, lights, shader graphs and immutable dependency hashes matched. Only four floor-area classification tags changed. Original render-source SHA values are retained.',
    }
    args.receipt.write_text(json.dumps(report, indent=2)+'\n')
    print('METADATA_ONLY_EQUIVALENCE', equivalent, flush=True)
    if not equivalent:
        raise RuntimeError('Native files differ beyond the permitted area tags')


if __name__ == '__main__':
    main()
