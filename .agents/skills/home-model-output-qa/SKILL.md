---
name: home-model-output-qa
description: Build and review homes with Bob and Bob BIM. Verify native Bob scenes, IFC exchanges, render sets, walkthrough videos and dimensioned concept plans before promoting current outputs. Use for new homes, coordinated home revisions or README gallery coverage audits, not generic image generation.
---

# Home model and output QA

Work from the repository root; paths below are repository-relative. Read applicable AGENTS.md, the home’s README, `project.json`, `program.md`, and `design-review.md`. Apply [design standards](../../../docs/home-design-standard.md), [program checklist](../../../docs/home-program-checklist.md), relevant [design-guide chapters](../../../docs/design-guide/README.md), and [asset adoption rules](../../../docs/assets.md); keep climate and tier decisions there rather than duplicating them here.

## Preserve and coordinate

Use **Bob and [Bob BIM](../../../tools/bob-bim/README.md) exclusively** for current 3D authoring, rendering and BIM checks. Treat older production commands and receipts as historical evidence. From the repository root, run `bash tools/bob-bim/setup.sh` for first-time setup, then `export PATH="$PWD/tools/bob-bim/commands:$PATH"` in each shell. Check `bob version`, `bob bim --help` and `bob spec`. Record tested versions and commands. The skill grants no additional installation, commit or publication permission.

Inspect Git status and preserve manual edits, source files, original IFCs and approved deliverables. Check that LFS assets are materialized. Coordinate binary ownership and CPU rendering. Keep scene files, matching JSON manifests, linked meshes and textures together with portable paths inside the checkout. Use a fresh ignored `outputs/work/` directory for each run. Direct Bob commands can overwrite files.

For a gallery-only task, inventory existing reviewed outputs and preserve approved geometry, materials, lights and layout. Add only missing views. Check the saved camera and source against each image. Avoid regenerating unaffected IFCs and drawings. Record limitations revealed by new angles.

## Validate the actual scene

Use the home’s dimensional source for geometry, drawings and area schedules. Author Z-up Bob `.pipe` scenes with `units("m")`. Pin adopted asset versions in `project.json` and `assets/README.md`. Verify actual evaluated placements against those pins and follow the library contribution workflow for missing repeated parts.

For an existing IFC, start with a fresh import. Adapt this Atrium example to the target home.

```bash
home="$PWD/homes/atrium-01"
mkdir -p "$home/outputs/work"
work=$(mktemp -d "$home/outputs/work/qa.XXXXXXXX")
src="$home/model/atrium-01.ifc"
bob bim validate "$src"
bob bim import "$src" -o "$work/import" --fast
scene="$work/import/scene.pipe"
```

Check `report.json`, `diagnostics.json`, represented elements, missing geometry, GLB bounds and the actual preview. IFC conversion can omit furniture, materials and landscaping. Reconcile gaps against the brief and approved views before claiming presentation coverage. For a Bob-authored home, use its saved `.pipe` and adjacent JSON directly.

Re-evaluate in a fresh process from the script’s directory with a new absolute `work` path. Inspect part names, bounds, warnings, open edges, disconnected components and the reopened GLB. Use path-traced images for final review.

```bash
(cd "$(dirname "$scene")" && bob eval --scene --json --out "$work/check.glb" --render "$work/check.png" "$(basename "$scene")")
bob inspect --json "$work/check.glb"
```

Verify floor areas and exclusions, storey datums, bedrooms, storage, furniture operation, parking, arrival and every room’s access. Check stairs, landings, headroom, guards, deck supports and ground contact. Use Bob geometry assertions, `swing_clear` and `slide_clear` on actual parts for appliance doors, cabinetry and moving glazing. Inspect intermediate states and room composition separately. Record unresolved checks. `bob bim clash` flags mesh intersections for review. Inspect intentional joints and skipped elements. `bob bim takeoff` sums projections including overlaps, so reconcile areas with the project’s measurement convention.

For IFC delivery, match evaluated part names to JSON classes, storeys, property sets and persistent IDs. Run `bob bim export "$scene" -o "$work/check.ifc"`, then `bob bim validate "$work/check.ifc"`, `bob bim inspect "$work/check.ifc" --elements` and reimport to a new directory. Compare identities, classifications, bounds, placements and expected properties. Export rebuilds classified IFC4 mesh geometry and can lose relationships. Use `bob bim edit` on the original IFC with a new output path for property-only revisions. Preserve the furnished scene separately from cutaways and export states.

