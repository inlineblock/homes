# Rebuilding compact Twin Gables Courtyard

Work from the repository root with Blender 4.5.14 LTS, Python 3.11 or later and the drawing dependencies Pillow, ReportLab and Poppler. The current IFC/Bonsai receipts record the actual compatible IfcOpenShell and Bonsai versions used. Clone with Git LFS and keep `homes/` and `library/` together so native relative links resolve.

## Active sources

- `tools/twin_gables/compact_design.py`: finished-face layout, area, room and roof datums. `design.py` is a compatibility reexport, not a second dimensional authority.
- `architecture.py`, `foundation.py`, `interior.py`, `services.py`, `shading.py` and `site.py`: home-specific assembly and placement. Reusable geometry remains pinned in the shared library.
- `camera_schedule.py`: human-eye tour and explicit shade/section/access inspection cameras.
- `model/plan-data.json`: exported actual native asset footprints, openings, room records, foundation and service datums. The final drawings use this receipt rather than the withdrawn layout-option JSONs.
- [Compact design](compact-design.md), [program](program.md), [review](design-review.md) and [actual asset schedule](assets/README.md): intent, decisions and evidence.

The main house is 2,920 sq ft gross planning area, plus a separate 16-sq-ft unoccupied utility enclosure; the open 280-sq-ft courtyard is additional. Maintain this convention in the manifest, IFC metadata, plans and gallery.

## Build and inspect candidates

The default build creates an ignored candidate rather than overwriting user edits:

```sh
blender --factory-startup --background --python-exit-code 1 --python tools/twin_gables/build.py
```

Its default output is `homes/eichler-twin-gables/outputs/work/compact-model/`. Use `-- --output-dir <absolute-candidate-folder>` for another ignored candidate location. Coordinate heavy rendering with other active workers. Preserve or commit user edits before promoting a reviewed candidate into `model/`.

Reopen the candidate through the current measured-geometry review. Supply its actual native SHA-256; do not copy a prior hash:

```sh
blender --factory-startup --background --python-exit-code 1 --python tools/twin_gables/verify_compact_geometry.py -- --model <absolute-candidate.blend> --sha256 <actual-sha256> --output <absolute-ignored-geometry-receipt.json>
```

The geometry review samples actual mesh bounds, door pockets, drawers/operators, fridge open state, gable-shade profiles, upper-room closure, courtyard planting and crawlspace access. A passing receipt is finite concept-geometry evidence, not a whole-building product, acoustic or code approval. Do not use the earlier 3,360-sq-ft functional receipt to validate this revision.

After the reviewed candidate becomes the canonical model, freshly check links/adoption and export classified IFC geometry:

```sh
blender --factory-startup --background homes/eichler-twin-gables/model/eichler-twin-gables.blend --python-exit-code 1 --python tools/twin_gables/verify.py
blender --factory-startup --background homes/eichler-twin-gables/model/eichler-twin-gables.blend --python-exit-code 1 --python tools/twin_gables/verify_adoption.py
blender --factory-startup --background homes/eichler-twin-gables/model/eichler-twin-gables.blend --python-exit-code 1 --python tools/twin_gables/export_ifc.py
blender --background --python-exit-code 1 --python tools/twin_gables/verify_bonsai.py
```

On macOS, use `/Applications/Blender.app/Contents/MacOS/Blender` when `blender` is not on the path. If IfcOpenShell is not on Blender's import path, pass `-- --runtime-path /path/to/compatible/site-packages` to the exporter. That local runtime path is a prerequisite, not an asset dependency. Update `project.json` with actual area, native pins and software before export.

## Native images and four drawing sheets

Render candidates without saving temporary shade or cutaway states into the canonical model:

```sh
blender --factory-startup --background homes/eichler-twin-gables/model/eichler-twin-gables.blend --python-exit-code 1 --python tools/twin_gables/render.py -- 01-front 02-rear 03-side 04-living 05-kitchen 06-courtyard 07-primary 08-primary-bath 13-dressing 15-butlers-pantry 16-library-wall 19-laundry 21-gable-shades-closed 23-crawl-access --width 2000 --samples 128 --output-dir <absolute-ignored-render-folder>
python3 tools/twin_gables/draw_compact_plan.py --data homes/eichler-twin-gables/model/plan-data.json --output-dir homes/eichler-twin-gables/outputs/work/compact-review
```

Use additional scheduled views when they explain the design. Inspect the actual pixels and furnished drawings, then promote only reviewed files. `outputs/render-receipt.json` must enumerate only the selected current images with their original native SHA, camera, image hash and operating state. Do not assume every scheduled camera was rendered.

The four drawing sheets are `floor-plan`, `interior-details`, `roof-and-section` and `enclosure-and-crawlspace`, each with PNG/SVG/PDF. `concept-plan-set.pdf` combines the four pages. Their source receipt preserves the actual native JSON/hash. Keep only stable current files under `outputs/plans/`; rejected candidates remain in ignored `outputs/work/` and Git provides version history.

## Metadata-only source equivalence

Changing native metadata still changes the binary SHA. If geometry-approved renders precede a strictly metadata-only correction, retain their original source SHA. Prove the relationship through fresh reopen of both snapshots:

```sh
blender --factory-startup --background --python-exit-code 1 --python tools/twin_gables/verify_metadata_equivalence.py -- <absolute-before.blend> <absolute-after.blend> <absolute-equivalence-receipt.json>
```

The receipt must identify both actual native hashes, the exact metadata changes, unchanged camera/light/material/dependency evidence, and verified geometry equivalence with any numeric tolerance quantified. A claimed equivalence or rewritten render hash is insufficient. The published gallery references the proof for any accepted earlier render source. Keep temporary before/after snapshots in ignored work; record the proof under `model/`.

## Photographic finishing and delivery

Only after native images pass review, use the built-in ImageGen editing tool with each actual source PNG as its reference. Preserve architecture, viewpoint, equipment and resolved joinery. Compare each result with the source; record the actual prompt, tool, source-render path/hash, selected-image hash and material/context limitations in `outputs/photo-provenance.json`. Include arrival/rear/side, kitchen/living, courtyard and useful feature rooms rather than only a hero. Photographic studies are interpretations, never native evidence.

Once the native/IFC/plans/studies pass their respective checks:

```sh
python3 tools/twin_gables/publish_gallery.py --review-note "Describe the actual completed native, plan and photographic review."
python3 tools/common/write_catalog.py
python3 tools/common/verify_galleries.py
```

The publisher validates actual render receipts, source/photo hashes, area agreement and tour coverage before replacing the gallery and landing pages. Finalize the asset schedule, manifest and design-review evidence from actual receipts. Refresh only this home's collection entry/page using the existing Site's scoped generator and preserve its current audience. Commit sources, pins, reviewed models and outputs together; publish the exact reviewed source.
