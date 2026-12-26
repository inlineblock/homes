---
name: home-asset-contribution
description: Select, adapt, publish, and adopt reusable architectural assets with Bob and Bob BIM in this repository's versioned library. Use for shared materials, plants, paving, cabinetry, fixtures, hardware, lighting, appliances, or furnishings. Keep genuinely site-specific terrain and home layouts local.
---

# Home asset contribution

Paths below are relative to the repository root, three levels above this skill folder. Read [docs/assets.md](../../../docs/assets.md), applicable `library/AGENTS.md` files and the adopting home's guidance. Retain the library's packaging and review rules.

Use [Bob and Bob BIM](../../../tools/bob-bim/README.md) for all new modeling, previews and IFC work. From the repository root, install once with `bash tools/bob-bim/setup.sh` and run `export PATH="$PWD/tools/bob-bim/commands:$PATH"` in each shell.

## Choose reuse or contribution

Search [the visual catalog](../../../library/README.md) and `library/**/asset.json` before modeling. Inspect candidate dimensions, origin/front direction, mounting, operating/service clearances, allowed scaling, material dependencies and rights. Choose for installation fit as well as appearance.

- Link a suitable published asset or material by its exact version. Load shared meshes with a relative path, selecting the named part where needed, e.g. `load("fixture.glb", part="basin")`. Exclude any preview studio.
- Preserve legacy `.blend` files. Bob cannot load them directly. Look for a verified portable mesh or isolate the actual IFC element with `bob bim import home.ifc --guid 'GLOBAL_ID' -o review` in a fresh directory. Check dimensions, origin, appearance, rights and source identity. If you need to rebuild from documented dimensions, publish a reviewed Bob variation and record the derivation. Never claim a legacy asset was linked on the strength of its metadata.
- Compatible revision of the same component: preserve the adopted version and publish the next version.
- Distinct size, type or option that should coexist: create a descriptive new slug and record derivation.
- Bespoke site geometry or one-off layout: retain locally with a reason in the home's schedule.

Confirm the proposed parent actually exists. If a requested source size/version is missing, identify the nearest real source and record that derivation truthfully, or create a new original asset; never invent an upstream asset.

Do not shrink standard appliances to conceal layout problems. A copied generator or local mesh is not library adoption; shared materials alone do not share repeated object geometry.

## Package the asset

Use `library/<category>/<slug>/vNNN/`. Keep `asset.json` as the library manifest. Include stable ID/version, meter dimensions, Z-up placement origin, front direction/axes, mounting interfaces, permitted variation/scaling, operating and service clearance assumptions, exact dependencies, source/generator, authorship and redistribution rights.

Keep the editable `.pipe` source with `units("m")`, its relative dependencies and reproduction commands. For IFC exchange use a separate matched pair such as `fixture.pipe` and `fixture.json`. Map exported Bob part names to IFC classes and properties in the latter. Preserve existing element GUIDs.

For a variation, record `derived_from` with original ID/version, changed interfaces and rationale; retain upstream attribution and compatible licensing. Keep adopted versions immutable. Distinguish original concept equipment from commercially specified products. An unresolved installation requirement belongs in the manifest and host decision record, not an invented performance claim.

Keep dependencies portable. Use local relative texture paths and pinned library links. Include an actual native preview; never substitute an unrelated image. Avoid adding restricted third-party source files to the public repository.

## Verify, adopt and expose

For a component named `fixture.pipe` with IFC metadata, run these checks from its source directory using fresh outputs.

```bash
work=$(mktemp -d)
bob eval --scene --out "$work/fixture.glb" --render "$work/preview.png" fixture.pipe
bob inspect --json "$work/fixture.glb"
bob bim export fixture.pipe -o "$work/fixture.ifc"
bob bim validate "$work/fixture.ifc"
```

Reopen the asset in a fresh authoring process. Inspect dimensions, origin, orientation, missing dependencies, geometry and materials in isolation. Install it in the intended host and check mounting, openings/recesses, door/drawer operation, surrounding clearances and service space as applicable. An asset preview alone cannot validate host integration. Closed geometry does not prove operating clearance: record the open-state angle/travel, required envelope, basis (measured geometry, manufacturer or concept assumption), and whether the host was actually checked.

Explicitly adopt the reviewed version in the home's Bob scene, `project.json` and `assets/README.md`. Record checks, actual placements and deliberate bespoke exceptions. Update affected plans/images and the visual library catalog after actual inspection.

For missing metadata or rights, leave the candidate unresolved rather than inventing values. Preserve existing artifacts and report blockers. This workflow does not authorize unrelated downloads, purchases, commits or publication.