Use `bob bim plan "$scene" --z 1.2 -o "$work/cut.svg"` for a section check, choosing an absolute elevation in metres for each level. Prepare dimensioned, labeled furnished concept drawings separately. The cut includes only intersected geometry.

## Review before promotion

Generate drafts in ignored `outputs/work/`. Inspect actual front/arrival, rear/outdoor, side or elevated roof/site views, and relevant interiors. Reject visibly toy-like results: flat materials, repeated texture patterns, sharp un-beveled edges, opaque-looking glass, floating objects and dead or clipped lighting. Inspect close-up material detail as well as overall composition; improve the scene before relying on Image Gen. Check mutual consistency, roof drainage concept, ground contact, floating plants, obstructing foliage, believable furniture/material scale, hardware placement, glazing, light exposure, and camera composition. Compare opening states from identical cameras when demonstrating movement. Generated illustrations cannot stand in for native model renders.

Check whether features communicate their actual intended use: a low roof must not casually read as an accessible terrace with no access, a glazed bay must not imply a nonexistent floor, and a shade pergola must not be presented as weatherproof shelter. Resolve misleading geometry, composition or captions against the brief; do not automatically add a terrace or extra storey.

Inspect room composition and negative space, not only object collisions: headboard walls, tub/window alignment, filler location, shower entry, usable dry footing and cleanable gaps. Compare bathroom windows from occupant positions and plausible exterior viewpoints; where privacy relies on screening or glass, inspect daytime and illuminated-interior conditions and disclose illustrative-site assumptions. Use the [interior placement and window guidance](../../../docs/design-guide/interiors-storage-access.md). Image Gen must preserve the resolved fixture placement and privacy treatment, not invent a better layout.

Inspect paneled refrigerators obliquely to compare their finished panel plane with adjoining joinery. Verify that above-fridge cabinets extend to the full enclosure depth and align at the front, with ventilation and service access preserved; reject shallow upper cabinets stranded behind a projecting fridge. Check the actual door/handle sweeps and drawer-removal opening beside side walls or end panels, not just a nominal 90-degree state. A photographic study must retain verified cabinet-depth alignment, full-depth overhead cabinetry and the planned wall-side clearance; reject an invented deep projecting fridge or removed filler that defeats operation.

Render PDF pages to images and inspect every page alongside its furnished plan: dimensions, labels, fixtures, openings, circulation, clipping, and embedded images must match the current scene. Fix defects and regenerate affected artifacts before promotion.

