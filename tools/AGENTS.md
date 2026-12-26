# Authoring tools

- Keep shared geometry/material helpers separate from per-home layout data and scene assembly. Avoid a giant script that intermixes every home.
- Use deterministic seeds, repository-relative paths, and explicit units. Geometry, plan drawings, and area schedules should derive from the same project inputs.
- Support regeneration without deleting user-authored models: save or commit edits first, and document which outputs the generator overwrites.
- Use [Bob and Bob BIM](bob-bim/README.md) for modeling, rendering and IFC work. Use the extension's private Python environment for IFC dependencies. Record tested versions.
- Verification should check useful invariants: area, room counts, asset links, saved-file reopening, and rendered appearance. Avoid tests that simply restate the implementation.
- Generate generic components in shared library tools, not by importing one home's furniture or materials implementation into another. Home tools own site placement and room layout; library tools own reusable asset geometry. Where older cross-home helpers remain, record the migration explicitly rather than claiming complete separation.
- Before final renders, verify the design standard: bedroom storage and access, arrival experience, parking/pedestrian route, furniture operation, stairs/openings/headroom, and deck/terrain relationships. A collision check alone cannot judge a pleasant plan; inspect it visually too.
- Write current deliverables to the home's `outputs/images/` and `outputs/plans/`, using stable filenames. Follow `homes/AGENTS.md` for output review, galleries, and history policy. Resolve relative Bob asset paths from the scene directory.

- `common/write_catalog.py` owns the compact root README: one photographic hero and one main/ground plan per home, side by side, linked to its landing page. Per-home gallery writers must call this shared writer instead of inserting full galleries into the root. The gallery verifier keeps full coverage checks on home pages and checks only the compact card contract at the root.
