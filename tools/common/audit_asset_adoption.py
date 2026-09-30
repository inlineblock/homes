"""Verify a reopened home's exact native library pins and actual direct adoption.

``audit_asset_adoption()`` is read-only. Running this script directly retains the
original behavior of writing the current home's successful adoption receipt.
"""
import json
from collections import defaultdict
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]


def resolve_library(library):
    """Resolve a Library datablock's path after native reopen.

    Blender normalizes indirect Library.filepath values relative to the open
    main file (verified with Blender 4.5.14). Passing library.parent here applies
    that relative path twice and creates false missing dependencies. The
    ``library=`` argument instead applies to paths *inside* linked datablocks,
    for example an image.filepath relative to image.library.
    """
    assert not library.is_missing, f'Blender reports a missing library: {library.filepath}'
    return Path(bpy.path.abspath(library.filepath)).resolve()


def adopted_dependency_roots(target, manifests, directly_used):
    """Find real adopted roots whose declared dependency chain reaches target.

    Merely loading a library is insufficient. An unused dependency cycle must
    never manufacture adoption evidence, and visited nodes bound valid cycles.
    """
    roots = []
    for root in sorted(directly_used):
        pending, visited = [root], set()
        while pending:
            current = pending.pop()
            if current in visited:
                continue
            visited.add(current)
            for dependency in manifests.get(current, {}).get('dependencies', []):
                if not isinstance(dependency, dict):
                    continue
                child = (dependency.get('id'), dependency.get('version'))
                if child == target:
                    roots.append(root[0])
                    pending.clear()
                    break
                if child in manifests and child not in visited:
                    pending.append(child)
    return roots


def audit_asset_adoption(home=None, *, write_receipt=False):
    home = Path(home) if home is not None else Path(bpy.data.filepath).resolve().parent.parent
    meta = json.loads((home / 'project.json').read_text())
    actual = {}
    manifests = {}
    uses = defaultdict(list)
    for library in bpy.data.libraries:
        assert library.filepath.startswith('//'), f'Non-relative library: {library.filepath}'
        path = resolve_library(library)
        assert path.is_relative_to(ROOT / 'library'), f'Library outside shared catalog: {path}'
        assert path.is_file(), f'Missing native library: {path}'
        manifest = path.parent / 'asset.json'
        assert manifest.is_file(), f'Missing asset manifest: {manifest}'
        asset = json.loads(manifest.read_text())
        actual[path] = (asset['id'], asset['version'])
        manifests[path] = asset

    for obj in bpy.context.scene.objects:
        collection = obj.instance_collection if obj.instance_type == 'COLLECTION' else None
        if collection and collection.library:
            path = resolve_library(collection.library)
            if path in actual:
                uses[actual[path]].append(obj.name)
        for slot in obj.material_slots:
            if slot.material and slot.material.library:
                path = resolve_library(slot.material.library)
                if path in actual:
                    uses[actual[path]].append(obj.name + ' (material)')

    pins = {(dep['id'], dep['version']) for dep in meta['asset_dependencies']}
    loaded = set(actual.values())
    assert pins == loaded, {
        'missing_pins': sorted(loaded - pins),
        'unused_manifest_pins': sorted(pins - loaded),
    }
    rows = []
    manifests_by_asset = {actual[path]: manifest for path, manifest in manifests.items()}
    directly_used = {asset for asset, names in uses.items() if names}
    for asset_id, version in sorted(pins):
        names = uses[(asset_id, version)]
        # Linked materials can be declared dependencies of directly adopted collections.
        parents = []
        if not names:
            parents = adopted_dependency_roots((asset_id, version), manifests_by_asset, directly_used)
        assert names or parents, (asset_id, version, 'loaded but no direct use or declared adopted parent')
        rows.append({
            'id': asset_id,
            'version': version,
            'direct_placements_or_material_assignments': len(names),
            'examples': names[:8],
            'adopted_parent_dependencies': parents,
        })
    report = {
        'home': meta['id'],
        'native_library_pins_match_manifest': True,
        'asset_versions': len(rows),
        'assets': rows,
    }
    if write_receipt:
        (home / 'model/asset-adoption.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    result = audit_asset_adoption(write_receipt=True)
    print('ASSET_ADOPTION_VERIFIED', result['home'], result['asset_versions'], flush=True)