Inspect cabinetry as complete runs in plan and oblique views. Verify inside-corner geometry/access, filler and end-panel allowances, aligned fronts, continuous counters/toe-kicks and reachable shelf contents. Exercise corner doors/mechanisms against neighboring pulls, drawers and the island; show actual usable storage instead of counting enclosed dead volume. Follow the [corner review](../../../docs/research/kitchen-bath-tiers.md#cabinet-runs-and-corners); Image Gen must preserve the resolved joinery.

Promote only reviewed images and documents into stable `outputs/images/` and `outputs/plans/` filenames. Refresh dependent boards/previews, output index, home/root galleries, manifest, asset schedule, and design-review evidence together. Keep no output history/version folders; Git retains revisions. Report exactly which checks passed and which remain unresolved; neither rendering nor schema validation establishes engineering, code, or permit approval.

## Image Gen after native render review

Sequence: **model → reviewed native renders → Image Gen edits → visual comparison → current gallery**. For a new or substantially revised home, finish this pass after the affected native views are approved and before declaring the gallery complete. For a scoped edit, refresh only studies whose source views changed; retain unchanged reviewed studies.

Plan abundant useful coverage, not a single hero plus optional interiors. For a full home, normally aim for **6–10 distinct photographic studies**, adding more wherever another room, angle, operating state or detail helps explain the design. This is a planning default, not a cap, and does not trigger a gallery rebuild for a narrow edit. Cover front/arrival, rear/outdoor living and side/roof/site; kitchen and living interiors; and every crowning feature. Add baths, bedrooms, courtyard, fireplace, pool, deck, material details and dusk views when applicable and informative. Avoid padding the tour with near-identical crops. Record planned source views and any remaining coverage gaps in the design review; do not claim a full tour when only the hero is done. When auditing older homes, state their actual photographic coverage and migration work separately from passing native-gallery checks. Use the project's real program: a garage/game-room project needs its activity spaces, not an invented dwelling kitchen.

1. Select the reviewed native source views for the photographic tour. If an important view is missing, render and review it first. Read the `imagegen` skill if available. Use the built-in Image Gen editing tool by default; do not substitute a text-only generation or silently switch to an API/CLI. Inspect each source image first and supply its actual local path using `referenced_image_paths`. One source view per study keeps the camera unambiguous.
2. Ask for a believable architectural photograph of **the same design and view**. Lock massing, roof slopes, floor count, openings, frame/post/beam positions, furniture layout, material palette, designed site grades and operating states. Improve light, reflections, material texture and photographic realism without adding architecture or changing furniture. When the native setting is sparse, enrich the surrounding landscape with plausible trees, planting, ground cover and distant context so the home feels situated. Preserve designed paths, driveways, pools, terraces, access, important trees and ground contact; keep additions clear of architectural features and maintain a coherent setting across angles. Treat added landscape as illustrative context, not surveyed conditions or modeled scope, and disclose it in provenance. Name the view's important constraints, such as a wall-attached pergola with no house-side posts or matching exposed interior timber.
3. Inspect the generated image beside its source. Check geometry and material drift, invented doors/storeys/terraces, missing supports, changed furniture and lost signature details. Correct architectural mismatches with focused Image Gen edits and review again before selection. Do not remove plausible contextual landscaping merely because it is absent from a sparse native scene; check that it complements the intended setting and preserves usable outdoor spaces. If the architecture itself needs improvement, fix the model and rerender first; an attractive generated deviation is not an approved model change.
4. Save the selected file under stable `outputs/images/` names, for example `photo-hero.png` and `photo-interior.png`. Keep rejected attempts in ignored `outputs/work/`. Record the actual prompt, tool, source-render path, source SHA-256, selected-image SHA-256 and any material limitations in `outputs/photo-study.md` or a view-specific provenance file. Use [Coastal House's manifest](../../../homes/coastal-house/gallery.json) and [interior provenance](../../../homes/coastal-house/outputs/photo-interior-study.md) as format examples, not copied evidence.
5. Register the lead exterior under `photographic_hero`, additional exteriors under `photographic_exteriors`, and interiors under `photographic_interiors` in `gallery.json`, with paths relative to the home and actual hashes. Lead the home README, output index and root catalog entry with the labeled exterior photographic study. Embed all selected studies with descriptive captions on the home README and output index; the root entry contains only its photographic hero beside one main/ground floor plan, with links to the full home landing page. On the home pages, pair interior studies with their native source renders. Organize the home page as a readable tour from arrival to shared rooms, outdoor living and details, with plans easy to find. Retain every required native view and plan; generated studies never count as native evidence. Run the gallery verifier and inspect the final image/caption order.

Label results **AI photographic studies**, not photographs of an existing building. If generation is unavailable or fails, report this finishing step as incomplete rather than substituting a native render without explanation. When a source view changes, regenerate its study or explicitly retire the stale one; a completed home still requires a current exterior photographic hero.

## Requested walkthrough videos

When creating, revising or auditing a walkthrough, read [walkthrough guidance](references/walkthroughs.md) for traversable native motion, exact-frame photographic references, AI conditioning, cache validity and separate completion checks. This does not require a video for ordinary still-gallery work.

## Gallery completeness

Apply the [required visual gallery](../../../homes/AGENTS.md#required-visual-gallery), including distinct exterior/interior coverage, every occupied level and clearly pictured signature features. Inventory actual image contents rather than counting filenames or treating cutaways as exterior views. Update each home’s `gallery.json`, embed the selected set directly in its README and output index, and refresh the compact root directory with `python3 tools/common/write_catalog.py`. Follow the [root catalog rule](../../../homes/AGENTS.md#required-visual-gallery); never duplicate the full tour there. Run [gallery verification](../../../tools/common/verify_galleries.py), then visually check the image/caption sequences and plans. Missing views require reviewed native renders; a passing file count is not visual approval.
