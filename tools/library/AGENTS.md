# Shared asset publishing and verification

- Shared asset generation must be independent of a single home's layout. Reuse `common` geometry and material utilities; do not import a home's generator as the library API.
- `publish_shared.py` only creates missing immutable versions. Never delete an adopted asset to force this command to regenerate it. Publish a new version and explicitly migrate dependents.
- For new assets use [Bob and Bob BIM](../bob-bim/README.md). Follow the [asset skill](../../.agents/skills/home-asset-contribution/SKILL.md) to evaluate the scene, reopen the exported mesh, check relative dependencies and measured dimensions, and inspect both the preview and installed asset.
- Treat the older catalog checks as evidence for those versions only. Verify the actual installed material parameters, texture scale and geometry of each adopted version.
- `shared-validation.json` is the catalog's current receipt; standalone publishers keep their scoped receipt beside the asset. Do not create a dated history of receipts or previews.
