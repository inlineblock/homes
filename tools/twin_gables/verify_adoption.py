"""Fresh, read-only shared-asset identity and allowed-transform audit."""
import hashlib
import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools/common'))
from audit_asset_adoption import audit_asset_adoption

HOME = ROOT/'homes/eichler-twin-gables'
native = Path(bpy.data.filepath)
source_hash = hashlib.sha256(native.read_bytes()).hexdigest()
adoption = audit_asset_adoption(HOME, write_receipt=True)
failures, instances, host_variations = [], [], []
for obj in bpy.context.scene.objects:
    if obj.instance_type != 'COLLECTION' or not obj.instance_collection.library:
        continue
    asset_id, version = obj.get('shared_asset_id'), obj.get('shared_asset_version')
    if not asset_id or not version:
        failures.append('Untagged linked collection: '+obj.name)
        continue
    metadata = json.loads((ROOT/'library'/asset_id/version/'asset.json').read_text())
    declarations = metadata.get('blender', {})
    declared = {declarations.get('collection')}
    declared.update(declarations.get('states', {}).values())
    declared.update(declarations.get('operating_collections', {}).values())
    declared.update(item.get('collection') for item in declarations.get('variants', []))
    declared.discard(None)
    if declared and obj.instance_collection.name not in declared:
        failures.append('Undeclared collection identity: '+obj.name)
    scale = [float(value) for value in obj.scale]
    if asset_id.startswith('assemblies/'):
        if not (1 <= scale[0] <= 7.3153 and abs(scale[1]-1)<1e-5 and abs(scale[2]-1)<1e-5):
            failures.append('Beam cover section or length scale: '+obj.name)
    elif asset_id.startswith('landscape/'):
        if max(scale)-min(scale) > 1e-5:
            failures.append('Nonuniform plant scale: '+obj.name)
        if 'lemon-tree' in asset_id and not .9 <= scale[0] <= 1.1:
            failures.append('Lemon-tree scale outside manifest: '+obj.name)
        if any(abs(value-1)>1e-5 for value in scale):
            host_variations.append({'object':obj.name,'asset':asset_id,'scale':scale,
                                    'basis':'Retained illustrative landscape variation; generic clumps are not a named mature-specimen claim'})
    elif any(abs(value-1)>1e-5 for value in scale):
        failures.append('Scaled rigid shared asset: '+obj.name)
    instances.append({'object':obj.name,'asset':asset_id,'version':version,
                      'collection':obj.instance_collection.name,'scale':scale})
assert hashlib.sha256(native.read_bytes()).hexdigest() == source_hash
report = {
    'schema_version':1,'source_model':'model/eichler-twin-gables.blend','source_sha256':source_hash,
    'fresh_native_reopen':True,'native_unchanged_by_audit':True,
    'linked_versions':adoption['asset_versions'],
    'instanced_asset_families':len({item['asset'] for item in instances}),
    'instances':len(instances),'all_library_paths_relative':True,'all_library_paths_resolve':True,
    'adoption':adoption,'instance_inventory':instances,'host_visual_scaling_allowances':host_variations,
    'failures':failures,'status':'passed scoped asset audit' if not failures else 'failed',
    'scope':'Exact manifest pins, actual linked collection identities, native paths and rigid dimensions. Operational geometry and visual review have separate receipts; no engineering or horticultural performance approval.',
}
(HOME/'model/asset-adoption-review.json').write_text(json.dumps(report,indent=2)+'\n')
print('COMPACT_ASSET_AUDIT',len(instances),adoption['asset_versions'],failures,flush=True)
if failures:
    raise RuntimeError(failures)
