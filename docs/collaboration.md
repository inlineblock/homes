# Working together

1. Install Git LFS, Bash, curl and Python 3.11–3.14 with venv and pip.
2. Clone the full repository and run `git lfs pull` before opening models. Follow [Bob BIM setup](../tools/bob-bim/README.md) from the repository root.
3. Create a branch for your changes. Coordinate edits to each Bob scene, its metadata and its IFC. Preserve original models.
4. Use relative asset links and commit new dependencies with the home. For a changed shared asset, publish a new version folder.
5. Review results in ignored `outputs/work/`, then replace the stable files in `outputs/images/` or `outputs/plans/`. Update `gallery.json`, both home READMEs, the root catalog and the project manifest. Follow the [required visual gallery](../homes/AGENTS.md#required-visual-gallery): three exterior angles, two interiors, every occupied level's plan and each defining feature on the home pages. Keep the root catalog to one realistic photo beside one main/ground plan per home, linked to its full landing page; refresh it with `python3 tools/common/write_catalog.py`. Run `python3 tools/common/verify_galleries.py` before committing source plus current reviewed deliverables. Git holds previous revisions; do not keep output history folders. Temporary renders and caches are ignored.
6. Push your branch and review a preview or drawing alongside the changes. Git LFS uploads the large files to the hosting provider separately from normal Git objects.

Check a fresh clone before handing a project off. A downloaded ZIP may not include LFS content depending on host settings; cloning with LFS is the supported workflow. Hosting providers may charge for LFS storage and bandwidth.

Run `tools/bob-bim/.venv/bin/python tools/bob-bim/tests/collection.py` from the root to import each home’s IFC, check element counts and verify the reopened GLB bounds. Check each edited Bob scene from its own directory and inspect the rendered results separately.

The repository is published publicly at https://github.com/inlineblock/homes with MIT code and CC BY 4.0 original designs and assets. Do not commit precise client addresses, surveys, or client reference photos without deciding who should receive them.

Reference: https://docs.github.com/en/repositories/working-with-files/managing-large-files/collaboration-with-git-large-file-storage
